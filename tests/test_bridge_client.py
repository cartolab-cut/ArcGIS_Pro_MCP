"""Unit and integration tests for BridgeClient and Live Bridge routing."""

from __future__ import annotations

import asyncio
import http.client
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import shutil
import tempfile
import threading
import time
import unittest
from unittest.mock import patch

from arcgis_pro_mcp import config
from arcgis_pro_mcp.bridge_client import BridgeClient, default_bridge_client, is_pid_alive
from arcgis_pro_mcp.tools.scripting.service import ScriptingService
from arcgis_pro_mcp.tools.projects.service import ProjectService
from arcgis_pro_mcp.tools.cartography.service import CartographyService


class _MockBridgeState:
    def __init__(self, token: str, project_path: str, state: str = "connected") -> None:
        self.token = token
        self.project_path = project_path
        self.state = state
        self.execute_arcpy_enabled = True
        self.next_status = 200
        self.next_response = None
        self.delay_sec = 0.0
        self.last_request = None
        self.port = 0


def _make_handler(state: _MockBridgeState):
    class MockBridgeHandler(BaseHTTPRequestHandler):
        def log_message(self, format, *args):
            return

        def _send_json(self, status: int, payload: dict) -> None:
            body = json.dumps(payload).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Connection", "close")
            self.end_headers()
            self.wfile.write(body)

        def _check_security(self) -> bool:
            host = (self.headers.get("Host") or "").strip().lower()
            expected_host = f"127.0.0.1:{state.port}"
            if host != expected_host:
                self._send_json(403, {"success": False, "error_code": "INVALID_HOST", "message": "Invalid Host header."})
                return False

            auth = (self.headers.get("Authorization") or "").strip()
            if auth != f"Bearer {state.token}":
                self._send_json(401, {"success": False, "error_code": "UNAUTHORIZED", "message": "Invalid bearer token."})
                return False
            return True

        def do_GET(self):
            if not self._check_security():
                return
            if self.path == "/health":
                self._send_json(
                    200,
                    {
                        "status": "ok",
                        "pid": os.getpid(),
                        "state": state.state,
                        "project_path": state.project_path,
                        "execute_arcpy_enabled": state.execute_arcpy_enabled,
                    },
                )
                return
            self._send_json(404, {"success": False, "error_code": "NOT_FOUND", "message": "Not found"})

        def do_POST(self):
            if not self._check_security():
                return
            if self.path != "/execute":
                self._send_json(404, {"success": False, "error_code": "NOT_FOUND", "message": "Not found"})
                return

            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length) if length > 0 else b"{}"
            payload = json.loads(raw.decode("utf-8"))
            state.last_request = payload

            if state.delay_sec > 0:
                time.sleep(state.delay_sec)

            if state.next_response is not None:
                self._send_json(state.next_status, state.next_response)
                return

            self._send_json(
                200,
                {
                    "success": True,
                    "result": {
                        "success": True,
                        "echo_tool": payload.get("tool_name"),
                        "echo_module": payload.get("module"),
                        "echo_args": payload.get("args"),
                    },
                    "error_code": None,
                    "message": None,
                    "undoable": False,
                    "duration_ms": 12,
                    "stdout": "",
                    "stderr": "",
                    "geoprocessing_messages": [],
                    "variables": None,
                    "execution_error": None,
                },
            )

    return MockBridgeHandler


class TestBridgeClient(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.mkdtemp(prefix="arcgis_bridge_test_")
        self.bridge_file = Path(self.temp_dir) / "bridge.json"
        self.project_path = os.path.join(self.temp_dir, "ActiveProject.aprx")
        self.other_project_path = os.path.join(self.temp_dir, "OtherProject.aprx")
        self.token = "a" * 64

        self.state = _MockBridgeState(token=self.token, project_path=self.project_path)
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), _make_handler(self.state))
        self.state.port = self.server.server_address[1]
        self.server_thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.server_thread.start()

        self.client = BridgeClient(discovery_path=self.bridge_file)

    def tearDown(self) -> None:
        self.server.shutdown()
        self.server.server_close()
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def _write_discovery(self, *, pid=None, port=None, token=None, state="connected", project_path=None):
        doc = {
            "port": port if port is not None else self.state.port,
            "pid": pid if pid is not None else os.getpid(),
            "token": token if token is not None else self.token,
            "state": state,
            "project_path": project_path if project_path is not None else self.project_path,
            "updated_at": "2026-11-29T12:00:00Z",
        }
        with open(self.bridge_file, "w", encoding="utf-8") as f:
            json.dump(doc, f)

    def test_bridge_not_running_when_discovery_missing_or_dead_pid(self):
        # Missing bridge.json
        res = self.client.execute(tool_name="set_basemap", module="projects", args={}, project_path=self.project_path)
        self.assertFalse(res["success"])
        self.assertEqual(res["error_code"], "BRIDGE_NOT_RUNNING")

        # Dead PID
        self._write_discovery(pid=99999999)
        res_dead = self.client.execute(tool_name="set_basemap", module="projects", args={}, project_path=self.project_path)
        self.assertFalse(res_dead["success"])
        self.assertEqual(res_dead["error_code"], "BRIDGE_NOT_RUNNING")

    def test_successful_execute_and_undoable_false(self):
        self._write_discovery()
        res = self.client.execute(
            tool_name="set_layer_symbology",
            module="cartography",
            args={"layer_name": "Parcels"},
            project_path=self.project_path,
        )
        self.assertTrue(res["success"])
        self.assertEqual(res["echo_tool"], "set_layer_symbology")
        self.assertFalse(res["undoable"])
        self.assertEqual(self.state.last_request["module"], "cartography")

    def test_bridge_paused_returns_423_error_code(self):
        self.state.state = "paused"
        self._write_discovery(state="paused")
        res = self.client.execute(tool_name="set_basemap", module="projects", args={}, project_path=self.project_path)
        self.assertFalse(res["success"])
        self.assertEqual(res["error_code"], "BRIDGE_PAUSED")

        # Also test server-side 423 response when bridge_info is passed as connected
        self.state.state = "connected"
        self.state.next_status = 423
        self.state.next_response = {"success": False, "error_code": "BRIDGE_PAUSED", "message": "Paused"}
        res_http = self.client.execute(
            tool_name="set_basemap",
            module="projects",
            args={},
            project_path=self.project_path,
        )
        self.assertFalse(res_http["success"])
        self.assertEqual(res_http["error_code"], "BRIDGE_PAUSED")

    def test_bridge_busy_returns_429_error_code(self):
        self._write_discovery()
        self.state.next_status = 429
        self.state.next_response = {"success": False, "error_code": "BRIDGE_BUSY", "message": "Busy"}
        res = self.client.execute(tool_name="set_basemap", module="projects", args={}, project_path=self.project_path)
        self.assertFalse(res["success"])
        self.assertEqual(res["error_code"], "BRIDGE_BUSY")

    def test_project_mismatch_returns_409_error_code(self):
        self._write_discovery()
        # Client-side precheck
        res = self.client.execute(
            tool_name="set_basemap",
            module="projects",
            args={},
            project_path=self.other_project_path,
        )
        self.assertFalse(res["success"])
        self.assertEqual(res["error_code"], "PROJECT_MISMATCH")

        # Server-side 409 response
        self.state.next_status = 409
        self.state.next_response = {"success": False, "error_code": "PROJECT_MISMATCH", "message": "Mismatch"}
        res_http = self.client.execute(
            tool_name="set_basemap",
            module="projects",
            args={},
            project_path=self.project_path,
        )
        self.assertFalse(res_http["success"])
        self.assertEqual(res_http["error_code"], "PROJECT_MISMATCH")

    def test_cancelled_and_timeout_error_codes(self):
        self._write_discovery()

        # 499 CANCELLED
        self.state.next_status = 499
        self.state.next_response = {"success": False, "error_code": "CANCELLED", "message": "User cancelled"}
        res_cancel = self.client.execute(tool_name="set_basemap", module="projects", args={}, project_path=self.project_path)
        self.assertFalse(res_cancel["success"])
        self.assertEqual(res_cancel["error_code"], "CANCELLED")

        # 504 TIMEOUT
        self.state.next_status = 504
        self.state.next_response = {"success": False, "error_code": "TIMEOUT", "message": "Timed out"}
        res_timeout = self.client.execute(tool_name="set_basemap", module="projects", args={}, project_path=self.project_path)
        self.assertFalse(res_timeout["success"])
        self.assertEqual(res_timeout["error_code"], "TIMEOUT")

    def test_bearer_auth_401_and_host_header_rejection(self):
        # 1. Wrong bearer token -> 401
        conn = http.client.HTTPConnection("127.0.0.1", self.state.port, timeout=3)
        try:
            conn.request(
                "GET",
                "/health",
                headers={
                    "Host": f"127.0.0.1:{self.state.port}",
                    "Authorization": "Bearer wrong_token",
                },
            )
            resp = conn.getresponse()
            resp.read()
            self.assertEqual(resp.status, 401)
        finally:
            conn.close()

        # 2. Invalid Host header (DNS rebinding check) -> 403
        conn2 = http.client.HTTPConnection("127.0.0.1", self.state.port, timeout=3)
        try:
            conn2.request(
                "GET",
                "/health",
                headers={
                    "Host": "evil.example.com:80",
                    "Authorization": f"Bearer {self.token}",
                },
            )
            resp2 = conn2.getresponse()
            resp2.read()
            self.assertEqual(resp2.status, 403)
        finally:
            conn2.close()

    def test_execute_arcpy_code_current_vs_headless_routing(self):
        self._write_discovery()

        # 1. Headless script (no CURRENT, target_active_pro=False) stays local
        with patch.object(default_bridge_client, "execute") as mock_exec:
            res_headless = ScriptingService.execute_arcpy_code(
                code="answer = 21 * 2",
                return_variables=["answer"],
            )
            self.assertTrue(res_headless["success"])
            self.assertEqual(res_headless["variables"]["answer"], 42)
            mock_exec.assert_not_called()

        # 2. Script referencing ArcGISProject("CURRENT") routes to BridgeClient
        with patch.object(default_bridge_client, "execute", return_value={"success": True, "bridged": True, "undoable": False}) as mock_exec:
            res_current = ScriptingService.execute_arcpy_code(
                code='aprx = arcpy.mp.ArcGISProject("CURRENT")',
            )
            self.assertTrue(res_current["success"])
            mock_exec.assert_called_once()
            self.assertEqual(mock_exec.call_args.kwargs["tool_name"], "execute_arcpy_code")

        # 3. Explicit target_active_pro=True routes to BridgeClient
        with patch.object(default_bridge_client, "execute", return_value={"success": True, "bridged": True, "undoable": False}) as mock_exec:
            res_flag = ScriptingService.execute_arcpy_code(
                code="x = 1",
                target_active_pro=True,
            )
            self.assertTrue(res_flag["success"])
            mock_exec.assert_called_once()

        # 4. ENABLE_ARCPY_EXEC=False is enforced before any bridge routing
        orig = config.ENABLE_ARCPY_EXEC
        try:
            config.ENABLE_ARCPY_EXEC = False
            with patch.object(default_bridge_client, "execute") as mock_exec:
                res_disabled = ScriptingService.execute_arcpy_code(
                    code='aprx = arcpy.mp.ArcGISProject("CURRENT")',
                    target_active_pro=True,
                )
                self.assertFalse(res_disabled["success"])
                self.assertIn("ENABLE_ARCPY_EXEC=False", res_disabled["error"])
                mock_exec.assert_not_called()
        finally:
            config.ENABLE_ARCPY_EXEC = orig

    def test_asyncio_to_thread_non_blocking_execute_async(self):
        self._write_discovery()
        self.state.delay_sec = 0.25

        async def run_concurrent():
            ticks = 0

            async def ticker():
                nonlocal ticks
                for _ in range(5):
                    await asyncio.sleep(0.03)
                    ticks += 1

            bridge_task = asyncio.create_task(
                self.client.execute_async(
                    tool_name="inspect_project",
                    module="projects",
                    args={"project_path": self.project_path},
                    project_path=self.project_path,
                )
            )
            ticker_task = asyncio.create_task(ticker())
            res, _ = await asyncio.gather(bridge_task, ticker_task)
            return res, ticks

        res, ticks = asyncio.run(run_concurrent())
        self.assertTrue(res["success"])
        self.assertGreaterEqual(ticks, 3, "Event loop was blocked during execute_async!")

    def test_closed_pro_headless_separation_and_live_routing(self):
        # When bridge.json does not exist, ProjectService/CartographyService do not call BridgeClient.execute
        with patch.dict(os.environ, {"ARCGIS_PRO_MCP_BRIDGE_FILE": str(self.bridge_file)}):
            self.assertIsNone(default_bridge_client.get_live_bridge_info())
            res_missing = ProjectService.inspect_project(os.path.join(self.temp_dir, "DoesNotExist.aprx"))
            self.assertFalse(res_missing["success"])
            self.assertIn("not found", res_missing["error"].lower())

            # When bridge.json IS live, CartographyService routes through BridgeClient
            self._write_discovery()
            res_bridged = CartographyService.set_layer_symbology(
                project_path=self.project_path,
                map_name="Map",
                layer_name="Parcels",
            )
            self.assertTrue(res_bridged["success"])
            self.assertEqual(res_bridged["echo_tool"], "set_layer_symbology")
            self.assertFalse(res_bridged["undoable"])

    def test_is_pid_alive_current_process(self):
        self.assertTrue(is_pid_alive(os.getpid()))
        self.assertFalse(is_pid_alive(-1))


if __name__ == "__main__":
    unittest.main()
