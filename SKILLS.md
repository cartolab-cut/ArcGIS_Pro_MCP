# ArcGIS Pro MCP Server Skills

Reusable multi-step operational playbooks for AI assistants interacting with ArcGIS Pro via MCP tools. Also exposed via the MCP resource `arcgis://docs/skills`.

---

## 1. Project Inspection & Discovery

1. Call `inspect_project(project_path)` to list maps, layouts, default geodatabase, and default toolbox.
2. Call `list_map_layers(project_path, map_name)` to inspect layer names, visibility, data sources, and definition queries.
3. Call `get_layer_properties(project_path, map_name, layer_name)` or `describe_dataset(dataset_path)` to verify geometry type, spatial reference (WKID/EPSG), extent, and exact field names before querying or symbolizing.

---

## 2. Cartography, Accessibility & Live Sync

1. Inspect the layer schema first (`get_layer_properties`) to confirm classification fields exist and check their types.
2. Apply styling directly on the layer with `set_layer_symbology(..., export_lyrx=False)`:
   - Single symbol: `renderer_type="SimpleRenderer"` with `symbol_color`, `symbol_size`, `outline_color`.
   - Categorical: `renderer_type="UniqueValueRenderer"` with `field_name` and colorblind-safe palettes.
   - Quantitative choropleth: `renderer_type="GraduatedColorsRenderer"` with `field_name`, `break_count` (2–32), `classification_method` (`NaturalBreaks`, `Quantile`, `EqualInterval`), and `color_ramp_name` (e.g., `Viridis`, `Plasma`, `Cividis`).
3. Check the returned `accessibility` WCAG 2.1 contrast ratios (target `>= 3.0:1` for symbols, `>= 4.5:1` for labels).
4. Configure dynamic Arcade labels with `set_layer_labels` (e.g., `expression="$feature.Name"`).
5. **When the `.aprx` is open in ArcGIS Pro**: Ensure the user clicked **Connect** in the **MCP Live Bridge** Dockpane. Project and cartography tools automatically route via `%LOCALAPPDATA%\ArcGISProMCP\bridge.json` against `ArcGISProject("CURRENT")` and refresh the active map view immediately. If the bridge is disconnected, paused, unauthorized, or targeting a different `.aprx`, handle the explicit error code (`BRIDGE_NOT_RUNNING`, `BRIDGE_PAUSED`, `PROJECT_MISMATCH`, `BRIDGE_BUSY`, `UNAUTHORIZED`, `CANCELLED`, `TIMEOUT`).
6. Export maps via `export_map` (`300` DPI for print, `96–150` DPI for web).

---

## 3. Spatial Analysis & Geodesic Proximity

1. Inspect inputs with `describe_dataset` to compare spatial references.
2. For distance operations (`buffer_analysis`, `select_features_by_location` with `WITHIN_A_DISTANCE`, `spatial_join`):
   - Prefer inputs in a projected coordinate system with linear units (`Meters`, `Feet`).
   - Note that `buffer_analysis` automatically handles geodesic buffering when geographic coordinates are used.
3. Store intermediate and output feature classes inside a File Geodatabase (`.gdb`) created via `create_file_gdb` rather than Shapefiles (`.shp`) to avoid 10-character field truncation and 2 GB file limits.
4. Query results with `query_features` (supports SQL `WHERE`, `limit`/`offset` pagination, and optional WKT geometries) or aggregate metrics with `get_summary_statistics`.

---

## 4. Raster & Terrain Surface Analysis

1. Inspect DEM metadata (`width_pixels`, `height_pixels`, band count, pixel type, spatial reference) with `describe_raster`.
2. Run terrain derivatives (`create_hillshade`, `calculate_slope`, `calculate_aspect`, `create_contours`, `extract_raster_by_mask`). Spatial/3D Analyst licenses are checked out and back in automatically via `extension_scope`.
3. Inspect `geoprocessing_messages` in any response if an ESRI error occurs.

---

## 5. Geodatabase & Schema Management

1. Create `.gdb` containers with `create_file_gdb` and feature classes with `create_feature_class(out_path, out_name, geometry_type, spatial_reference_wkid)`.
2. Inspect existing contents with `list_gdb_contents(gdb_path)`.
3. Extend schemas with `add_field` and populate attributes via `calculate_field` (`PYTHON3` expressions).
4. Convert spatial formats (`Shapefile`, `GDB Feature Class`, `GeoJSON`) using `export_dataset` (for tabular `CSV` exports, use `run_geoprocessing_tool("ExportTable_conversion", ...)`).

---

## 6. Error Recovery & Diagnostics

- **File locked / Bridge errors (`BRIDGE_NOT_RUNNING`, `BRIDGE_PAUSED`, `PROJECT_MISMATCH`, `BRIDGE_BUSY`, `UNAUTHORIZED`, `CANCELLED`, `TIMEOUT`)**: Do not create `_updated.aprx`. When `BRIDGE_NOT_RUNNING` occurs on a locked `.aprx`, ask the user to click **Connect** in the **MCP Live Bridge** Dockpane in ArcGIS Pro. When `BRIDGE_PAUSED` occurs, wait for the user to click **Resume**. Standalone `.gdb`/raster tools continue running in headless `arcgispro-py3`.
- **Missing license (`ERROR 000824`)**: Verify extension availability with `manage_extension(extension_name, action="status")`.
- **Invalid geometry (`ERROR 000582`)**: Use `run_geoprocessing_tool("RepairGeometry_management", {"in_features": ...})` or inspect via `describe_dataset`.
- **Complex multi-step ArcPy workflows**: When `ENABLE_ARCPY_EXEC=true`, use `execute_arcpy_code` with `return_variables` for atomic custom cursor/geometry operations.
