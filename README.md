# ArcGIS Pro Model Context Protocol (MCP) Server

[![MCP SDK](https://img.shields.io/badge/MCP%20SDK-2.0+-blue.svg)](https://modelcontextprotocol.io)
[![ArcGIS Pro](https://img.shields.io/badge/ArcGIS%20Pro-3.0+-green.svg)](https://www.esri.com/en-us/arcgis/products/arcgis-pro/overview)
[![Python](https://img.shields.io/badge/Python-3.9+-blue.svg)](https://www.python.org/)
[![Pydantic](https://img.shields.io/badge/Pydantic-v2.0+-e92063.svg)](https://docs.pydantic.dev/)

A **Model Context Protocol (MCP)** server that connects MCP clients (such as Claude Desktop, Antigravity, Cursor, and VS Code) to **ArcGIS Pro** and **ArcPy**.

It enables AI assistants to inspect `.aprx` projects, run geoprocessing tools, configure map symbology and labeling, manage file geodatabases, query features with SQL, process elevation rasters, and run multi-step ArcPy Python scripts.

---

## Key Features

- **Vertical-Slice MCP Architecture**: Organized around MCP primitives (`tools/<category>/`, `resources/`, `prompts/`), where each tool slice co-locates its `@arcpy_safe` MCP adapters (`tools.py`), **Pydantic v2** request schemas (`schemas.py`), ArcPy service (`service.py`), and `ToolAnnotations` registration (`__init__.py`).
- **Cartography and Symbology (`arcpy.mp`)**: Configures `SimpleRenderer`, `UniqueValueRenderer`, and `GraduatedColorsRenderer` (Jenks Natural Breaks, Quantile, Equal Interval), Arcade dynamic labeling, and `.lyrx` export/import.
- **Live Sync for Locked `.aprx` Sessions (`AI_Live_Sync.pyt`)**: When an open ArcGIS Pro session locks an `.aprx` file, mutating tools stage Python commands into `ai_live_action.py` so the included Python Toolbox can apply updates inside the active session without restarting ArcGIS Pro.
- **Project and Map Automation**: Inspects `.aprx` projects, lists layers and field schemas, adds spatial data to maps, updates basemaps and map coordinate systems, and exports layouts to PNG, JPEG, PDF, or TIFF.
- **Geoprocessing and Spatial Analysis**: Exposes typed tools for Buffer, Clip, Intersect, Spatial Join, and Dissolve alongside `run_geoprocessing_tool` for dynamic ArcPy tool execution.
- **Geodatabase and Data Management**: Creates File Geodatabases (`.gdb`) and feature classes with custom coordinate systems (EPSG/WKID), inspects schemas, adds fields, deletes datasets, and exports between Feature Class, Shapefile, and GeoJSON.
- **Attribute Queries and Selections**: Queries records via `arcpy.da.SearchCursor` with SQL `WHERE` clauses, pagination, and optional WKT geometries; runs field calculations, attribute/location selections, and summary statistics.
- **Raster and Surface Analysis**: Inspects raster metadata and statistics, extracts rasters by mask, and derives hillshade, slope, aspect, and elevation contours.
- **Dynamic ArcPy Scripting (`execute_arcpy_code`)**: Runs custom Python/ArcPy scripts and returns captured `stdout`, `stderr`, ArcPy geoprocessing messages, and requested variable values.
- **Universal Rules, Skills, Resources, and Prompts**: Exposes live system resources (`arcgis://system/info`, `arcgis://system/toolboxes`, `arcgis://system/environments`), universal governance/playbook resources (`arcgis://docs/rules`, `arcgis://docs/skills` backed by [`RULES.md`](RULES.md) and [`SKILLS.md`](SKILLS.md)), and workflow prompts (`gis_spatial_analyst`, `geoprocessing_debugger`, `cartography_specialist`).

---

## Architecture, Scope, and Security

### Architecture and Data Flow

```mermaid
flowchart LR
    Client["MCP Client (stdio / sse / streamable-http)"] --> Server["server.py"]
    Server --> Tools["tools/<category>/ (tools.py + schemas.py)"]
    Server --> Resources["resources/ (system + RULES.md / SKILLS.md)"]
    Server --> Prompts["prompts/"]
    Tools --> Services["tools/<category>/service.py"]
    Services --> ArcPy["arcpy"]
    ArcPy --> Data[".aprx / .gdb / rasters"]
    Services -. "OSError (.aprx locked)" .-> Stage["ai_live_action.py"]
    Stage --> Toolbox["AI_Live_Sync.pyt (Run AI Live Task in ArcGIS Pro)"]
```

Tools are organized into three execution tiers:

1. **Dedicated typed tools**: Schema-validated wrappers for common project, cartography, geoprocessing, data management, query, and raster workflows.
2. **Dynamic geoprocessing runner (`run_geoprocessing_tool`)**: Invokes ArcPy geoprocessing tools by name (for example `Buffer_analysis`, `Dissolve_management`, or any `arcpy` / `arcpy.gp` tool available under the active license and extensions).
3. **Custom Python runner (`execute_arcpy_code`)**: Executes arbitrary Python/ArcPy code blocks for multi-step workflows and returns captured output streams, messages, and requested `return_variables`.

### Scope and Constraints

- **Operating System and License**: Windows only; requires a local ArcGIS Pro desktop installation and valid Esri license. Surface raster tools (`create_hillshade`, `calculate_slope`, `calculate_aspect`, `create_contours`) require the **Spatial Analyst** or **3D Analyst** extension; `extract_raster_by_mask` uses Spatial Analyst `ExtractByMask` when available and falls back to `arcpy.management.Clip`.
- **Single-Process Synchronous Execution**: ArcPy calls run synchronously in one Python process with no background job queue. Settings changed via `set_arcgis_environment` mutate process-global `arcpy.env`.
- **`.aprx` State and Locking**: Project tools accept an explicit `project_path` per call and save directly when the `.aprx` is unlocked (or write to `save_copy_path` when supplied). When ArcGIS Pro holds a file lock (`OSError`), supported write operations (`add_layer_to_map`, `set_basemap`, `set_map_spatial_reference`, `set_layer_symbology`, `set_layer_labels`) stage commands in `ai_live_action.py` for manual execution inside ArcGIS Pro.
- **Tool-Specific Limits**: `query_features` clamps `limit` between `1` and `1000` rows per call. `export_map` renders via an existing Layout containing a `MAPFRAME_ELEMENT` for the target map using `resolution_dpi` and `format_type` (the `width` and `height` parameters are currently unused).

### Security and Trust Boundary

- **No Code Sandbox**: `execute_arcpy_code` executes Python via in-process `exec()` inside the host ArcGIS Pro Python environment without OS, filesystem, or AST sandboxing. Run this server only in a trusted local single-user environment unless scripting is disabled.
- **Environment Guardrails**:
  - `ENABLE_ARCPY_EXEC`: Set to `false` (defaults to `true`) to disable `execute_arcpy_code`.
  - `ARCGIS_BASE_DIR`: Optional directory path; when set, `sanitize_path` rejects paths outside that root directory (unset by default).
- **Network Transports**: Built-in `--transport sse` and `--transport streamable-http` modes have no built-in authentication or TLS. Keep `--host` bound to `127.0.0.1` for local use.

---

## Repository Structure

```text
ArcGIS_Pro_MCP/
├── arcgis_pro_mcp/
│   ├── __init__.py              # Package init (exports create_server, main)
│   ├── server.py                # MCP server factory, CLI parser, register_all_* calls
│   ├── config.py                # ArcGIS Pro detection (ARCGISPRO_HOME / registry) and security flags
│   ├── utils.py                 # Path sanitization, WCAG contrast, extension scope, live-action staging
│   ├── models/                  # Shared Pydantic base model & domain Enums
│   │   ├── __init__.py          # Exports BaseMCPModel and Enums
│   │   ├── base.py              # BaseMCPModel configuration
│   │   └── enums.py             # GeometryType, BasemapName, RendererType, etc.
│   ├── tools/                   # Categorized Vertical Slices (39 MCP tools + ToolAnnotations)
│   │   ├── __init__.py          # Consolidated tool exports (__all__) & register_all_tools()
│   │   ├── system/              # Info, licenses, workspaces, extensions
│   │   ├── projects/            # .aprx inspect, basemaps, CRS, export map
│   │   ├── cartography/         # Symbology, renderers, labels, .lyrx export
│   │   ├── geoprocessing/       # Buffer, clip, intersect, spatial join, dissolve, runner
│   │   ├── data_management/     # GDB creation, feature classes, export, schema, delete
│   │   ├── analysis/            # Queries, field calc, select by attribute/location, stats
│   │   ├── raster/              # Raster metadata, hillshade, slope, aspect, contours, mask
│   │   └── scripting/           # Dynamic ArcPy code runner
│   ├── resources/               # MCP Resources (system state & universal docs)
│   │   ├── __init__.py          # register_all_resources() + arcgis://system/*
│   │   └── docs.py              # arcgis://docs/rules & arcgis://docs/skills
│   └── prompts/                 # MCP Prompt templates
│       └── __init__.py          # register_all_prompts() + GIS specialist prompts
├── toolbox/
│   ├── AI_Live_Sync.pyt         # Primary live-sync toolbox (Run AI Live Task -> ai_live_action.py)
│   ├── README_AI_LIVE_SYNC.md   # Setup and usage guide for AI_Live_Sync.pyt
│   ├── MCP_Sync.pyt             # Companion/legacy basemap, CRS, and .lyrx sync toolbox
│   └── README_TOOLBOX.md        # Setup and usage guide for MCP_Sync.pyt
├── RULES.md                     # Canonical rules for all MCP clients & contributors
├── SKILLS.md                    # Multi-step GIS & Cartography operational playbooks
├── GEMINI.md                    # Antigravity project rules pointer
├── run_server.py                # Direct Python launcher
├── run_server.bat               # Windows batch launcher (Pro Python -> propy.bat -> PATH)
├── run_server.ps1               # PowerShell launcher (-Transport, -HostAddress, -Port)
├── claude_desktop_config.json   # Sample Claude Desktop configuration (replace local paths)
├── pyproject.toml               # Package metadata, dependencies, data-files, and arcgis-pro-mcp entry point
├── test_server.py               # End-to-end integration test suite (10 tests)
└── README.md                    # Documentation
```

---

## Quick Start

### 1. Requirements and Installation

- **ArcGIS Pro**: 3.0 or higher on Windows (tested on 3.7 / 3.8 with an Advanced / ArcInfo license).
- **Clone the repository**:

```powershell
git clone <REPO_URL>
cd ArcGIS_Pro_MCP
```

- **Python dependencies (`mcp>=2.0.0`, `pydantic>=2.0.0`)**:
  Esri recommends cloning the base `arcgispro-py3` Conda environment before installing third-party packages (note that cloning creates a multi-gigabyte copy of the Pro environment):

```powershell
& "C:\Program Files\ArcGIS\Pro\bin\Python\Scripts\conda.exe" create --clone arcgispro-py3 --name arcgispro-py3-mcp
& "$env:LOCALAPPDATA\ESRI\conda\envs\arcgispro-py3-mcp\python.exe" -m pip install -e .
```

  Alternatively, install dependencies directly into the active Pro user site:

```powershell
& "C:\Program Files\ArcGIS\Pro\bin\Python\envs\arcgispro-py3\python.exe" -m pip install --user mcp pydantic
```

> **Path Auto-Detection**: At runtime, `config.py` resolves ArcGIS Pro from `ARCGISPRO_HOME`, `C:\Program Files\ArcGIS\Pro`, or the Windows registry (`SOFTWARE\Esri\ArcGISPro`).

### 2. Verify Installation with the Test Suite

Run the 10-test integration suite (`test_01`–`test_10`) using the ArcGIS Pro Python interpreter:

```powershell
$env:PYTHONIOENCODING="utf-8"
& "C:\Program Files\ArcGIS\Pro\bin\Python\envs\arcgispro-py3\python.exe" test_server.py
```

The suite verifies server initialization (tools with `ToolAnnotations`, resources, prompts), system info, GDB/geoprocessing workflows, cartography renderers/labels/`.lyrx` round-trips, Pydantic schemas, path/exec guards, `.aprx` lock staging, `MCP_Sync.pyt`, `AI_Live_Sync.pyt`, and raster/extension scope handling, finishing with `Ran 10 tests ... OK`.

### 3. Launching the MCP Server

The server defaults to `stdio` transport (`--host 127.0.0.1 --port 8000` apply to HTTP transports).

#### Method A: Direct Python or Packaged Entry Point

```powershell
$env:PYTHONIOENCODING="utf-8"
& "C:\Program Files\ArcGIS\Pro\bin\Python\envs\arcgispro-py3\python.exe" run_server.py
```

If installed via `pip install -e .` into your cloned Pro environment, you can also run `arcgis-pro-mcp`.

#### Method B: Windows Batch or PowerShell Launcher

```cmd
run_server.bat
```

```powershell
.\run_server.ps1 -Transport stdio
```

#### Method C: SSE or Streamable HTTP Transport

```cmd
run_server.bat --transport sse --host 127.0.0.1 --port 8000
```

```powershell
.\run_server.ps1 -Transport streamable-http -HostAddress 127.0.0.1 -Port 8000
```

---

## Client Configuration

Replace `<PATH_TO_REPO>` with your local `ArcGIS_Pro_MCP` directory and adjust the Python executable path if using a cloned Conda environment.

### Claude Desktop

A sample configuration is included in `claude_desktop_config.json`. Add to `%APPDATA%\Claude\claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "arcgis-pro": {
      "command": "C:\\Program Files\\ArcGIS\\Pro\\bin\\Python\\envs\\arcgispro-py3\\python.exe",
      "args": [
        "C:\\path\\to\\ArcGIS_Pro_MCP\\run_server.py"
      ],
      "env": {
        "PYTHONIOENCODING": "utf-8"
      }
    }
  }
}
```

### Antigravity / Cursor / VS Code MCP

```json
{
  "mcpServers": {
    "arcgis-pro": {
      "command": "cmd.exe",
      "args": [
        "/c",
        "C:\\path\\to\\ArcGIS_Pro_MCP\\run_server.bat"
      ],
      "env": {
        "PYTHONIOENCODING": "utf-8"
      }
    }
  }
}
```

Optional security environment variables (`"ENABLE_ARCPY_EXEC": "false"`, `"ARCGIS_BASE_DIR": "C:\\path\\to\\gis-data"`) can be added under `"env"` in either configuration.

---

## Capabilities Summary

MCP clients discover exact tool signatures, `ToolAnnotations`, resource URIs, and prompt metadata via `tools/list`, `resources/list`, and `prompts/list`.

### Tool Categories (`arcgis_pro_mcp/tools/`)

| Category | Tools | Notes |
|---|---|---|
| **System & Environment** | `get_arcgis_system_info`, `set_arcgis_environment`, `manage_extension` | Reports Pro version/license (`Basic`/`Standard`/`Advanced`); mutates process-global `arcpy.env`; checks out/in extensions. |
| **Projects, Maps & Basemaps** | `inspect_project`, `list_map_layers`, `get_layer_properties`, `export_map`, `add_layer_to_map`, `set_basemap`, `set_map_spatial_reference` | `export_map` requires a Layout with a `MAPFRAME_ELEMENT` for the target map. Write tools stage `ai_live_action.py` if `.aprx` is locked. |
| **Cartography & Labeling** | `set_layer_symbology`, `set_layer_labels`, `apply_symbology_from_layer`, `create_layer_file` | Supports `SimpleRenderer`, `UniqueValueRenderer`, `GraduatedColorsRenderer`, Arcade labels, and `.lyrx` import/export. |
| **Geoprocessing** | `run_geoprocessing_tool`, `buffer_analysis`, `clip_analysis`, `intersect_analysis`, `spatial_join`, `dissolve_features` | `run_geoprocessing_tool` takes `ToolName_toolbox` (for example `Buffer_analysis`) and keyword arguments. |
| **Geodatabase & Data Management** | `create_file_gdb`, `create_feature_class`, `list_gdb_contents`, `describe_dataset`, `export_dataset`, `add_field`, `delete_dataset` | `export_dataset` converts between Feature Class, Shapefile, and GeoJSON (`.geojson`/`.json`). `delete_dataset` deletes datasets directly via `arcpy.management.Delete` after existence check. |
| **Queries & Statistics** | `query_features`, `calculate_field`, `select_features_by_attribute`, `select_features_by_location`, `get_summary_statistics` | `query_features` supports SQL `WHERE`, `limit` (`1`–`1000`), `offset`, and optional `SHAPE@WKT` geometry. |
| **Raster & Surface Analysis** | `describe_raster`, `create_hillshade`, `calculate_slope`, `calculate_aspect`, `create_contours`, `extract_raster_by_mask` | `describe_raster` returns band/pixel/extent metadata and summary statistics (`mean`, `standard_deviation`, `minimum`, `maximum`). Surface tools check out Spatial or 3D Analyst extensions. |
| **Custom Scripting** | `execute_arcpy_code` | Runs Python/ArcPy via `exec()` in the host process (toggleable with `ENABLE_ARCPY_EXEC`); returns `stdout`, `stderr`, ArcPy messages, and requested `return_variables`. |

### Resources and Prompts

- **Resources**:
  - `arcgis://system/info`: JSON with ArcGIS Pro version, build, license level, and system status.
  - `arcgis://system/toolboxes`: JSON catalog of available ArcPy geoprocessing toolboxes.
  - `arcgis://system/environments`: JSON snapshot of current `arcpy.env` settings.
  - `arcgis://docs/rules`: Canonical operational and security rules ([`RULES.md`](RULES.md)).
  - `arcgis://docs/skills`: Multi-step GIS and Cartography playbooks ([`SKILLS.md`](SKILLS.md)).
- **Prompts**:
  - `gis_spatial_analyst`: Guidance for spatial analysis and map automation workflows.
  - `geoprocessing_debugger`: Guidance for diagnosing and repairing ArcPy geoprocessing errors.
  - `cartography_specialist`: Guidance for layer symbology, color ramps, labeling, and layout export.

---

## Live Synchronization with Open ArcGIS Pro

When ArcGIS Pro has a project open, the `.aprx` file holds an exclusive OS file lock.

### Primary Workflow: `toolbox/AI_Live_Sync.pyt`

When direct `.aprx` saving fails with `OSError` during `add_layer_to_map`, `set_basemap`, `set_map_spatial_reference`, `set_layer_symbology`, or `set_layer_labels`, the server writes `ai_live_action.py` into the project's directory and returns a message instructing you to run **Run AI Live Task**:

1. In ArcGIS Pro **Catalog Pane** → right-click **Toolboxes** → **Add Toolbox** → select `toolbox/AI_Live_Sync.pyt`.
2. Run **Run AI Live Task** (optionally pin it to the **Quick Access Toolbar** for single-click execution).
3. The tool executes `ai_live_action.py` against `arcpy.mp.ArcGISProject("CURRENT")` and refreshes the active map view and Table of Contents.

See [`toolbox/README_AI_LIVE_SYNC.md`](toolbox/README_AI_LIVE_SYNC.md) for setup details.

### Companion / Legacy Toolbox: `toolbox/MCP_Sync.pyt`

`set_basemap` and `set_map_spatial_reference` also emit `active_basemap_state.json` (and `Active_Basemap.lyrx` when `export_lyrx=True`) in the project directory. `toolbox/MCP_Sync.pyt` provides `SyncBasemapAndCRS`, `ApplyLyrxToActiveMap`, and `SyncAllFromMCP` for workflows that consume those files directly. See [`toolbox/README_TOOLBOX.md`](toolbox/README_TOOLBOX.md) for parameters and scripted usage.
