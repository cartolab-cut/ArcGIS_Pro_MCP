# ArcGIS Pro Model Context Protocol (MCP) Server

[![MCP SDK](https://img.shields.io/badge/MCP%20SDK-2.0+-blue.svg)](https://modelcontextprotocol.io)
[![ArcGIS Pro](https://img.shields.io/badge/ArcGIS%20Pro-3.0+-green.svg)](https://www.esri.com/en-us/arcgis/products/arcgis-pro/overview)
[![Python](https://img.shields.io/badge/Python-3.9+-blue.svg)](https://www.python.org/)
[![Pydantic](https://img.shields.io/badge/Pydantic-v2.0+-e92063.svg)](https://docs.pydantic.dev/)

A **Model Context Protocol (MCP)** server that connects MCP clients (such as Claude Desktop, Antigravity, Cursor, and VS Code) to **ArcGIS Pro** and **ArcPy**.

It enables AI assistants to inspect `.aprx` projects, run geoprocessing tools, configure map symbology and labeling, manage file geodatabases, query features with SQL, process elevation rasters, and run multi-step ArcPy Python scripts.

---

## Key Features

- **Vertical-Slice MCP Architecture**: Organized around MCP primitives (`tools/<category>/`, `resources/`, `prompts/`), where each discipline slice co-locates its `@arcpy_safe` MCP adapters and `TOOL_SPECS` (`tools.py`), **Pydantic v2** request and discipline output schemas (`schemas.py`), ArcPy service (`service.py` plus focused `_*.py` submodules for `projects` and `cartography`), and `register_tool_specs(...)` registration (`__init__.py`) with explicit `ToolAnnotations` (including `openWorldHint`).
- **MCP Protocol Alignment & Context Engineering**: Normalizes tool failures into `CallToolResult(isError=True)` via `tools/_mcp_adapter.py` (stripping raw tracebacks from MCP responses while logging them server-side), binds Pydantic `request_model` descriptions/enums/bounds directly into MCP `inputSchema`, suppresses generic `outputSchema` bloat on untyped tools (`structured_output=False`), exposes closed `outputSchema` models for 7 high-chaining read/inspection tools (`inspect_project`, `list_map_layers`, `list_gdb_contents`, `describe_dataset`, `query_features`, `describe_raster`, `get_arcgis_system_info`), and surfaces cross-cutting operational rules via `MCPServer(instructions=...)`.
- **Cartography and Symbology (`arcpy.mp`)**: Configures `SimpleRenderer`, `UniqueValueRenderer`, and `GraduatedColorsRenderer` (Jenks Natural Breaks, Quantile, Equal Interval), Arcade dynamic labeling, and `.lyrx` export/import.
- **Live Bridge Add-in for Open ArcGIS Pro 3.8 Sessions (`addin/`)**: When an `.aprx` is open in ArcGIS Pro 3.8, the `.NET 10` Add-in (`ArcGISProMCP.esriAddinX`) exposes an authenticated localhost HTTP bridge (`127.0.0.1:0` + 256-bit bearer token discovered via `%LOCALAPPDATA%\ArcGISProMCP\bridge.json`) with a WPF Dockpane (`Connect`, `Pause`, `Cancel`, `execute_arcpy_code` opt-in, 500-entry live log) so project, cartography, and `CURRENT` scripting tools execute live inside Pro without file-lock conflicts.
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
    Services --> ArcPy["arcpy (Headless / Closed Pro)"]
    ArcPy --> Data[".aprx / .gdb / rasters"]
    Services -. "bridge.json active" .-> BridgeClient["bridge_client.py (stdlib http.client)"]
    BridgeClient --> AddIn["ArcGISProMCP.esriAddinX (127.0.0.1:0 + Bearer)"]
    AddIn --> ProSession["ArcGIS Pro 3.8 GUI (QueuedTask / Bundled .pyt)"]
```

Tools are organized into three execution tiers:

1. **Dedicated typed tools**: Schema-validated wrappers for common project, cartography, geoprocessing, data management, query, and raster workflows.
2. **Dynamic geoprocessing runner (`run_geoprocessing_tool`)**: Invokes ArcPy geoprocessing tools by name (for example `Buffer_analysis`, `Dissolve_management`, or any `arcpy` / `arcpy.gp` tool available under the active license and extensions).
3. **Custom Python runner (`execute_arcpy_code`)**: Executes arbitrary Python/ArcPy code blocks for multi-step workflows and returns captured output streams, messages, and requested `return_variables`.

### Scope and Constraints

- **Operating System and License**: Windows only; requires a local ArcGIS Pro desktop installation and valid Esri license. Surface raster tools (`create_hillshade`, `calculate_slope`, `calculate_aspect`, `create_contours`) require the **Spatial Analyst** or **3D Analyst** extension; `extract_raster_by_mask` uses Spatial Analyst `ExtractByMask` when available and falls back to `arcpy.management.Clip`.
- **Single-Process Synchronous Execution**: ArcPy calls run synchronously in one Python process with no background job queue. Settings changed via `set_arcgis_environment` mutate process-global `arcpy.env`.
- **`.aprx` State, Closed-Pro vs. Live-Bridge Routing**: Standalone data tools (`analysis`, `data_management`, `geoprocessing`, `raster`, `system`) always execute in headless `arcgispro-py3`. Project and cartography tools execute directly in headless `arcgispro-py3` when ArcGIS Pro is closed, and automatically route through `BridgeClient` when `%LOCALAPPDATA%\ArcGISProMCP\bridge.json` advertises a live ArcGIS Pro session. If a `.aprx` is locked by ArcGIS Pro without a connected bridge (or if paused, busy, mismatched, unauthorized, cancelled, or timed out), the server returns an explicit machine-readable error (`BRIDGE_NOT_RUNNING`, `BRIDGE_PAUSED`, `BRIDGE_BUSY`, `PROJECT_MISMATCH`, `UNAUTHORIZED`, `CANCELLED`, `TIMEOUT`, `EXECUTION_ERROR`) with no silent file-staging fallback.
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
│   ├── bridge_client.py         # Stdlib http.client bridge client & bridge.json discovery
│   ├── utils.py                 # Path sanitization, WCAG contrast, extension scope, ArcPy helpers
│   ├── models/                  # Shared Pydantic base models, output schemas & domain Enums
│   │   ├── __init__.py          # Exports BaseMCPModel and Enums
│   │   ├── base.py              # BaseMCPModel (inputs) & BaseMCPOutputModel (outputs)
│   │   ├── enums.py             # GeometryType, BasemapName, RendererType, etc.
│   │   └── outputs.py           # Backward-compatible re-export facade for 7 discipline outputSchema models
│   ├── tools/                   # Compact Discipline Vertical Slices (39 MCP tools across 8 categories)
│   │   ├── __init__.py          # Consolidated tool exports (__all__) & register_all_tools()
│   │   ├── _bridge_helpers.py   # Shared Live Bridge routing, lock error, and project dir helpers
│   │   ├── _mcp_adapter.py      # Shared MCP adapter (ToolSpec, request_model->inputSchema, isError, outputSchema)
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
├── addin/
│   ├── ArcGISProMCP.csproj      # .NET 10 ArcGIS Pro 3.8 Add-in project (.esriAddinX)
│   ├── Config.daml              # ArcGIS Pro 3.8 DAML manifest (Ribbon button + Dockpane)
│   ├── Module/                  # ArcGISProMCPModule lifecycle & project event hooks
│   ├── Bridge/                  # Loopback TcpListener, discovery, coordinator, Native & GP executors
│   ├── UI/                      # WPF LiveBridgeDockpane XAML & ViewModel
│   └── Install/Toolbox/         # Bundled ArcGISProMCPBridge.pyt script tool
├── docs/
│   └── designs/                 # Architecture & implementation design documents
├── tests/
│   ├── __init__.py              # Test package init for unittest discovery
│   ├── test_server.py           # End-to-end ArcPy & MCP protocol integration suite (10 tests)
│   ├── test_bridge_client.py    # Unit tests for BridgeClient, auth/Host checks, and routing (11 tests)
│   └── test_mcp_adapter.py      # Unit tests for MCP adapter, parity guards, bridge facades, and output models (7 tests)
├── RULES.md                     # Canonical rules for all MCP clients & contributors
├── SKILLS.md                    # Multi-step GIS & Cartography operational playbooks
├── run_server.py                # Direct Python launcher
├── run_server.bat               # Windows batch launcher (Pro Python -> propy.bat -> PATH)
├── run_server.ps1               # PowerShell launcher (-Transport, -HostAddress, -Port)
├── claude_desktop_config.json   # Sample Claude Desktop configuration (replace local paths)
├── pyproject.toml               # Package metadata, dependencies, data-files, and arcgis-pro-mcp entry point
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

Run the full test suite (28 tests across `tests/test_server.py`, `tests/test_bridge_client.py`, and `tests/test_mcp_adapter.py`) using the ArcGIS Pro Python interpreter:

```powershell
$env:PYTHONIOENCODING="utf-8"
& "C:\Program Files\ArcGIS\Pro\bin\Python\envs\arcgispro-py3\python.exe" -m unittest discover
```

The suite verifies server initialization (39 tools with `ToolAnnotations` / `openWorldHint`, `outputSchema` on 7 read tools, `isError` / traceback stripping, resources, prompts), system info, GDB/geoprocessing workflows, cartography renderers/labels/`.lyrx` round-trips, Pydantic schemas, path/exec guards, explicit `BRIDGE_NOT_RUNNING` handling on locked `.aprx` files, all `BridgeClient` error/auth/routing states, and raster/extension scope handling.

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
| **Projects, Maps & Basemaps** | `inspect_project`, `list_map_layers`, `get_layer_properties`, `export_map`, `add_layer_to_map`, `set_basemap`, `set_map_spatial_reference` | `export_map` requires a Layout with a `MAPFRAME_ELEMENT` for the target map. Routes through the Live Bridge Add-in when connected, or runs headless when Pro is closed. |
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

## Live Bridge Add-in for Open ArcGIS Pro 3.8

When ArcGIS Pro has a project open, the `.aprx` file holds an exclusive OS file lock. The **ArcGIS Pro MCP Live Bridge Add-in** (`addin/ArcGISProMCP.csproj`) executes project, cartography, and `CURRENT` scripting commands directly inside the running ArcGIS Pro 3.8 GUI and returns structured JSON results (`undoable: false`).

### Build & Deploy Prerequisite

- **`.NET 10.0 SDK (x64)`** (`addin/ArcGISProMCP.csproj` targets `net10.0-windows`): verify with `dotnet --list-sdks` that a `10.0.x` SDK is installed under `C:\Program Files\dotnet\sdk`.
- **Build and deploy `.esriAddinX`**:

```powershell
dotnet build addin/ArcGISProMCP.csproj -c Release
```

The build packages `ArcGISProMCP.esriAddinX` (including the bundled `Install/Toolbox/ArcGISProMCPBridge.pyt`), registers it via `RegisterAddIn.exe`, and deploys it to `%USERPROFILE%\Documents\ArcGIS\AddIns\ArcGISPro`. You can override the Pro install path with `-p:ArcGISProPath="D:\ArcGIS\Pro\bin\"`.

### Using the Live Bridge Dockpane

1. Open ArcGIS Pro 3.8 and open your `.aprx` project.
2. On the **Add-In** ribbon tab, click **MCP Live Bridge** to open the Dockpane.
3. Click **Connect**: the Add-in binds `127.0.0.1:0` (OS-assigned free port), generates a 256-bit bearer token, and atomically writes `%LOCALAPPDATA%\ArcGISProMCP\bridge.json` with user-only ACLs.
4. **Controls**:
   - **Connect / Disconnect**: Starts or stops the local listener and cleans up `bridge.json` when owned by the current PID.
   - **Pause / Resume**: Sets `"state": "paused"` so incoming `/execute` calls fail fast with HTTP `423` (`BRIDGE_PAUSED`).
   - **Cancel**: Cancels an in-flight command (`499 CANCELLED`) via linked `CancellationTokenSource` + `CancelableProgressorSource`.
   - **Allow in-process `execute_arcpy_code` (`CURRENT`)**: Explicit opt-in toggle required alongside `ENABLE_ARCPY_EXEC=true` to run scripts targeting `ArcGISProject("CURRENT")` inside the Pro GUI process.
   - **Live Command Log**: Bounded to 500 entries showing timestamp, tool name, status, duration (`ms`), and `undoable` flag.

### Closed-Pro vs. Live-Bridge Error Semantics

- **Closed Pro**: Standalone tools (`analysis`, `data_management`, `geoprocessing`, `raster`, `system`) and unlocked `.aprx` calls execute directly in headless `arcgispro-py3`.
- **Explicit Bridge Errors**:
  - `BRIDGE_NOT_RUNNING`: No live `bridge.json`, dead PID, or `.aprx` locked by Pro without a connected bridge.
  - `BRIDGE_PAUSED` (HTTP `423`): User paused the bridge in the Dockpane.
  - `BRIDGE_BUSY` (HTTP `429`): Another command is currently running or draining.
  - `PROJECT_MISMATCH` (HTTP `409`): Requested `project_path` differs from the active `.aprx` open in ArcGIS Pro.
  - `UNAUTHORIZED` (HTTP `401`): Missing or invalid bearer token or `Host` header.
  - `CANCELLED` (HTTP `499`): User cancelled the command in the Dockpane.
  - `TIMEOUT` (HTTP `504`): Command exceeded `timeout_sec`.
  - `EXECUTION_ERROR` (HTTP `500` / `403`): Tool/script failure or in-process `execute_arcpy_code` disabled in the Dockpane.



