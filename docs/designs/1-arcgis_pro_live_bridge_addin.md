# ArcGIS Pro Live Bridge Add-in

*   **Author:** Pavlos Demetriades
*   **Status:** Implemented
*   **Date:** 2026-11-29

--------------------------------------------------------------------------------

## Overview

`ArcGIS_Pro_MCP` currently runs as a Python MCP server (`arcgis_pro_mcp/server.py`) over `stdio`, `sse`, or `streamable-http`, exposing 39 ArcPy tools across eight tool modules (`analysis`, `cartography`, `data_management`, `geoprocessing`, `projects`, `raster`, `scripting`, and `system`). When a user has an `.aprx` project open in ArcGIS Pro, ArcGIS Pro holds a file lock on the project, so headless `arcpy.mp.ArcGISProject(project_path)` calls from the external Python process hit `OSError`. Today, `arcgis_pro_mcp/tools/projects/service.py` and `arcgis_pro_mcp/tools/cartography/service.py` work around that lock by calling `stage_ai_live_action()` (`arcgis_pro_mcp/utils.py`), which writes Python snippets to `ai_live_action.py` and requires the user to manually run `AI_Live_Sync.pyt` (`RunAILiveTask`) inside ArcGIS Pro.

This design replaces that manual staging workaround with a live local bridge: an ArcGIS Pro 3.8 .NET 10 Add-in (`addin/`, packaged as `.esriAddinX` and deployed to `%USERPROFILE%\Documents\ArcGIS\AddIns\ArcGISPro`) paired with a standard-library Python HTTP client inside `arcgis_pro_mcp`. Commands targeting the active ArcGIS Pro session execute inside Pro and return structured results or explicit errors to the MCP host without silent fallbacks.

## The Problem

1.  **Broken Feedback Loop:** `stage_ai_live_action()` writes `ai_live_action.py` to disk and returns a text instruction telling the user to run `AI_Live_Sync.pyt`. The MCP host receives no execution status, no ArcPy messages, and no active map/layer state from the GUI session.
2.  **No Live Control or Visibility:** The user in ArcGIS Pro has no UI to see what commands an AI host is running, no way to pause or cancel a long-running operation, and no integration with ArcGIS Pro's native Undo/Redo stack.
3.  **Environment Constraints:** `pyproject.toml` only depends on `mcp>=2.0.0` and `pydantic>=2.0.0` running under ArcGIS Pro's `arcgispro-py3` environment (`arcgis_pro_mcp/config.py`). Adding external Python HTTP libraries would require modifying the managed Pro Python environment.

## Goals

*   **Live Execution in Active Pro:** Execute active-session, map, `.aprx`, symbology, labeling, and `execute_arcpy_code` (`CURRENT`) operations inside the running ArcGIS Pro 3.8 GUI and return synchronous structured results or errors to the MCP host.
*   **Zero New Python Dependencies:** Communicate from `arcgis_pro_mcp` to the Add-in using only Python's standard library (`http.client`) over `127.0.0.1`.
*   **Reuse Existing Python Tool Logic:** Avoid rewriting all 39 MCP tools and Pydantic schemas in C# by pairing a thin C# Pro SDK bridge with a bundled Geoprocessing (GP) Python Script Tool inside `.esriAddinX`.
*   **Operator Control & Auditability:** Provide a Dockpane and Ribbon button with `Connect`/`Disconnect`, `Pause`/`Resume`, `Cancel`, an opt-in toggle for in-process `execute_arcpy_code` (aligned with `ENABLE_ARCPY_EXEC` in `config.py`), and a bounded live command log (500 entries).
*   **Explicit Failure Policy:** Remove `stage_ai_live_action()` fallbacks in `projects/service.py` and `cartography/service.py` and return explicit machine-readable errors:
    *   `BRIDGE_NOT_RUNNING` (no active `bridge.json` / dead PID / `.aprx` locked by Pro without bridge)
    *   `BRIDGE_PAUSED` (HTTP `423`)
    *   `BRIDGE_BUSY` (HTTP `429`)
    *   `PROJECT_MISMATCH` (HTTP `409`)
    *   `CANCELLED` (HTTP `499`)
    *   `TIMEOUT` (HTTP `504`)
    *   `EXECUTION_ERROR` (HTTP `500`)
*   **Explicit Undo/Redo Reporting:** Report `undoable: false` for GP Python Script Tool and cartography/project operations in Phase 1, while reserving native `EditOperation` (`undoable: true`) for a Phase 2 feature-editing tool.

## Non-Goals

*   Rewriting all 39 existing Python ArcPy tools (`SimpleRenderer`, `UniqueValueRenderer`, `GraduatedColorsRenderer`, Arcade labels, `SearchCursor` pagination, `ExtractByMask`, etc.) from scratch in C#.
*   Implementing new MCP feature/row-editing tools (`EditOperation`, `undoable: true`) in Phase 1 (deferred to Phase 2).
*   Remote or multi-user access across machines (strictly `127.0.0.1` single-user localhost).
*   Custom multi-step rollback outside ArcGIS Pro's native Undo/Redo stack.
*   Parallel routing across multiple simultaneous ArcGIS Pro instances (single active `bridge.json` discovery target).
*   Blocking standalone headless tools when ArcGIS Pro is closed: `.gdb` inspection, `describe_dataset`, `query_features`, raster, standalone geoprocessing, and headless `projects`/`cartography` calls on unlocked `.aprx` files continue running in `arcgispro-py3`.

## Critical User Journeys (CUJs)

### CUJ 1: Live Cartography & Project Update While Pro Is Open

*   **Given:** ArcGIS Pro 3.8 is open with `ProjectA.aprx` loaded, the Live Bridge Add-in is installed, and the user clicks **Connect** on the Dockpane. `%LOCALAPPDATA%\ArcGISProMCP\bridge.json` exists with `"state": "connected"` and `"project_path"` matching `ProjectA.aprx`.
*   **When:** The MCP host calls `set_layer_symbology` or `add_layer_to_map` targeting `ProjectA.aprx` via `arcgis_pro_mcp`.
*   **Then:** `arcgis_pro_mcp` reads `bridge.json`, verifies `project_path` matches, sends an authenticated HTTP `POST` to `127.0.0.1:<port>`, the Add-in serializes the command, invokes the bundled GP Python Script Tool against `ArcGISProject("CURRENT")`, refreshes the map/Table of Contents (TOC) on `QueuedTask.Run`, logs the entry in the Dockpane (`undoable: false`), and returns the JSON result to the MCP host.

### CUJ 2: Headless Execution When Pro Is Closed

*   **Given:** ArcGIS Pro is closed (no `bridge.json` exists) and `ProjectA.aprx` is unlocked on disk.
*   **When:** The MCP host calls `inspect_project`, `list_map_layers`, or `set_basemap` targeting `ProjectA.aprx`.
*   **Then:** `arcgis_pro_mcp` executes the operation directly in headless `arcgispro-py3` without requiring the Add-in. If `ArcGISProject(project_path)` fails with `OSError` because Pro is open without a connected bridge, `arcgis_pro_mcp` returns `BRIDGE_NOT_RUNNING` without writing `ai_live_action.py`.

### CUJ 3: Pause, Cancel, Mismatch, or Busy Explicit Failure

*   **Given:** The bridge is connected, and either the user clicked **Pause**, clicked **Cancel** during execution, another command is still draining (`BRIDGE_BUSY`), or the call targets a different `.aprx` (`PROJECT_MISMATCH`).
*   **When:** The MCP host calls a session/map/`.aprx` tool (e.g., `set_basemap` or `execute_arcpy_code` targeting `CURRENT`).
*   **Then:** `arcgis_pro_mcp` does **not** write `ai_live_action.py`. It returns the corresponding explicit error (`BRIDGE_PAUSED`, `CANCELLED`, `BRIDGE_BUSY`, or `PROJECT_MISMATCH`). Meanwhile, standalone data tools (e.g., `query_features`, `buffer_analysis` on a `.gdb` path) continue executing in headless Python.

--------------------------------------------------------------------------------

## Technical Plan (Architecture)

### 1. System & Discovery Architecture

The design splits responsibilities between **ArcGIS Pro UI/SDK state** (C#) and **ArcPy geoprocessing/cartography logic** (Python):

```text
+-----------------------+       MCP (stdio/http)       +----------------------------------+
|   MCP Host            | <--------------------------> |  arcgis_pro_mcp (Python Server)  |
|   (Antigravity, etc.) |                              |  - Tool routing & Pydantic       |
+-----------------------+                              |  - Closed-Pro: headless tools    |
                                                       |  - Open-Pro: BridgeClient (stdlib|
                                                       |    http.client, asyncio.to_thread|
                                                       |    for sse/streamable-http)      |
                                                       +----------------+-----------------+
                                                                        |
                                           HTTP POST 127.0.0.1:<port>   |  Reads %LOCALAPPDATA%\
                                           Authorization: Bearer <tok>  |  ArcGISProMCP\bridge.json
                                                                        v
+-----------------------------------------------------------------------------------------+
|  ArcGIS Pro 3.8 Process (.NET 10 Add-in: ArcGISProMCP.esriAddinX)                        |
|                                                                                         |
|  +---------------------------+     +-------------------------------------------------+  |
|  | Loopback TcpListener      | --> | Command Coordinator                             |  |
|  | - Binds 127.0.0.1:0       |     | - Validates Host, Bearer token (fixed-time)     |  |
|  | - Minimal HTTP/1.1 parser |     | - Checks Paused / ProjectMatch / Busy gate      |  |
|  | - Max body size limit     |     | - Linked CTS (timeout + user Cancel)            |  |
|  +---------------------------+     +--------+-------------------------------+--------+  |
|                                             |                               |           |
|           UI Updates (Marshal)              | QueuedTask.Run(...)           | Async GP  |
|           FrameworkApplication.             v                               v           |
|           Current.Dispatcher       +------------------+          +-------------------+  |
|                    |               | Native C# SDK    |          | Bundled GP Python |  |
|                    v               | - MapView.Active |          | Script Tool       |  |
|  +---------------------------+     | - TOC/View       |          | (Install/Toolbox) |  |
|  | WPF Dockpane & Ribbon     |     |   Refresh        |          | - ArcGISProject   |  |
|  | - Connect / Pause / Cancel|     |   (undoable:     |          |   ("CURRENT")     |  |
|  | - execute_arcpy_code opt  |     |    false)        |          | - Temp JSON I/O   |  |
|  | - Bounded Log (500)       |     +------------------+          +-------------------+  |
|  +---------------------------+                                                          |
+-----------------------------------------------------------------------------------------+
```

#### Ephemeral Discovery (`%LOCALAPPDATA%\ArcGISProMCP\bridge.json`)
*   **Why:** A fixed port risks collisions with other local services and makes the listening port predictable; pairing `127.0.0.1:0` with a 256-bit bearer token and `Host` header validation (`127.0.0.1:<port>`) prevents unauthorized local access and DNS rebinding.
*   **Mechanism:** On **Connect**, the Add-in binds `TcpListener(IPAddress.Loopback, 0)` (OS-assigned free port, avoiding Windows `HttpListener` `:0` restrictions and Kestrel assembly conflicts), generates a 256-bit random bearer token, and atomically writes `bridge.json` (`bridge.json.tmp` -> `File.Move(..., overwrite: true)`) with user-only Access Control Lists (ACLs):
    *   Fields: `port`, `pid`, `token`, `state` (`"connected"` | `"paused"`), `project_path`, `updated_at`.
*   **Lifecycle:** On **Pause**, the Add-in updates `"state": "paused"` and rejects incoming `/execute` commands with HTTP `423` (`BRIDGE_PAUSED`). On `ProjectOpened` / `ProjectClosed`, it updates `project_path`. On **Disconnect** or `ApplicationClosing`, it stops the listener and deletes `bridge.json` **only if** the recorded `pid` matches `Environment.ProcessId`. On every bridged call, `arcgis_pro_mcp` reads `bridge.json`, checks `pid` (treating `ERROR_ACCESS_DENIED` on elevated Pro processes as alive), verifies via `GET /health` if needed to guard against Windows PID reuse, and sends `Authorization: Bearer <token>`.

### 2. Command Execution, Threading & Cancellation Flow

```mermaid
sequenceDiagram
    participant Host as MCP Host
    participant Py as arcgis_pro_mcp (BridgeClient)
    participant Http as Add-in TcpListener
    participant Coord as Gate + Linked CTS
    participant Pro as QueuedTask / GP Tool
    participant UI as WPF Dockpane (Dispatcher)

    Host->>Py: Tool Call (e.g. set_layer_symbology)
    Py->>Py: Read bridge.json, check PID & project_path
    alt bridge.json missing or PID dead
        Py-->>Host: Error: BRIDGE_NOT_RUNNING
    else project_path != bridge.project_path
        Py-->>Host: Error: PROJECT_MISMATCH
    else state == "paused"
        Py-->>Host: Error: BRIDGE_PAUSED
    else state == "connected"
        Py->>Http: POST /execute (Bearer token, JSON payload)
        Http->>Coord: Validate Host/Token, try acquire gate (5s)
        alt Gate busy
            Coord-->>Http: HTTP 429 (BRIDGE_BUSY)
        else Gate acquired
            Coord->>UI: Dispatcher.BeginInvoke(log "Running...")
            alt Native C# SDK (MapView.Active / TOC Refresh)
                Coord->>Pro: QueuedTask.Run(action, linkedCts.Token)
            else Python Service / execute_arcpy_code
                Coord->>Pro: Geoprocessing.ExecuteToolAsync(BundledPyTool, CancelableProgressor, Flags.None)
                Note over Pro: Refreshes MapView/TOC via QueuedTask.Run
            end
            alt Success
                Pro-->>Coord: Result (undoable: false)
            else Tool/Script Failure
                Pro-->>Coord: HTTP 500 (EXECUTION_ERROR)
            else User Cancel or Timeout
                Coord-->>Http: HTTP 499 (CANCELLED) or 504 (TIMEOUT)
                Note over Coord: Gate releases only when background task finishes
            end
            Coord->>UI: Dispatcher.BeginInvoke(log status)
        end
        Http-->>Py: JSON Response
        Py-->>Host: Structured MCP Tool Result
    end
```

#### Key Threading & Safety Invariants
1.  **Never block the UI or MCT thread:** The HTTP listener runs on a background thread pool. Native SDK calls use `QueuedTask.Run(...)`; GP Python tool calls use `await Geoprocessing.ExecuteToolAsync(...)` directly outside `QueuedTask.Run` with `GPExecuteToolFlags.None` (avoiding GP History pollution).
2.  **Serialized Execution without False Release:** Only one command runs at a time against `MapView.Active` and `arcpy.env`. If a request arrives while another is running (or draining after timeout/cancel), the coordinator waits briefly (5s) and then fails fast with `429 BRIDGE_BUSY`. The execution gate is released only when the underlying Pro/GP task actually completes, preventing concurrent `arcpy.env` corruption.
3.  **Linked Cancellation & Timeout Margin:** Each command creates two separate `CancellationTokenSource`s (`timeoutCts` and `userCancelCts`, combined via `CreateLinkedTokenSource`) so `TIMEOUT` (`504`) and `CANCELLED` (`499`) are unambiguously distinguished. Python's `http.client` socket timeout is set to `timeout_sec + 5s` so the Add-in's structured `TIMEOUT` response arrives before the socket times out.
4.  **In-Process `execute_arcpy_code` Guard:** Because `exec()` runs inside the ArcGIS Pro GUI process, the Dockpane exposes an explicit opt-in toggle (aligned with `ENABLE_ARCPY_EXEC`), and Python stdout/stderr capture uses per-execution `StringIO` redirection under the serialized gate rather than unsynchronized global state.

### 3. Routing Policy

Tool services in `arcgis_pro_mcp` follow a unified **Active-Bridge vs. Headless Routing Policy**:

1.  **Standalone Data Tools** (`analysis`, `data_management`, `geoprocessing`, `raster`, `system`): Always execute in headless `arcgispro-py3` (no bridge dependency).
2.  **Project & Cartography Tools** (`projects/service.py`, `cartography/service.py`):
    *   If `bridge.json` exists with a live PID: verify `project_path` matches `bridge.project_path` (returning `PROJECT_MISMATCH` if different, `BRIDGE_PAUSED` if paused), then execute via `BridgeClient` (wrapped in `asyncio.to_thread` for `sse`/`streamable-http`).
    *   If no live bridge exists: execute headless `arcpy.mp.ArcGISProject(project_path)`; if opening/saving raises `OSError` because Pro holds a file lock without a connected bridge, return `BRIDGE_NOT_RUNNING` (never write `ai_live_action.py`).
3.  **Scripting (`execute_arcpy_code`):** Route through `BridgeClient` **only** when `target_active_pro=True` (explicit parameter) or when the script targets `ArcGISProject("CURRENT")` (and require both `config.ENABLE_ARCPY_EXEC` and the Add-in's `execute_arcpy_code` toggle to be enabled); otherwise execute in headless `arcgispro-py3`.

### 4. Design Constraints & Mitigations

*   **`.NET 10.0 SDK (x64)` Prerequisite:** `addin/ArcGISProMCP.csproj` targets `net10.0-windows`; installing `.NET 10.0 SDK (x64)` is a pre-build prerequisite before `addin/` can compile.
*   **Native C# Fast Path vs. GP Python Path:** Active-state metadata reads (`MapView.Active`, layer list) and view/TOC refreshes execute in native C# Pro SDK (`QueuedTask.Run`). `execute_arcpy_code` (`CURRENT`) and ArcPy/Cartographic Information Model (CIM) operations (`projects`, `cartography`) execute via the bundled GP Python Script Tool (`Geoprocessing.ExecuteToolAsync`).
*   **Per-Request Temp Directory Cleanup:** JSON request/response exchange (`request.json` / `response.json`) between C# and the bundled GP Python Script Tool uses `%TEMP%\ArcGISProMCP\<request_id>\`, deleted with best-effort `try/catch` in a `finally` block (so lingering `.lock` handles do not mask the tool result).

--------------------------------------------------------------------------------

## Alternatives Considered

### Alternative A: Pure C# Rewrite of All 39 MCP Tools

*   **Pros:** Zero Python-GP invocation overhead; single runtime inside ArcGIS Pro for all tools.
*   **Cons:** Duplicates 39 existing ArcPy tool implementations (`SimpleRenderer`, `UniqueValueRenderer`, `GraduatedColorsRenderer`, Arcade labeling, `SearchCursor` pagination, `ExtractByMask`, etc.) and Pydantic schemas across Python and C#, creating ongoing maintenance drift.
*   **Reason for Rejection:** Rejected due to high duplication and maintenance drift compared to the hybrid C# + bundled GP Python runner.

### Alternative B: Windows Named Pipes Instead of Localhost HTTP

*   **Pros:** Kernel-level ACLs on the pipe without opening a local TCP socket.
*   **Cons:** Python's standard library has no built-in overlapped Named Pipe client, requiring `pywin32` or `ctypes` wrappers and complicating `arcgispro-py3` usage.
*   **Reason for Rejection:** Rejected for the initial implementation because `http.client` + 256-bit bearer token over `127.0.0.1:0` uses zero external Python dependencies and can be tested with standard HTTP mocks.

### Alternative C: File-Watcher Polling on `ai_live_action.py`

*   **Pros:** Reuses the existing `stage_ai_live_action()` helper with minimal code changes.
*   **Cons:** No structured request/response channel back to the MCP host, fragile file-locking/race behavior, no per-command cancellation, and no native Undo/Redo path.
*   **Reason for Rejection:** Rejected in favor of a structured local API with live response and error return to the MCP host.

### Alternative D: Silent Fallback to `ai_live_action.py` or Direct `.aprx` Write on Pause/Disconnect

*   **Pros:** Avoids returning errors when the user pauses or disconnects the bridge.
*   **Cons:** Masks state from the MCP host and risks silent `.aprx` lock conflicts or stale edits that the user did not authorize while paused.
*   **Reason for Rejection:** Rejected; explicit errors (`BRIDGE_NOT_RUNNING`, `BRIDGE_PAUSED`, `PROJECT_MISMATCH`) must be surfaced to the MCP host.

--------------------------------------------------------------------------------

## Non-Functional Requirements

*   **Security & Privacy:** Strictly bound to `127.0.0.1:0` (loopback only). Every request validates the `Host` header (`127.0.0.1:<port>`), enforces a max body size limit, and checks `Authorization: Bearer <token>` in constant time against the 256-bit random token in `%LOCALAPPDATA%\ArcGISProMCP\bridge.json` (protected by user-only ACLs).
*   **Concurrency & Responsiveness:** Commands are serialized (fail-fast `429 BRIDGE_BUSY` after 5s) with linked `CancellationTokenSource`s (`timeoutCts` + `userCancelCts`) and `CancelableProgressorSource` so modal dialogs or long GP runs cannot hang the Add-in or UI thread.
*   **Bounded UI Memory:** The Dockpane live command log is capped at 500 entries to prevent unbounded memory growth during long sessions.

--------------------------------------------------------------------------------

## Detailed Implementation Plan

### Wire Contracts & JSON Schemas

*   **`bridge.json`** (`%LOCALAPPDATA%\ArcGISProMCP\bridge.json`):
    ```json
    { "port": 51234, "pid": 12345, "token": "<64-hex>", "state": "connected|paused", "project_path": "C:\\path\\to\\proj.aprx|null", "updated_at": "<ISO-8601>" }
    ```
*   **`GET /health`** (HTTP `200`, authenticated with `Host` + `Bearer <token>`):
    ```json
    { "status": "ok", "pid": 12345, "state": "connected|paused", "project_path": "C:\\path\\to\\proj.aprx|null", "execute_arcpy_enabled": false }
    ```
*   **`POST /execute` & `request.json`**:
    ```json
    { "request_id": "<uuid>", "command_type": "native|gp_python", "tool_name": "set_layer_symbology", "module": "cartography", "args": {}, "project_path": "C:\\path\\to\\proj.aprx|null", "timeout_sec": 60, "repo_root": "C:\\path\\to\\ArcGIS_Pro_MCP" }
    ```
*   **`response.json` & HTTP `/execute` Response**:
    ```json
    { "success": true, "result": {}, "error_code": null, "message": null, "undoable": false, "duration_ms": 142, "stdout": "", "stderr": "", "geoprocessing_messages": [], "variables": null, "execution_error": null }
    ```
    *Note:* On `execute_arcpy_code` failure, `execution_error` carries `{"error": str, "type": str, "traceback": str}`, matching `ScriptingService.execute_arcpy_code`.

### Target Files to Create/Modify

#### 1. `addin/ArcGISProMCP.csproj` (Create)

*   **Type / Scope:** .NET 10 ArcGIS Pro Add-in Project Configuration
*   **Proposed Changes:** Define `net10.0-windows` target framework (`UseWPF=true`), parameterize `$(ArcGISProPath)` (default `C:\Program Files\ArcGIS\Pro\bin\`) to reference ArcGIS Pro 3.8.0 SDK assemblies, import `Esri.ProApp.SDK.Desktop.targets` / `PackageAction` for `.esriAddinX` generation, configure `Config.daml` and `Install/Toolbox/` content copying, and deploy to `%USERPROFILE%\Documents\ArcGIS\AddIns\ArcGISPro`.

#### 2. `addin/Config.daml` (Create)

*   **Type / Scope:** ArcGIS Pro Add-in Manifest (DAML)
*   **Proposed Changes:** Set `desktopVersion="3.8"`, register `insertModule` (`ArcGISProMCP_Module`, `className="ArcGISProMCPModule"`), `insertButton` on the Add-in Ribbon tab to toggle the Dockpane, and `dockPane` (`ArcGISProMCP_LiveBridgeDockpane`, `className="LiveBridgeDockpaneViewModel"`).

#### 3. `addin/Module/ArcGISProMCPModule.cs` (Create)

*   **Type / Scope:** C# Pro SDK Module Entry Point
*   **Proposed Changes:** Manage Add-in lifecycle (`Initialize`, `Uninitialize`), subscribe to `ProjectOpened` and `ProjectClosed` to update `project_path` in `bridge.json`, subscribe to `FrameworkApplication.ApplicationClosing` to delete `bridge.json` only when `pid == Environment.ProcessId`, and coordinate `BridgeHttpServer` and `BridgeCommandCoordinator`.

#### 4. `addin/Bridge/BridgeDiscovery.cs` & `addin/Bridge/BridgeHttpServer.cs` (Create)

*   **Type / Scope:** C# Localhost HTTP Server & Ephemeral Discovery
*   **Proposed Changes:** Bind `TcpListener(IPAddress.Loopback, 0)` with a minimal HTTP/1.1 parser (`Content-Length` + `Connection: close`), generate a 256-bit cryptographic bearer token, atomically write `%LOCALAPPDATA%\ArcGISProMCP\bridge.json` (`bridge.json.tmp` -> `File.Move(..., overwrite: true)`) with user-only `FileSecurity` ACLs, validate `Host` header (`127.0.0.1:<port>`), enforce max body size limit, compare `Authorization: Bearer <token>` using `CryptographicOperations.FixedTimeEquals`, and expose `POST /execute` and `GET /health`.

#### 5. `addin/Bridge/BridgeCommandCoordinator.cs` (Create)

*   **Type / Scope:** C# Command Serialization, Threading & Cancellation
*   **Proposed Changes:** Enforce `Paused` state (`423 BRIDGE_PAUSED`) and `project_path` match (`409 PROJECT_MISMATCH`), serialize via `SemaphoreSlim(1, 1)` with a 5s wait timeout (`429 BRIDGE_BUSY`) releasing the gate only when the background task finishes, create linked `timeoutCts` + `userCancelCts` (`CreateLinkedTokenSource`) to distinguish `504 TIMEOUT` from `499 CANCELLED`, dispatch native SDK calls via `QueuedTask.Run(...)` and GP Python calls directly via `await Geoprocessing.ExecuteToolAsync(..., GPExecuteToolFlags.None)` outside `QueuedTask.Run`, and marshal log updates to `FrameworkApplication.Current.Dispatcher`.

#### 6. `addin/Bridge/NativeProExecutor.cs` & `addin/Bridge/GpPythonExecutor.cs` (Create)

*   **Type / Scope:** C# Hybrid Execution Handlers
*   **Proposed Changes:**
    *   `NativeProExecutor`: Handle active-map metadata reads (`MapView.Active`, layer list) and view/TOC refreshes on `QueuedTask.Run` (returning `undoable: false`). (`EditOperation`, `selection OIDs`, and `camera/extent` are deferred to Phase 2.)
    *   `GpPythonExecutor`: Create `%TEMP%\ArcGISProMCP\<request_id>\`, write `request.json` (including `repo_root`), invoke the bundled GP Python Script Tool via `Geoprocessing.ExecuteToolAsync` with `CancelableProgressorSource` and `GPExecuteToolFlags.None`, read `response.json` (returning `undoable: false`), and delete the per-request temp directory with best-effort `try/catch` in a `finally` block.

#### 7. `addin/UI/LiveBridgeDockpaneViewModel.cs` & `addin/UI/LiveBridgeDockpane.xaml` (Create)

*   **Type / Scope:** WPF Dockpane UI & ViewModel
*   **Proposed Changes:** Provide **Connect/Disconnect**, **Pause/Resume**, and **Cancel** commands, an opt-in checkbox/toggle for in-process `execute_arcpy_code`, connection status indicator (port, active `.aprx` path), and a bounded `ObservableCollection` command log (capped at 500 entries) displaying timestamp, tool name, status, duration, and `undoable` flag.

#### 8. `addin/Install/Toolbox/ArcGISProMCPBridge.pyt` (Create)

*   **Type / Scope:** Bundled GP Python Script Tool (inside `.esriAddinX`)
*   **Proposed Changes:** Implement `getParameterInfo` and `execute` accepting `request_json_path` and `response_json_path`, prepend `request["repo_root"]` to `sys.path` if missing, resolve `arcpy.mp.ArcGISProject("CURRENT")`, dispatch `execute_arcpy_code` (with per-execution `io.StringIO` stdout/stderr redirection, `return_variables` extraction into `variables`, and structured `execution_error`) or `ProjectService`/`CartographyService` operations passing the `CURRENT` `aprx` handle (`use_bridge=False`), capture GP messages, and write structured JSON to `response.json`.

#### 9. `arcgis_pro_mcp/bridge_client.py` (Create)

*   **Type / Scope:** Python Standard-Library Bridge Client
*   **Proposed Changes:** Read `%LOCALAPPDATA%\ArcGISProMCP\bridge.json` per call, verify the recorded `pid` is alive via Windows `kernel32` (`OpenProcess`, treating `ERROR_ACCESS_DENIED` as alive) + `GET /health` verification against PID reuse, normalize/compare `project_path` (`os.path.normcase(os.path.abspath(...))`), send authenticated `http.client.HTTPConnection("127.0.0.1", port, timeout=timeout_sec + 5)` `POST /execute` requests (wrapped in `asyncio.to_thread(...)` for `sse`/`streamable-http` handlers), and return explicit typed error dictionaries (`BRIDGE_NOT_RUNNING`, `BRIDGE_PAUSED`, `BRIDGE_BUSY`, `PROJECT_MISMATCH`, `CANCELLED`, `TIMEOUT`, `EXECUTION_ERROR`).

#### 10. `arcgis_pro_mcp/utils.py` (Modify)

*   **Type / Scope:** Python Utilities
*   **Proposed Changes:** Remove `stage_ai_live_action()` and the `ai_live_action.py` file-staging generator.

#### 11. `arcgis_pro_mcp/tools/projects/service.py`, `arcgis_pro_mcp/tools/cartography/service.py`, `arcgis_pro_mcp/tools/scripting/service.py` (Modify)

*   **Type / Scope:** Python MCP Tool Services
*   **Proposed Changes:**
    *   `projects/service.py` & `cartography/service.py`: Remove all `stage_ai_live_action()` fallback branches on `OSError`. Add optional `aprx=None` / `use_bridge: bool = True` parameters across `ProjectService` and `CartographyService` methods (including `inspect_project`, `list_map_layers`, `get_layer_properties`, `export_map`, and `create_layer_file`) so in-process `.pyt` calls operate on `ArcGISProject("CURRENT")` without `aprx.save()` or re-entrant bridge calls. Preserve `active_basemap_state.json` updates in `set_basemap` / `set_map_spatial_reference` (using the `CURRENT` `.aprx` directory when bridged), keep `apply_symbology_from_layer` as a standalone GP call unless targeting an active map layer, and return `BRIDGE_NOT_RUNNING` when `ArcGISProject(project_path)` hits `OSError` without a connected bridge.
    *   `scripting/service.py`: Enforce `config.ENABLE_ARCPY_EXEC` before any routing; add explicit `target_active_pro: bool = False` (or route when `ArcGISProject("CURRENT")` is targeted) to call `BridgeClient.execute(...)` only for active-Pro scripts while keeping all other `execute_arcpy_code` calls in headless `arcgispro-py3`.

#### 12. `arcgis_pro_mcp/prompts/__init__.py` (Modify)

*   **Type / Scope:** MCP System Prompts
*   **Proposed Changes:** Replace instructions referencing `ai_live_action.py` and `AI_Live_Sync.pyt` with instructions describing live bridge execution and explicit bridge error handling.

#### 13. `ai_live_action.py`, `toolbox/AI_Live_Sync.pyt`, `toolbox/README_AI_LIVE_SYNC.md` (Delete)

*   **Type / Scope:** Legacy Synchronization Workaround
*   **Proposed Changes:** Delete `ai_live_action.py`, `toolbox/AI_Live_Sync.pyt`, and `toolbox/README_AI_LIVE_SYNC.md`.

#### 14. `tests/test_server.py` (Modify), `tests/__init__.py` & `tests/test_bridge_client.py` (Create)

*   **Type / Scope:** Python Unit & Integration Tests
*   **Proposed Changes:** Create `tests/__init__.py` so `unittest discover` discovers `tests/`. Update `tests/test_server.py` to remove `stage_ai_live_action` expectations and remove/replace `test_09_ai_live_sync_toolbox`. Add `tests/test_bridge_client.py` using a local `http.server` test double and temporary `bridge.json` to verify `BRIDGE_NOT_RUNNING`, `BRIDGE_PAUSED`, `BRIDGE_BUSY`, `PROJECT_MISMATCH`, `CANCELLED`, `TIMEOUT`, `401` bearer auth rejection, `Host` header rejection, `CURRENT` vs headless routing in `execute_arcpy_code`, `asyncio.to_thread` non-blocking behavior, and Closed-Pro headless separation.

#### 15. `README.md`, `RULES.md`, `SKILLS.md` (Modify)

*   **Type / Scope:** Documentation
*   **Proposed Changes:** Document the `.NET 10.0 SDK (x64)` build prerequisite, `.esriAddinX` build/deploy steps, Dockpane controls (`Connect`, `Pause`, `Cancel`, `execute_arcpy_code` opt-in), `bridge.json` discovery, and the Closed-Pro vs. Live-Bridge error semantics.

### Verification Plan

*   **Pre-Build Check:** Verify `dotnet --list-sdks` includes `10.0.x` (installed under `Program Files\dotnet` for x64) before building `addin/ArcGISProMCP.csproj`.
*   **Compilation/Build:** Run `dotnet build addin/ArcGISProMCP.csproj -c Release` and verify `.esriAddinX` deploys to `%USERPROFILE%\Documents\ArcGIS\AddIns\ArcGISPro`.
*   **Python Unit Tests:** With `$env:PYTHONIOENCODING="utf-8"`, run `python -m unittest discover` in the active MCP Python environment (`arcgispro-py3` or `arcgispro-py3-mcp`) to verify zero new dependencies, standalone headless tools, and all `BridgeClient` error states.
*   **Manual / Live ArcGIS Pro E2E Verification:**
    1. Open ArcGIS Pro 3.8 with a test `.aprx`, click **Connect** in the Live Bridge Dockpane, and confirm `%LOCALAPPDATA%\ArcGISProMCP\bridge.json` is created with `"state": "connected"`.
    2. Invoke `set_layer_symbology` and `execute_arcpy_code` (`CURRENT`, with Dockpane opt-in enabled) from the MCP host; confirm live map update and Dockpane log entry (`undoable: false`).
    3. Click **Pause** and verify MCP session calls return `BRIDGE_PAUSED` without creating `ai_live_action.py`.
    4. Start a long-running GP task, click **Cancel** in the Dockpane, and verify `CANCELLED` is returned and `%TEMP%\ArcGISProMCP\<request_id>\` is deleted.

--------------------------------------------------------------------------------

*Drafted with EGM*
