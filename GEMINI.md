# ArcGIS Pro MCP Project Rules (Antigravity)

> Canonical project rules and operational workflows live in [`RULES.md`](RULES.md) and [`SKILLS.md`](SKILLS.md) (also exposed via MCP Resources `arcgis://docs/rules` and `arcgis://docs/skills`).

## 1. Python Environment
- Always use the official ArcGIS Pro Conda Python environment for running tests, scripts, or the MCP server:
  `C:\Program Files\ArcGIS\Pro\bin\Python\envs\arcgispro-py3\python.exe`
- Never invoke system `python` or generic virtualenvs for ArcPy operations, as `arcpy` will not be found.
- Ensure `PYTHONIOENCODING=utf-8` is set when running Python commands.

## 2. Active Project Operations & Symbology Rules
- **Never Duplicate Projects**: Never create duplicate or updated project files (e.g., `<ProjectName>_updated.aprx`). Target ONLY the active project.
- **On-the-Fly Symbology (No Unprompted .lyrx Files)**: Do not generate `.lyrx` files when changing layer symbology (`export_lyrx=False` by default). Only generate a `.lyrx` file when explicitly requested.
- **Live Synchronization via `AI_Live_Sync.pyt`**: Stage active session modifications into `ai_live_action.py` using `arcpy.mp.ArcGISProject("CURRENT")` and run **Run AI Live Task** from `toolbox/AI_Live_Sync.pyt`.

## 3. Vertical-Slice Architecture & Testing
- Each tool category lives in `arcgis_pro_mcp/tools/<category>/` (`__init__.py`, `tools.py`, `schemas.py`, `service.py`) and exposes `register(server)` with `ToolAnnotations`.
- Expose all MCP tools in `arcgis_pro_mcp/tools/__init__.py` (`__all__`) and include the category in `TOOL_CATEGORIES`.
- Always verify changes by running:
  `& "C:\Program Files\ArcGIS\Pro\bin\Python\envs\arcgispro-py3\python.exe" test_server.py`
