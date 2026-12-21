"""Project inspection, map layer listing, and layer property helpers."""

from __future__ import annotations

import gc
import os
from typing import Any, Dict, Optional
import arcpy

from ...utils import format_extent, format_spatial_reference, sanitize_path
from .._bridge_helpers import locked_project_error, try_bridge_call


def inspect_project(
    project_path: str,
    aprx: Any = None,
    use_bridge: bool = True,
) -> Dict[str, Any]:
    """Inspect an ArcGIS Pro project (.aprx) file and return its maps, layouts, and databases."""
    clean_path = sanitize_path(project_path)
    if aprx is None:
        bridged = try_bridge_call(
            "projects",
            "inspect_project",
            {"project_path": clean_path},
            clean_path,
            use_bridge,
        )
        if bridged is not None:
            return bridged
        if not os.path.isfile(clean_path):
            return {"success": False, "error": f"Project file not found at: {clean_path}"}
        try:
            active_aprx = arcpy.mp.ArcGISProject(clean_path)
        except OSError:
            return locked_project_error(clean_path)
    else:
        active_aprx = aprx

    owned_aprx = aprx is None
    try:
        maps_info = []
        for m in active_aprx.listMaps():
            maps_info.append({
                "name": m.name,
                "map_type": getattr(m, "mapType", "Unknown"),
                "layer_count": len(m.listLayers()),
                "table_count": len(m.listTables()),
                "spatial_reference": format_spatial_reference(m.spatialReference),
            })

        layouts_info = []
        for l in active_aprx.listLayouts():
            layouts_info.append({
                "name": l.name,
                "page_width": getattr(l, "pageWidth", 0),
                "page_height": getattr(l, "pageHeight", 0),
                "page_units": getattr(l, "pageUnits", "Unknown"),
            })

        return {
            "success": True,
            "project_path": getattr(active_aprx, "filePath", None) or clean_path,
            "default_geodatabase": active_aprx.defaultGeodatabase,
            "default_toolbox": active_aprx.defaultToolbox,
            "home_folder": active_aprx.homeFolder,
            "maps": maps_info,
            "layouts": layouts_info,
        }
    finally:
        if owned_aprx:
            active_aprx = None
            gc.collect()


def list_map_layers(
    project_path: str,
    map_name: Optional[str] = None,
    aprx: Any = None,
    use_bridge: bool = True,
) -> Dict[str, Any]:
    """List all layers and tables within a project's map."""
    clean_path = sanitize_path(project_path)
    if aprx is None:
        bridged = try_bridge_call(
            "projects",
            "list_map_layers",
            {"project_path": clean_path, "map_name": map_name},
            clean_path,
            use_bridge,
        )
        if bridged is not None:
            return bridged
        if not os.path.isfile(clean_path):
            return {"success": False, "error": f"Project file not found at: {clean_path}"}
        try:
            active_aprx = arcpy.mp.ArcGISProject(clean_path)
        except OSError:
            return locked_project_error(clean_path)
    else:
        active_aprx = aprx

    owned_aprx = aprx is None
    try:
        maps = active_aprx.listMaps()
        if not maps:
            return {"success": False, "error": "No maps found in project."}

        target_map = None
        if map_name:
            for m in maps:
                if m.name.lower() == map_name.lower():
                    target_map = m
                    break
            if not target_map:
                available = [m.name for m in maps]
                return {"success": False, "error": f"Map '{map_name}' not found. Available maps: {available}"}
        else:
            target_map = maps[0]

        layers_data = []
        for lyr in target_map.listLayers():
            info = {
                "name": lyr.name,
                "long_name": getattr(lyr, "longName", lyr.name),
                "visible": bool(lyr.visible),
                "is_feature_layer": bool(lyr.isFeatureLayer),
                "is_raster_layer": bool(lyr.isRasterLayer),
                "is_group_layer": bool(lyr.isGroupLayer),
            }
            if lyr.isFeatureLayer or lyr.isRasterLayer:
                try:
                    info["data_source"] = lyr.dataSource
                except Exception:
                    info["data_source"] = "Unavailable"
            if lyr.isFeatureLayer:
                try:
                    info["definition_query"] = lyr.definitionQuery
                except Exception:
                    pass
            layers_data.append(info)

        tables_data = []
        for tbl in target_map.listTables():
            tables_data.append({
                "name": tbl.name,
                "data_source": getattr(tbl, "dataSource", "Unavailable"),
            })

        return {
            "success": True,
            "project_path": getattr(active_aprx, "filePath", None) or clean_path,
            "map_name": target_map.name,
            "layers": layers_data,
            "tables": tables_data,
        }
    finally:
        if owned_aprx:
            target_map = None
            active_aprx = None
            gc.collect()


def get_layer_properties(
    project_path: str,
    map_name: str,
    layer_name: str,
    aprx: Any = None,
    use_bridge: bool = True,
) -> Dict[str, Any]:
    """Retrieve detailed properties, fields schema, extent, and feature count for a layer."""
    clean_path = sanitize_path(project_path)
    if aprx is None:
        bridged = try_bridge_call(
            "projects",
            "get_layer_properties",
            {"project_path": clean_path, "map_name": map_name, "layer_name": layer_name},
            clean_path,
            use_bridge,
        )
        if bridged is not None:
            return bridged
        try:
            active_aprx = arcpy.mp.ArcGISProject(clean_path)
        except OSError:
            return locked_project_error(clean_path)
    else:
        active_aprx = aprx

    owned_aprx = aprx is None
    try:
        target_map = None
        for m in active_aprx.listMaps():
            if m.name.lower() == map_name.lower():
                target_map = m
                break
        if not target_map:
            return {"success": False, "error": f"Map '{map_name}' not found."}

        target_layer = None
        for lyr in target_map.listLayers():
            if lyr.name.lower() == layer_name.lower():
                target_layer = lyr
                break
        if not target_layer:
            return {"success": False, "error": f"Layer '{layer_name}' not found in map '{map_name}'."}

        desc_info: Dict[str, Any] = {
            "name": target_layer.name,
            "is_feature_layer": target_layer.isFeatureLayer,
            "is_raster_layer": target_layer.isRasterLayer,
            "visible": target_layer.visible,
        }

        if target_layer.isFeatureLayer:
            try:
                desc = arcpy.da.Describe(target_layer)
                fields = []
                for f in desc.get("fields", []):
                    fields.append({
                        "name": f.name,
                        "type": f.type,
                        "length": f.length,
                        "alias": f.aliasName,
                        "editable": f.editable,
                    })

                feature_count = int(arcpy.management.GetCount(target_layer)[0])

                desc_info.update({
                    "data_source": getattr(target_layer, "dataSource", ""),
                    "definition_query": getattr(target_layer, "definitionQuery", ""),
                    "shape_type": desc.get("shapeType"),
                    "feature_count": feature_count,
                    "extent": format_extent(desc.get("extent")),
                    "spatial_reference": format_spatial_reference(desc.get("spatialReference")),
                    "fields": fields,
                })
            except Exception as e:
                desc_info["describe_error"] = str(e)

        return {"success": True, "layer_properties": desc_info}
    finally:
        if owned_aprx:
            target_map = None
            active_aprx = None
            gc.collect()
