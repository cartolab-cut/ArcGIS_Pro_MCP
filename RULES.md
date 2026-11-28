# ArcGIS Pro MCP Server Rules

Canonical operational, security, and architectural rules for AI assistants, MCP clients, and contributors working with the **ArcGIS Pro MCP Server**. Also exposed via the MCP resource `arcgis://docs/rules`.

---

## 1. Python Environment

- **Always** use the official ArcGIS Pro Conda Python environment when running the server, scripts, or tests:
  ```powershell
  C:\Program Files\ArcGIS\Pro\bin\Python\envs\arcgispro-py3\python.exe
  ```
- **Never** invoke system `python` or generic virtualenvs for ArcPy operations, as `arcpy` is bound to the ArcGIS Pro Conda distribution.
- **Always** set `PYTHONIOENCODING=utf-8` when executing Python commands on Windows.

---

## 2. Active ArcGIS Pro Project & Symbology Rules

- **Never Duplicate Projects**: Never create duplicate or updated project files (e.g., `<ProjectName>_updated.aprx`). Target only the active `.aprx` project.
- **On-the-Fly Symbology (No Unprompted `.lyrx` Files)**: Update layer symbology directly on the layer in the project (`export_lyrx=False` by default). Generate standalone `.lyrx` files only when explicitly requested (`create_layer_file` or `export_lyrx=True`).
- **Live Synchronization via `AI_Live_Sync.pyt`**:
  - When an `.aprx` is locked by an open ArcGIS Pro GUI session, stage modifications (symbology, basemaps, coordinate systems, selections, view extents) into `ai_live_action.py` targeting `arcpy.mp.ArcGISProject("CURRENT")`.
  - Synchronize changes into the active map view by running **Run AI Live Task** from `toolbox/AI_Live_Sync.pyt`.

---

## 3. Security & Resource Lifecycle Guards

- **Path Sanitization**: All file system and dataset paths must pass through `sanitize_path` (`arcgis_pro_mcp/utils.py`) to normalize paths, reject null bytes, and enforce `ARCGIS_BASE_DIR` traversal bounds when configured.
- **Dynamic Code Execution Guard**: `execute_arcpy_code` is gated by `ENABLE_ARCPY_EXEC` in `arcgis_pro_mcp/config.py` (controlled via the `ENABLE_ARCPY_EXEC` environment variable).
- **Extension License Lifecycle**: All Spatial Analyst (`Spatial`) and 3D Analyst (`3D`) operations must run inside `extension_scope(...)` so licenses are checked back in immediately after execution.
- **In-Memory Scratch Outputs**: Prefer `memory/` workspaces (e.g., `memory/temp_stats_tbl`) for intermediate tabular outputs and clean up temporary datasets after reading results.

---

## 4. Vertical-Slice Contributor Rules

- Each tool domain lives as a self-contained vertical slice under `arcgis_pro_mcp/tools/<category>/` containing:
  - `__init__.py` — exports public tools, service class, and `register(server: MCPServer)` with explicit `ToolAnnotations` (`read_only_hint`, `destructive_hint`, `idempotent_hint`).
  - `tools.py` — thin `@arcpy_safe` MCP tool adapters validating inputs with Pydantic v2 schemas.
  - `schemas.py` — Pydantic v2 request models inheriting from `BaseMCPModel`.
  - `service.py` — pure ArcPy execution logic decoupled from MCP transport details.
- Expose every new MCP tool in `arcgis_pro_mcp/tools/__init__.py` (`__all__`) and ensure its category is included in `TOOL_CATEGORIES` for `register_all_tools(server)`.
- Verify all changes by running:
  ```powershell
  $env:PYTHONIOENCODING="utf-8"
  & "C:\Program Files\ArcGIS\Pro\bin\Python\envs\arcgispro-py3\python.exe" test_server.py
  ```
