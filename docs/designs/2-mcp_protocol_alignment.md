# Implementation Plan: MCP Protocol Alignment for ArcGIS Pro MCP Server

*   **Status:** Implemented

## Problem Statement
The ArcGIS Pro MCP Server (`arcgis_pro_mcp/`) previously exposed 39 tools that returned untyped `Dict[str, Any]` payloads for both successes and failures (`{"success": False, ...}`). As a result, MCP clients and LLMs did not receive standard protocol-level error signals (`isError: true`), raw Python tracebacks leaked into tool responses, high-chaining read/inspection tools lacked typed `outputSchema` definitions, `openWorldHint` was unset on tool annotations, and cross-cutting operational rules (Live Bridge recovery, extension checkout, workspace guards) were not surfaced in `MCPServer(instructions=...)`.

For project architecture and terminology (`Live Bridge`, `extension_scope`, `memory/` workspace, `ENABLE_ARCPY_EXEC`, `ARCGIS_BASE_DIR`, vertical slices), see [README.md](../../README.md) and [RULES.md](../../RULES.md).

## Goals & Non-Goals

### Goals
1. **MCP Error Signaling & Traceback Stripping:** Normalize tool failures into `CallToolResult(isError=True)` at tool registration time via a shared adapter (`arcgis_pro_mcp/tools/_mcp_adapter.py`), stripping raw tracebacks from MCP responses while preserving `Dict[str, Any]` returns for direct Python callers and [tests/test_server.py](../../tests/test_server.py).
2. **Typed `outputSchema` for 7 High-Chaining Read/Inspection Tools:** Expose closed Pydantic v2 output schemas for `inspect_project`, `list_map_layers`, `list_gdb_contents`, `describe_dataset`, `query_features`, `describe_raster`, and `get_arcgis_system_info`.
3. **Consolidated Server Instructions:** Expand `MCPServer(instructions=...)` in [server.py](../../arcgis_pro_mcp/server.py) to cover cross-cutting Live Bridge, extension, and workspace rules without duplicating boilerplate across 39 tool docstrings.
4. **`open_world_hint` Audit & Targeted Docstring Fixes:** Explicitly set `open_world_hint` on all 39 tools and fix two documented behavioral discrepancies (`export_map`, `query_features`).

### Non-Goals
- Do not add per-folder `README.md` files; keep [README.md](../../README.md) and [RULES.md](../../RULES.md) as the developer documentation.
- Do not define output models for the remaining 32 tools.
- Do not change the `ENABLE_ARCPY_EXEC` default (`true`) in [config.py](../../arcgis_pro_mcp/config.py) or alter `query_features` `limit=1000` / WKT caps (tracked separately).

---

## Alternatives Considered
1. **Modify all 39 tool functions to return `CallToolResult` / raise `ToolError` directly** — Rejected because it breaks existing `Dict[str, Any]` return contracts consumed by [tests/test_server.py](../../tests/test_server.py) and direct Python callers, and requires invasive edits across 39 files.
2. **Author typed `outputSchema` models for all 39 tools** — Rejected because mutating/geoprocessing tools have minimal chaining value while 39 schemas would bloat `tools/list` context size and maintenance overhead.
3. **Duplicate Live Bridge, extension, and error guidance in all 39 tool docstrings** — Rejected because it inflates `tools/list` payload size and creates 39-way documentation drift compared to `MCPServer(instructions=...)`.

## Risks & Mitigations
1. **Runtime `ValidationError` on `outputSchema` drift:** If a service returns an unexpected extra key, `extra="forbid"` would break tool calls. **Mitigation:** Inherit all 7 output models from a new `BaseMCPOutputModel` using `ConfigDict(extra="ignore")` so schemas remain closed (no `"additionalProperties": true`) while harmless extra keys are safely ignored at runtime.
2. **Loss of diagnostic tracebacks:** Stripping `traceback` from MCP responses hides stack traces from local developers. **Mitigation:** Log stripped tracebacks server-side via `logging.getLogger(__name__).warning(...)`.
3. **`tools/list` context window bloat:** Adding 7 output schemas and `openWorldHint` increases serialized `tools/list` size (measured baseline: `47,943` bytes across 39 tools). **Mitigation:** Keep nested fields as `Dict[str, Any]` / `List[Dict[str, Any]]` and enforce an automated assertion ceiling of `<= 60,000` bytes.

---

## Phased Implementation Plan

### Phase 1: Boundary Adapter, Output Base Model & Mocked Unit Tests

#### [MODIFY] [base.py](../../arcgis_pro_mcp/models/base.py)
Add `BaseMCPOutputModel(BaseModel)` with `model_config = ConfigDict(extra="ignore")` alongside existing `BaseMCPModel` (`extra="allow"` remains for input models).

#### [NEW] `arcgis_pro_mcp/tools/_mcp_adapter.py`
Create `register_mcp_tool(server: MCPServer, fn: Callable[..., Any], annotations: ToolAnnotations, output_model: type[BaseModel] | None = None) -> None`:
- Wraps `fn` with `@functools.wraps(fn)`.
- **Verified `MCPServer` Contract:** When `output_model` is provided, sets `wrapper.__annotations__ = {**getattr(fn, "__annotations__", {}), "return": output_model}`. Registers via `server.add_tool(wrapper, annotations=annotations)` (verified on the installed `mcp` SDK: `MCPServer.add_tool` automatically emits `outputSchema` from the return annotation, validates `dict` returns into `structured_content` on success, and bypasses `output_model` validation when `CallToolResult(..., isError=True)` is returned on failure).
- **Success Path:** Returns the raw `res` from `fn(**kwargs)` unchanged.
- **Error Path (`isinstance(res, dict) and res.get("success") is False`):**
  - If `res.get("traceback")` is present, logs it server-side via `logger.warning("Tool %s failed:\n%s", fn.__name__, res["traceback"])` and never includes `traceback` in the MCP response.
  - Formats `TextContent(type="text", text=...)` deterministically from structured keys (no free-text regex/substring heuristics):
    - Primary message: `res.get("error") or res.get("message") or (res.get("execution_error") or {}).get("error") or res.get("result") or "Tool execution failed."`
    - Prefix `[<error_code>] ` when `res.get("error_code")` is present (Live Bridge errors: `BRIDGE_NOT_RUNNING`, `BRIDGE_PAUSED`, `BRIDGE_BUSY`, `PROJECT_MISMATCH`, `CANCELLED`, `TIMEOUT`, `UNAUTHORIZED`, `EXECUTION_ERROR`).
    - Append ` (<error_type>)` when `res.get("error_type")` is present.
    - Append `\nGeoprocessing messages: <joined>` when `res.get("geoprocessing_messages")` is non-empty.
    - Append `\nAvailable layouts: <joined>` when `res.get("available_layouts")` is non-empty.
  - Returns `CallToolResult(content=[TextContent(type="text", text=text)], isError=True)`.

#### [NEW] `tests/test_mcp_adapter.py`
Add fast mocked unit tests covering:
- Success return with `output_model` populates `output_schema` (without `"additionalProperties": true`) and `structured_content`, with `is_error=False`.
- All 4 error shapes (`direct validation`, `@arcpy_safe` with `traceback`, `make_bridge_error`, and `execute_arcpy_code` / `manage_extension` / `export_map` shapes) return `is_error=True`, `structured_content=None`, and never leak `Traceback (most recent call last)`.
- Stripped tracebacks are logged via `logger.warning`.

**Phase 1 Checkpoint:**
```powershell
$env:PYTHONIOENCODING="utf-8"
& "C:\Program Files\ArcGIS\Pro\bin\Python\envs\arcgispro-py3\python.exe" -m unittest tests/test_bridge_client.py tests/test_mcp_adapter.py
```

---

### Phase 2: Typed Output Models, Tool Registrations & Server Instructions

#### [NEW] `arcgis_pro_mcp/models/outputs.py`
Define 7 Pydantic v2 models inheriting from `BaseMCPOutputModel` (`extra="ignore"`), using `Dict[str, Any]` / `List[Dict[str, Any]]` for nested structures to keep `tools/list` compact:
1. `InspectProjectOutput`:
   - `success: bool`, `project_path: str`, `default_geodatabase: Optional[str] = None`, `default_toolbox: Optional[str] = None`, `home_folder: Optional[str] = None`, `maps: List[Dict[str, Any]] = Field(default_factory=list)`, `layouts: List[Dict[str, Any]] = Field(default_factory=list)`, `undoable: Optional[bool] = None`
2. `ListMapLayersOutput`:
   - `success: bool`, `project_path: str`, `map_name: str`, `layers: List[Dict[str, Any]] = Field(default_factory=list)`, `tables: List[Dict[str, Any]] = Field(default_factory=list)`, `undoable: Optional[bool] = None`
3. `ListGdbContentsOutput`:
   - `success: bool`, `gdb_path: str`, `feature_datasets: List[Dict[str, Any]] = Field(default_factory=list)`, `standalone_feature_classes: List[str] = Field(default_factory=list)`, `tables: List[str] = Field(default_factory=list)`, `rasters: List[str] = Field(default_factory=list)`, `total_items: int`
4. `DescribeDatasetOutput`:
   - `success: bool`, `path: str`, `name: str`, `data_type: str`, `spatial_reference: Optional[Dict[str, Any]] = None`, `extent: Optional[Dict[str, Any]] = None`, `shape_type: Optional[str] = None`, `fields: Optional[List[Dict[str, Any]]] = None`, `record_count: Optional[int] = None`
5. `QueryFeaturesOutput`:
   - `success: bool`, `feature_class: str`, `where_clause: str`, `returned_count: int`, `total_matched_in_scan: int`, `offset: int`, `fields: List[str]`, `records: List[Dict[str, Any]]`
6. `DescribeRasterOutput`:
   - `success: bool`, `raster_path: str`, `format: Optional[str] = None`, `band_count: int`, `width_pixels: int`, `height_pixels: int`, `cell_size_x: float`, `cell_size_y: float`, `pixel_type: str`, `no_data_value: Any = None`, `extent: Optional[Dict[str, Any]] = None`, `spatial_reference: Optional[Dict[str, Any]] = None`, `statistics: Optional[Dict[str, Any]] = None`
7. `SystemInfoOutput`:
   - `success: bool`, `product_name: str`, `version: str`, `build_number: str`, `install_dir: str`, `license_level: str`, `environment: Dict[str, Any]`, `extensions: Dict[str, Any]`

#### [MODIFY] [server.py](../../arcgis_pro_mcp/server.py)
Set `MCPServer(instructions=...)` to the following concise static string:
```python
instructions=(
    "ArcGIS Pro MCP Server for GIS project inspection, geoprocessing, data management, "
    "cartography, raster analysis, and scripting. "
    "Live Bridge: when an .aprx is open in ArcGIS Pro, project/layer mutations route through "
    "the Live Bridge add-in; on BRIDGE_NOT_RUNNING, BRIDGE_PAUSED, PROJECT_MISMATCH, BRIDGE_BUSY, "
    "UNAUTHORIZED, CANCELLED, or TIMEOUT errors, follow the returned error message or ask the user "
    "to check the ArcGIS Pro add-in state. "
    "Use memory/ for temporary intermediate outputs, rely on automatic Spatial/3D Analyst checkout "
    "for surface raster tools, and respect ARCGIS_BASE_DIR / ENABLE_ARCPY_EXEC environment guards. "
    "Read resource arcgis://docs/rules for full operational rules."
)
```

#### [MODIFY] All 8 Category Registration Files
Route all 39 `server.add_tool(...)` calls through `register_mcp_tool(...)`, attach the 7 `output_model` classes, and explicitly set `open_world_hint` (`False` for 36 local tools; `True` for `set_basemap`, `run_geoprocessing_tool`, `execute_arcpy_code`):
- [arcgis_pro_mcp/tools/system/__init__.py](../../arcgis_pro_mcp/tools/system/__init__.py) (`SystemInfoOutput` on `get_arcgis_system_info`; all 3 `open_world_hint=False`)
- [arcgis_pro_mcp/tools/projects/__init__.py](../../arcgis_pro_mcp/tools/projects/__init__.py) (`InspectProjectOutput` on `inspect_project`, `ListMapLayersOutput` on `list_map_layers`; `open_world_hint=True` on `set_basemap`, `False` on other 6)
- [arcgis_pro_mcp/tools/cartography/__init__.py](../../arcgis_pro_mcp/tools/cartography/__init__.py) (all 4 `open_world_hint=False`)
- [arcgis_pro_mcp/tools/geoprocessing/__init__.py](../../arcgis_pro_mcp/tools/geoprocessing/__init__.py) (`open_world_hint=True` on `run_geoprocessing_tool`, `False` on other 5)
- [arcgis_pro_mcp/tools/data_management/__init__.py](../../arcgis_pro_mcp/tools/data_management/__init__.py) (`ListGdbContentsOutput` on `list_gdb_contents`, `DescribeDatasetOutput` on `describe_dataset`; all 7 `open_world_hint=False`)
- [arcgis_pro_mcp/tools/analysis/__init__.py](../../arcgis_pro_mcp/tools/analysis/__init__.py) (`QueryFeaturesOutput` on `query_features`; all 5 `open_world_hint=False`)
- [arcgis_pro_mcp/tools/raster/__init__.py](../../arcgis_pro_mcp/tools/raster/__init__.py) (`DescribeRasterOutput` on `describe_raster`; all 6 `open_world_hint=False`)
- [arcgis_pro_mcp/tools/scripting/__init__.py](../../arcgis_pro_mcp/tools/scripting/__init__.py) (`open_world_hint=True` on `execute_arcpy_code`)

**Phase 2 Checkpoint:**
Re-run mocked unit tests and verify `create_server().list_tools()` succeeds with 39 tools.

---

### Phase 3: Docstring Clarifications & Integration Verification

#### [MODIFY] Targeted Docstring Updates (2 Files Only)
Update docstrings only for the two behavioral discrepancies below; do not add `Returns:` or `Errors:` sections to other tools:
- [arcgis_pro_mcp/tools/projects/export_map.py](../../arcgis_pro_mcp/tools/projects/export_map.py): note that `width`/`height` are currently unused (exports use Layout MapFrame dimensions + `resolution_dpi`).
- [arcgis_pro_mcp/tools/analysis/query_features.py](../../arcgis_pro_mcp/tools/analysis/query_features.py): note that `geometry_wkt` is returned inside each item of `records` and unknown/geometry field names are silently skipped.

#### [MODIFY] [tests/test_server.py](../../tests/test_server.py)
Add protocol-level assertions:
- `len(tools) == 39` and every tool has `annotations.openWorldHint is not None` (`True` only on `set_basemap`, `run_geoprocessing_tool`, `execute_arcpy_code`).
- All 7 typed read tools expose `output_schema` with non-empty `properties` and no `"additionalProperties": true`, and validate against live `service.py` outputs.
- Calling a failing tool via `server.call_tool(...)` returns `is_error=True` and does not contain `Traceback (most recent call last)`.
- Serialized `tools/list` JSON UTF-8 byte size is `<= 60_000` bytes (baseline: `47,943` bytes).

**Phase 3 Final Verification Checkpoint:**
```powershell
$env:PYTHONIOENCODING="utf-8"
& "C:\Program Files\ArcGIS\Pro\bin\Python\envs\arcgispro-py3\python.exe" -m unittest discover
```
