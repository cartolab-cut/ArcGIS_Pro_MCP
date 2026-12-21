"""Fast mocked unit tests for the MCP boundary adapter."""

import asyncio
from enum import Enum
import inspect
import unittest
from typing import Any, Dict

from mcp.server.mcpserver import MCPServer
from mcp.types import ToolAnnotations
from pydantic import Field

from arcgis_pro_mcp.models.base import BaseMCPModel, BaseMCPOutputModel
from arcgis_pro_mcp.tools._mcp_adapter import ToolSpec, register_mcp_tool, register_tool_specs


class _SampleMode(str, Enum):
    FAST = "FAST"
    ACCURATE = "ACCURATE"


class _SampleRequest(BaseMCPModel):
    item: str = Field(description="Target item name.")
    mode: _SampleMode = Field(default=_SampleMode.FAST, description="Execution mode.")
    limit: int = Field(default=10, ge=1, le=50, description="Max rows (1-50).")


class _MismatchedRequest(BaseMCPModel):
    other_name: str = Field(description="Mismatched field.")


class _SampleOutput(BaseMCPOutputModel):
    success: bool
    name: str
    count: int


class TestMCPAdapter(unittest.TestCase):
    def test_success_with_output_model_emits_closed_schema_and_structured_content(self):
        server = MCPServer("test-adapter-ok")

        def sample_read(item: str) -> Dict[str, Any]:
            """Read a sample item."""
            return {"success": True, "name": item, "count": 3, "undocumented_extra": "ignored"}

        register_mcp_tool(
            server,
            sample_read,
            annotations=ToolAnnotations(readOnlyHint=True, openWorldHint=False),
            output_model=_SampleOutput,
        )

        async def _run():
            tools = await server.list_tools()
            self.assertEqual(len(tools), 1)
            tool = tools[0]
            self.assertIsNotNone(tool.output_schema)
            self.assertIn("properties", tool.output_schema)
            self.assertNotIn("additionalProperties", tool.output_schema)
            self.assertEqual(tool.annotations.open_world_hint, False)

            result = await server.call_tool("sample_read", {"item": "roads"})
            self.assertFalse(result.is_error)
            self.assertEqual(
                result.structured_content,
                {"success": True, "name": "roads", "count": 3},
            )

        asyncio.run(_run())

    def test_error_shapes_set_is_error_and_strip_traceback(self):
        server = MCPServer("test-adapter-err")
        error_payloads: Dict[str, Dict[str, Any]] = {
            "direct": {"success": False, "error": "Dataset not found"},
            "arcpy_safe": {
                "success": False,
                "error": "ERROR 000732: Input does not exist",
                "error_type": "ExecuteError",
                "geoprocessing_messages": ["Failed to execute (Buffer)."],
                "traceback": "Traceback (most recent call last):\n  File 'x.py', line 1\nExecuteError",
            },
            "bridge": {
                "success": False,
                "error_code": "BRIDGE_PAUSED",
                "error": "Bridge is paused",
                "message": "Resume the ArcGIS Pro add-in",
                "undoable": False,
            },
            "exec_code": {
                "success": False,
                "execution_error": {"error": "NameError: name 'x' is not defined"},
            },
            "extension": {
                "success": False,
                "result": "NotLicensed",
                "message": "Spatial Analyst license unavailable",
            },
            "export_map": {
                "success": False,
                "error": "Layout 'Main' not found",
                "available_layouts": ["Layout1", "Layout2"],
            },
        }

        def failing_tool(kind: str) -> Dict[str, Any]:
            """Return a mocked failure payload."""
            return error_payloads[kind]

        register_mcp_tool(
            server,
            failing_tool,
            annotations=ToolAnnotations(readOnlyHint=True, openWorldHint=False),
            output_model=_SampleOutput,
        )

        async def _run():
            for kind in error_payloads:
                with self.subTest(kind=kind):
                    if kind == "arcpy_safe":
                        with self.assertLogs("arcgis_pro_mcp.tools._mcp_adapter", level="WARNING") as logs:
                            res = await server.call_tool("failing_tool", {"kind": kind})
                        self.assertTrue(any("Traceback (most recent call last)" in m for m in logs.output))
                    else:
                        res = await server.call_tool("failing_tool", {"kind": kind})

                    self.assertTrue(res.is_error)
                    self.assertIsNone(res.structured_content)
                    text = res.content[0].text
                    self.assertNotIn("Traceback (most recent call last)", text)

                    if kind == "arcpy_safe":
                        self.assertIn("ExecuteError", text)
                        self.assertIn("Geoprocessing messages: Failed to execute (Buffer).", text)
                    elif kind == "bridge":
                        self.assertIn("[BRIDGE_PAUSED]", text)
                    elif kind == "exec_code":
                        self.assertIn("NameError", text)
                    elif kind == "extension":
                        self.assertIn("Spatial Analyst license unavailable", text)
                    elif kind == "export_map":
                        self.assertIn("Available layouts: Layout1, Layout2", text)

        asyncio.run(_run())

    def test_request_model_binding_and_untyped_omits_output_schema(self):
        server = MCPServer("test-adapter-request-binding")

        def run_sample(item: str, mode: str = "FAST", limit: int = 10) -> Dict[str, Any]:
            """Run sample operation."""
            req = _SampleRequest(item=item, mode=mode, limit=limit)
            return {"success": True, **req.model_dump()}

        def ping() -> Dict[str, Any]:
            """Ping server."""
            return {"success": True}

        register_tool_specs(
            server,
            (
                ToolSpec(
                    fn=run_sample,
                    annotations=ToolAnnotations(readOnlyHint=True, openWorldHint=False),
                    request_model=_SampleRequest,
                ),
                ToolSpec(
                    fn=ping,
                    annotations=ToolAnnotations(readOnlyHint=True, openWorldHint=False),
                    output_model=_SampleOutput,
                ),
            ),
        )

        async def _run():
            tools = {t.name: t for t in await server.list_tools()}
            self.assertEqual(set(tools), {"run_sample", "ping"})

            run_tool = tools["run_sample"]
            self.assertIsNone(run_tool.output_schema)
            props = run_tool.input_schema["properties"]
            self.assertEqual(props["item"]["description"], "Target item name.")
            self.assertEqual(props["limit"]["minimum"], 1)
            self.assertEqual(props["limit"]["maximum"], 50)
            defs = run_tool.input_schema.get("$defs", {})
            self.assertIn("_SampleMode", defs)
            self.assertEqual(defs["_SampleMode"]["enum"], ["FAST", "ACCURATE"])

            self.assertIsNotNone(tools["ping"].output_schema)

        asyncio.run(_run())

    def test_request_model_mismatch_raises_value_error(self):
        server = MCPServer("test-adapter-mismatch")

        def bad_tool(item: str) -> Dict[str, Any]:
            """Tool with mismatched schema."""
            return {"success": True}

        with self.assertRaises(ValueError) as ctx:
            register_mcp_tool(
                server,
                bad_tool,
                annotations=ToolAnnotations(readOnlyHint=True, openWorldHint=False),
                request_model=_MismatchedRequest,
            )
        self.assertIn("bad_tool", str(ctx.exception))
        self.assertIn("_MismatchedRequest", str(ctx.exception))

    def test_request_model_default_and_requiredness_mismatch_raises_value_error(self):
        server = MCPServer("test-adapter-default-mismatch")

        def wrong_default(item: str, mode: str = "FAST", limit: int = 25) -> Dict[str, Any]:
            return {"success": True}

        with self.assertRaises(ValueError) as default_ctx:
            register_mcp_tool(
                server,
                wrong_default,
                annotations=ToolAnnotations(readOnlyHint=True, openWorldHint=False),
                request_model=_SampleRequest,
            )
        self.assertIn("Default mismatch", str(default_ctx.exception))

        def wrong_requiredness(item: str = "x", mode: str = "FAST", limit: int = 10) -> Dict[str, Any]:
            return {"success": True}

        with self.assertRaises(ValueError) as req_ctx:
            register_mcp_tool(
                server,
                wrong_requiredness,
                annotations=ToolAnnotations(readOnlyHint=True, openWorldHint=False),
                request_model=_SampleRequest,
            )
        self.assertIn("Requiredness mismatch", str(req_ctx.exception))

    def test_bridge_service_facades_expose_aprx_and_use_bridge(self):
        from arcgis_pro_mcp.tools.cartography.service import CartographyService
        from arcgis_pro_mcp.tools.projects.service import ProjectService

        checked = 0
        for service_cls in (ProjectService, CartographyService):
            for name, member in service_cls.__dict__.items():
                if name.startswith("_") or name == "parse_color_spec":
                    continue
                fn = getattr(service_cls, name)
                if not callable(fn):
                    continue
                params = inspect.signature(fn).parameters
                if "project_path" not in params:
                    continue
                checked += 1
                self.assertIn("aprx", params, f"{service_cls.__name__}.{name} missing 'aprx'")
                self.assertIn("use_bridge", params, f"{service_cls.__name__}.{name} missing 'use_bridge'")
        self.assertEqual(checked, 10)

    def test_typed_output_models_accept_local_and_bridge_payloads(self):
        from arcgis_pro_mcp.models.outputs import (
            DescribeDatasetOutput,
            DescribeRasterOutput,
            InspectProjectOutput,
            ListGdbContentsOutput,
            ListMapLayersOutput,
            QueryFeaturesOutput,
            SystemInfoOutput,
        )

        validated = [
            InspectProjectOutput.model_validate(
                {
                    "success": True,
                    "project_path": "C:/temp/demo.aprx",
                    "default_geodatabase": "C:/temp/demo.gdb",
                    "default_toolbox": "C:/temp/demo.tbx",
                    "home_folder": "C:/temp",
                    "maps": [{"name": "Map", "layer_count": 1}],
                    "layouts": [],
                }
            ),
            InspectProjectOutput.model_validate(
                {
                    "success": True,
                    "project_path": "C:/temp/demo.aprx",
                    "maps": [],
                    "layouts": [],
                    "undoable": False,
                }
            ),
            ListMapLayersOutput.model_validate(
                {
                    "success": True,
                    "project_path": "C:/temp/demo.aprx",
                    "map_name": "Map",
                    "layers": [{"name": "Roads"}],
                    "tables": [],
                }
            ),
            ListMapLayersOutput.model_validate(
                {
                    "success": True,
                    "project_path": "C:/temp/demo.aprx",
                    "map_name": "Map",
                    "layers": [],
                    "tables": [],
                    "undoable": False,
                }
            ),
            ListGdbContentsOutput.model_validate(
                {
                    "success": True,
                    "gdb_path": "C:/temp/demo.gdb",
                    "feature_datasets": [],
                    "standalone_feature_classes": ["Roads"],
                    "tables": [],
                    "rasters": [],
                    "total_items": 1,
                }
            ),
            DescribeDatasetOutput.model_validate(
                {
                    "success": True,
                    "path": "C:/temp/demo.gdb/Roads",
                    "name": "Roads",
                    "data_type": "FeatureClass",
                    "shape_type": "Polyline",
                }
            ),
            QueryFeaturesOutput.model_validate(
                {
                    "success": True,
                    "feature_class": "C:/temp/demo.gdb/Roads",
                    "where_clause": "1=1",
                    "returned_count": 1,
                    "total_matched_in_scan": 1,
                    "offset": 0,
                    "fields": ["OBJECTID"],
                    "records": [{"OBJECTID": 1}],
                }
            ),
            DescribeRasterOutput.model_validate(
                {
                    "success": True,
                    "raster_path": "C:/temp/dem.tif",
                    "band_count": 1,
                    "width_pixels": 100,
                    "height_pixels": 100,
                    "cell_size_x": 1.0,
                    "cell_size_y": 1.0,
                    "pixel_type": "F32",
                }
            ),
            SystemInfoOutput.model_validate(
                {
                    "success": True,
                    "product_name": "ArcGISPro",
                    "version": "3.8",
                    "build_number": "1234",
                    "install_dir": "C:/Program Files/ArcGIS/Pro",
                    "license_level": "ArcInfo",
                    "environment": {},
                    "extensions": {},
                }
            ),
        ]
        for model in validated:
            self.assertTrue(model.success)


if __name__ == "__main__":
    unittest.main()
