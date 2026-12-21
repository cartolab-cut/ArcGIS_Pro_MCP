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
- **Live Bridge Add-in for Open ArcGIS Pro Sessions**:
  - When ArcGIS Pro 3.8 is open and the **MCP Live Bridge Add-in** (`ArcGISProMCP.esriAddinX`) is connected, `%LOCALAPPDATA%\ArcGISProMCP\bridge.json` advertises the ephemeral `127.0.0.1:<port>` endpoint, PID, 256-bit bearer token, state (`connected` | `paused`), and active `project_path`.
  - Project/cartography tools and `execute_arcpy_code` calls targeting `CURRENT` (`target_active_pro=True` or `ArcGISProject("CURRENT")`) execute live inside ArcGIS Pro and return structured JSON results (`undoable: false`).
  - Never silently fall back to file staging or duplicate `.aprx` files on lock/pause/disconnect; surface explicit error codes (`BRIDGE_NOT_RUNNING`, `BRIDGE_PAUSED`, `BRIDGE_BUSY`, `PROJECT_MISMATCH`, `UNAUTHORIZED`, `CANCELLED`, `TIMEOUT`, `EXECUTION_ERROR`).
  - In-process `execute_arcpy_code` requires both `ENABLE_ARCPY_EXEC=true` and the Dockpane's explicit opt-in toggle.
  - When ArcGIS Pro is closed, standalone data tools and unlocked `.aprx` operations run directly in headless `arcgispro-py3`.

---

## 3. Security & Resource Lifecycle Guards

- **Path Sanitization**: All file system and dataset paths must pass through `sanitize_path` (`arcgis_pro_mcp/utils.py`) to normalize paths, reject null bytes, and enforce `ARCGIS_BASE_DIR` traversal bounds when configured.
- **Dynamic Code Execution Guard**: `execute_arcpy_code` is gated by `ENABLE_ARCPY_EXEC` in `arcgis_pro_mcp/config.py` (controlled via the `ENABLE_ARCPY_EXEC` environment variable).
- **Extension License Lifecycle**: All Spatial Analyst (`Spatial`) and 3D Analyst (`3D`) operations must run inside `extension_scope(...)` so licenses are checked back in immediately after execution.
- **In-Memory Scratch Outputs**: Prefer `memory/` workspaces (e.g., `memory/temp_stats_tbl`) for intermediate tabular outputs and clean up temporary datasets after reading results.

---

## 4. Vertical-Slice Contributor Rules

- Each tool discipline lives as a compact vertical slice under `arcgis_pro_mcp/tools/<category>/` containing:
  - `__init__.py` — exports public tools, service class, and `register(server: MCPServer)` calling `register_tool_specs(server, TOOL_SPECS)` (`arcgis_pro_mcp/tools/_mcp_adapter.py`).
  - `schemas.py` — single source of truth for Pydantic v2 request models (inheriting `BaseMCPModel` with `Field(description=...)`, `Enum`/`Literal`, and range constraints) and any discipline `BaseMCPOutputModel` schemas (re-exported via `arcgis_pro_mcp/models/outputs.py`).
  - `tools.py` — `@arcpy_safe` MCP tool adapters with concise 1–2 sentence docstrings (no duplicated `Parameters:` blocks) plus `TOOL_SPECS` co-locating `ToolAnnotations` (`read_only_hint`, `destructive_hint`, `idempotent_hint`, `open_world_hint`), `request_model`, and optional `output_model` (automatically binding `request_model` metadata into MCP `inputSchema`, enforcing exact parameter parity, and setting `structured_output=(output_model is not None)`).
  - `service.py` — pure ArcPy execution logic decoupled from MCP transport details (large services such as `projects` and `cartography` split internal logic into `_*.py` submodules behind a `staticmethod` service facade and share Live Bridge helpers from `arcgis_pro_mcp/tools/_bridge_helpers.py`).
- Expose every new MCP tool in `arcgis_pro_mcp/tools/__init__.py` (`__all__`) and ensure its category is included in `TOOL_CATEGORIES` for `register_all_tools(server)`.
- Verify all changes by running:
  ```powershell
  $env:PYTHONIOENCODING="utf-8"
  & "C:\Program Files\ArcGIS\Pro\bin\Python\envs\arcgispro-py3\python.exe" -m unittest discover
  ```
