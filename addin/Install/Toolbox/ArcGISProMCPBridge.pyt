"""Bundled ArcGIS Pro Geoprocessing Python Toolbox for the MCP Live Bridge Add-in."""

import inspect
import io
import json
import os
import sys
import time
import traceback
import arcpy


class Toolbox:
    def __init__(self):
        self.label = "ArcGIS Pro MCP Live Bridge"
        self.alias = "arcgispromcpbridge"
        self.tools = [ExecuteBridgeCommand]


class ExecuteBridgeCommand:
    def __init__(self):
        self.label = "Execute MCP Bridge Command"
        self.description = "Internal geoprocessing runner invoked by the ArcGIS Pro MCP Live Bridge Add-in."
        self.canRunInBackground = False

    def getParameterInfo(self):
        p_request = arcpy.Parameter(
            displayName="Request JSON Path",
            name="request_json_path",
            datatype="GPString",
            parameterType="Required",
            direction="Input",
        )
        p_response = arcpy.Parameter(
            displayName="Response JSON Path",
            name="response_json_path",
            datatype="GPString",
            parameterType="Required",
            direction="Input",
        )
        return [p_request, p_response]

    def isLicensed(self):
        return True

    def updateParameters(self, parameters):
        return

    def updateMessages(self, parameters):
        return

    def execute(self, parameters, messages):
        request_json_path = parameters[0].valueAsText
        response_json_path = parameters[1].valueAsText
        started = time.perf_counter()

        response = {
            "success": False,
            "result": None,
            "error_code": None,
            "message": None,
            "undoable": False,
            "duration_ms": 0,
            "stdout": "",
            "stderr": "",
            "geoprocessing_messages": [],
            "variables": None,
            "execution_error": None,
        }

        try:
            with open(request_json_path, "r", encoding="utf-8") as f:
                request = json.load(f)

            repo_root = request.get("repo_root")
            if repo_root and os.path.isdir(repo_root) and repo_root not in sys.path:
                sys.path.insert(0, repo_root)

            tool_name = str(request.get("tool_name") or "").strip()
            module_name = str(request.get("module") or "").strip().lower()
            args = request.get("args") or {}

            aprx = arcpy.mp.ArcGISProject("CURRENT")

            if tool_name == "execute_arcpy_code":
                self._run_execute_arcpy_code(args, response)
            elif module_name == "projects":
                from arcgis_pro_mcp.tools.projects.service import ProjectService
                self._run_service_method(ProjectService, tool_name, args, aprx, response)
            elif module_name == "cartography":
                from arcgis_pro_mcp.tools.cartography.service import CartographyService
                self._run_service_method(CartographyService, tool_name, args, aprx, response)
            else:
                response["success"] = False
                response["error_code"] = "EXECUTION_ERROR"
                response["message"] = f"Unsupported bridge target: module='{module_name}', tool='{tool_name}'."

            gp_msgs = self._collect_gp_messages()
            if gp_msgs and not response["geoprocessing_messages"]:
                response["geoprocessing_messages"] = gp_msgs

        except Exception as exc:
            response["success"] = False
            response["error_code"] = "EXECUTION_ERROR"
            response["message"] = str(exc)
            response["execution_error"] = {
                "error": str(exc),
                "type": type(exc).__name__,
                "traceback": traceback.format_exc(),
            }
            response["geoprocessing_messages"] = self._collect_gp_messages()
        finally:
            response["undoable"] = False
            response["duration_ms"] = int((time.perf_counter() - started) * 1000)
            os.makedirs(os.path.dirname(os.path.abspath(response_json_path)), exist_ok=True)
            with open(response_json_path, "w", encoding="utf-8") as f:
                json.dump(response, f, default=str)

    def _run_service_method(self, service_cls, tool_name, args, aprx, response):
        method = getattr(service_cls, tool_name, None)
        if method is None:
            response["success"] = False
            response["error_code"] = "EXECUTION_ERROR"
            response["message"] = f"Tool '{tool_name}' not found on {service_cls.__name__}."
            return

        call_kwargs = dict(args)
        sig = inspect.signature(method)
        if "aprx" in sig.parameters:
            call_kwargs["aprx"] = aprx
        if "use_bridge" in sig.parameters:
            call_kwargs["use_bridge"] = False

        tool_result = method(**call_kwargs)
        if isinstance(tool_result, dict):
            ok = bool(tool_result.get("success", False))
            response["success"] = ok
            response["result"] = tool_result
            if not ok:
                response["error_code"] = tool_result.get("error_code") or "EXECUTION_ERROR"
                response["message"] = tool_result.get("error") or tool_result.get("message") or "Tool execution failed."
        else:
            response["success"] = True
            response["result"] = tool_result

    def _run_execute_arcpy_code(self, args, response):
        code = args.get("code", "")
        return_variables = args.get("return_variables")

        stdout_capture = io.StringIO()
        stderr_capture = io.StringIO()
        old_stdout = sys.stdout
        old_stderr = sys.stderr

        sys.stdout = stdout_capture
        sys.stderr = stderr_capture

        execution_context = {
            "arcpy": arcpy,
            "__name__": "__main__",
        }

        exec_error = None
        try:
            exec(code, execution_context)
        except Exception as exc:
            exec_error = {
                "error": str(exc),
                "type": type(exc).__name__,
                "traceback": traceback.format_exc(),
            }
        finally:
            sys.stdout = old_stdout
            sys.stderr = old_stderr

        response["stdout"] = stdout_capture.getvalue()
        response["stderr"] = stderr_capture.getvalue()
        response["geoprocessing_messages"] = self._collect_gp_messages()

        variables_result = {}
        if return_variables:
            for var_name in return_variables:
                if var_name in execution_context:
                    val = execution_context[var_name]
                    if isinstance(val, (str, int, float, bool, list, dict, type(None))):
                        variables_result[var_name] = val
                    else:
                        variables_result[var_name] = str(val)

        if exec_error:
            response["success"] = False
            response["error_code"] = "EXECUTION_ERROR"
            response["message"] = exec_error["error"]
            response["execution_error"] = exec_error
            response["variables"] = None
        else:
            response["success"] = True
            response["variables"] = variables_result
            response["result"] = {
                "success": True,
                "stdout": response["stdout"],
                "stderr": response["stderr"],
                "geoprocessing_messages": "\n".join(response["geoprocessing_messages"]),
                "variables": variables_result,
                "undoable": False,
            }

    @staticmethod
    def _collect_gp_messages():
        try:
            raw = arcpy.GetMessages(0)
            if not raw:
                return []
            return [line for line in raw.splitlines() if line.strip()]
        except Exception:
            return []
