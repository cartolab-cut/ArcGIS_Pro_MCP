"""Standard-library HTTP client and discovery helper for the ArcGIS Pro Live Bridge Add-in."""

from __future__ import annotations

import asyncio
import ctypes
import http.client
import json
import os
import socket
import uuid
from pathlib import Path
from typing import Any, Dict, Optional

REPO_ROOT = str(Path(__file__).resolve().parent.parent)

# Windows API constants for PID liveness checks
_PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
_STILL_ACTIVE = 259
_ERROR_ACCESS_DENIED = 5


def get_discovery_file_path() -> Path:
    """Returns the path to the Add-in's ephemeral bridge.json discovery file."""
    override = os.environ.get("ARCGIS_PRO_MCP_BRIDGE_FILE")
    if override:
        return Path(override)
    local_app_data = os.environ.get("LOCALAPPDATA") or os.path.expanduser("~")
    return Path(local_app_data) / "ArcGISProMCP" / "bridge.json"


def normalize_project_path(path_str: Optional[str]) -> Optional[str]:
    """Normalizes a project path for case-insensitive Windows comparison."""
    if not path_str:
        return None
    cleaned = str(path_str).strip().strip("'\"")
    if not cleaned:
        return None
    return os.path.normcase(os.path.abspath(os.path.expandvars(os.path.expanduser(cleaned))))


def is_pid_alive(pid: int) -> bool:
    """Checks whether a Windows process ID is currently alive.

    Treats ERROR_ACCESS_DENIED (5) as alive so an elevated ArcGIS Pro process
    is never mistakenly treated as dead.
    """
    if not isinstance(pid, int) or pid <= 0:
        return False

    if os.name == "nt":
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        handle = kernel32.OpenProcess(_PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
        if not handle:
            err = ctypes.get_last_error()
            return err == _ERROR_ACCESS_DENIED
        try:
            exit_code = ctypes.c_ulong()
            if kernel32.GetExitCodeProcess(handle, ctypes.byref(exit_code)):
                return exit_code.value == _STILL_ACTIVE
            return True
        finally:
            kernel32.CloseHandle(handle)

    try:
        os.kill(pid, 0)
        return True
    except PermissionError:
        return True
    except OSError:
        return False


def make_bridge_error(
    error_code: str,
    message: str,
    extra: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Builds a structured, machine-readable bridge error dictionary."""
    payload: Dict[str, Any] = {
        "success": False,
        "error_code": error_code,
        "error": message,
        "message": message,
        "undoable": False,
    }
    if extra:
        payload.update(extra)
    return payload


class BridgeClient:
    """Zero-dependency stdlib HTTP client for communicating with ArcGISProMCP.esriAddinX."""

    def __init__(self, discovery_path: Optional[Path] = None, repo_root: Optional[str] = None) -> None:
        self._discovery_path = discovery_path
        self._repo_root = repo_root or REPO_ROOT

    @property
    def discovery_path(self) -> Path:
        return self._discovery_path or get_discovery_file_path()

    def read_discovery(self) -> Optional[Dict[str, Any]]:
        """Reads and parses bridge.json if present and valid."""
        path = self.discovery_path
        if not path.is_file():
            return None
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            if not isinstance(data, dict):
                return None
            if not data.get("port") or not data.get("pid") or not data.get("token"):
                return None
            return data
        except Exception:
            return None

    def get_health(self, discovery: Dict[str, Any], timeout_sec: float = 3.0) -> Optional[Dict[str, Any]]:
        """Calls GET /health with Host and Bearer authentication to guard against PID reuse."""
        port = int(discovery["port"])
        token = str(discovery["token"])
        conn: Optional[http.client.HTTPConnection] = None
        try:
            conn = http.client.HTTPConnection("127.0.0.1", port, timeout=timeout_sec)
            headers = {
                "Host": f"127.0.0.1:{port}",
                "Authorization": f"Bearer {token}",
                "Connection": "close",
            }
            conn.request("GET", "/health", headers=headers)
            resp = conn.getresponse()
            raw = resp.read()
            if resp.status != 200:
                return None
            data = json.loads(raw.decode("utf-8"))
            if not isinstance(data, dict) or data.get("status") != "ok":
                return None
            if data.get("pid") != discovery.get("pid"):
                return None
            return data
        except Exception:
            return None
        finally:
            if conn is not None:
                try:
                    conn.close()
                except Exception:
                    pass

    def get_live_bridge_info(self) -> Optional[Dict[str, Any]]:
        """Returns combined discovery + verified health metadata if a live bridge is running."""
        discovery = self.read_discovery()
        if discovery is None:
            return None

        pid = discovery.get("pid")
        if not isinstance(pid, int) or not is_pid_alive(pid):
            return None

        health = self.get_health(discovery)
        if health is None:
            return None

        merged = dict(discovery)
        merged["state"] = health.get("state", discovery.get("state", "connected"))
        merged["project_path"] = health.get("project_path", discovery.get("project_path"))
        merged["execute_arcpy_enabled"] = bool(health.get("execute_arcpy_enabled", False))
        return merged

    def execute(
        self,
        *,
        tool_name: str,
        module: str,
        args: Dict[str, Any],
        project_path: Optional[str] = None,
        command_type: str = "gp_python",
        timeout_sec: int = 60,
        bridge_info: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Sends an authenticated POST /execute command to the live ArcGIS Pro bridge."""
        info = bridge_info if bridge_info is not None else self.get_live_bridge_info()
        if info is None:
            return make_bridge_error(
                "BRIDGE_NOT_RUNNING",
                "ArcGIS Pro MCP Live Bridge is not running. Open the MCP Live Bridge Dockpane in ArcGIS Pro and click Connect.",
            )

        state = str(info.get("state") or "connected").lower()
        if state == "paused":
            return make_bridge_error(
                "BRIDGE_PAUSED",
                "ArcGIS Pro MCP Live Bridge is currently paused by the user.",
            )

        if project_path is not None:
            norm_req = normalize_project_path(project_path)
            norm_active = normalize_project_path(info.get("project_path"))
            if not norm_active or norm_req != norm_active:
                return make_bridge_error(
                    "PROJECT_MISMATCH",
                    f"Target project '{project_path}' does not match active ArcGIS Pro project '{info.get('project_path') or '<none>'}'.",
                )

        port = int(info["port"])
        token = str(info["token"])
        request_payload = {
            "request_id": uuid.uuid4().hex,
            "command_type": command_type,
            "tool_name": tool_name,
            "module": module,
            "args": args,
            "project_path": project_path,
            "timeout_sec": int(timeout_sec),
            "repo_root": self._repo_root,
        }
        body_bytes = json.dumps(request_payload).encode("utf-8")

        conn: Optional[http.client.HTTPConnection] = None
        try:
            conn = http.client.HTTPConnection("127.0.0.1", port, timeout=int(timeout_sec) + 5)
            headers = {
                "Host": f"127.0.0.1:{port}",
                "Authorization": f"Bearer {token}",
                "Content-Type": "application/json; charset=utf-8",
                "Content-Length": str(len(body_bytes)),
                "Connection": "close",
            }
            conn.request("POST", "/execute", body=body_bytes, headers=headers)
            resp = conn.getresponse()
            raw_body = resp.read()
        except (TimeoutError, socket.timeout):
            return make_bridge_error(
                "TIMEOUT",
                f"Bridge request '{tool_name}' timed out after {timeout_sec}s.",
            )
        except (ConnectionRefusedError, ConnectionResetError, OSError) as exc:
            return make_bridge_error(
                "BRIDGE_NOT_RUNNING",
                f"Failed to communicate with ArcGIS Pro Live Bridge on 127.0.0.1:{port}: {exc}",
            )
        finally:
            if conn is not None:
                try:
                    conn.close()
                except Exception:
                    pass

        try:
            parsed = json.loads(raw_body.decode("utf-8")) if raw_body else {}
        except Exception:
            parsed = {}

        if resp.status == 200 and parsed.get("success"):
            result = parsed.get("result")
            if isinstance(result, dict):
                out = dict(result)
                out.setdefault("success", True)
                out["undoable"] = bool(parsed.get("undoable", False))
                return out
            return {
                "success": True,
                "result": result,
                "undoable": bool(parsed.get("undoable", False)),
                "duration_ms": parsed.get("duration_ms"),
                "stdout": parsed.get("stdout", ""),
                "stderr": parsed.get("stderr", ""),
                "geoprocessing_messages": parsed.get("geoprocessing_messages", []),
                "variables": parsed.get("variables"),
            }

        status_to_code = {
            401: "UNAUTHORIZED",
            403: "EXECUTION_ERROR",
            409: "PROJECT_MISMATCH",
            423: "BRIDGE_PAUSED",
            429: "BRIDGE_BUSY",
            499: "CANCELLED",
            500: "EXECUTION_ERROR",
            504: "TIMEOUT",
        }
        error_code = parsed.get("error_code") or status_to_code.get(resp.status, "EXECUTION_ERROR")
        message = parsed.get("message") or parsed.get("error") or f"Bridge returned HTTP {resp.status}."

        extra: Dict[str, Any] = {}
        for key in ("stdout", "stderr", "geoprocessing_messages", "variables", "execution_error", "duration_ms"):
            if key in parsed and parsed[key] is not None:
                extra[key] = parsed[key]

        return make_bridge_error(error_code, message, extra=extra)

    async def execute_async(
        self,
        *,
        tool_name: str,
        module: str,
        args: Dict[str, Any],
        project_path: Optional[str] = None,
        command_type: str = "gp_python",
        timeout_sec: int = 60,
        bridge_info: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Non-blocking async wrapper using asyncio.to_thread for sse/streamable-http transports."""
        return await asyncio.to_thread(
            self.execute,
            tool_name=tool_name,
            module=module,
            args=args,
            project_path=project_path,
            command_type=command_type,
            timeout_sec=timeout_sec,
            bridge_info=bridge_info,
        )


default_bridge_client = BridgeClient()
