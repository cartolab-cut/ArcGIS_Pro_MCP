"""Project map basemap and spatial reference helpers."""

from __future__ import annotations

import gc
import json
import os
import time
from typing import Any, Dict, Optional
import arcpy

from ...utils import sanitize_path
from .._bridge_helpers import locked_project_error, resolve_project_dir, try_bridge_call

BUILTIN_BASEMAPS: Dict[str, str] = {
    "topographic": "Topographic",
    "topo": "Topographic",
    "imagery": "Imagery",
    "satellite": "Imagery",
    "hybrid": "Imagery Hybrid",
    "imagery hybrid": "Imagery Hybrid",
    "streets": "Streets",
    "navigation": "Navigation",
    "light gray canvas": "Light Gray Canvas",
    "light gray": "Light Gray Canvas",
    "dark gray canvas": "Dark Gray Canvas",
    "dark gray": "Dark Gray Canvas",
    "oceans": "Oceans",
    "terrain with labels": "Terrain with Labels",
    "terrain": "Terrain with Labels",
    "streets (night)": "Streets (Night)",
    "streets night": "Streets (Night)",
}

KNOWN_CUSTOM_BASEMAPS: Dict[str, str] = {
    "google satellite": "https://mt1.google.com/vt/lyrs=s&x={col}&y={row}&z={level}",
    "google hybrid": "https://mt1.google.com/vt/lyrs=y&x={col}&y={row}&z={level}",
    "google roads": "https://mt1.google.com/vt/lyrs=m&x={col}&y={row}&z={level}",
    "google terrain": "https://mt1.google.com/vt/lyrs=p&x={col}&y={row}&z={level}",
    "openstreetmap": "https://tile.openstreetmap.org/{level}/{col}/{row}.png",
    "osm": "https://tile.openstreetmap.org/{level}/{col}/{row}.png",
    "cartodb dark": "https://a.basemaps.cartocdn.com/dark_all/{level}/{col}/{row}.png",
    "cartodb light": "https://a.basemaps.cartocdn.com/light_all/{level}/{col}/{row}.png",
}


def set_basemap(
    project_path: str,
    basemap_name: str,
    map_name: Optional[str] = None,
    custom_url: Optional[str] = None,
    save_copy_path: Optional[str] = None,
    export_lyrx: bool = False,
    aprx: Any = None,
    use_bridge: bool = True,
) -> Dict[str, Any]:
    """Change the basemap of a project map to a built-in gallery basemap or custom XYZ tile service."""
    clean_proj = sanitize_path(project_path)
    if aprx is None:
        bridged = try_bridge_call(
            "projects",
            "set_basemap",
            {
                "project_path": clean_proj,
                "basemap_name": basemap_name,
                "map_name": map_name,
                "custom_url": custom_url,
                "save_copy_path": save_copy_path,
                "export_lyrx": export_lyrx,
            },
            clean_proj,
            use_bridge,
        )
        if bridged is not None:
            return bridged
        if not os.path.isfile(clean_proj):
            return {"success": False, "error": f"Project file not found at: {clean_proj}"}
        try:
            active_aprx = arcpy.mp.ArcGISProject(clean_proj)
        except OSError:
            return locked_project_error(clean_proj)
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
                return {"success": False, "error": f"Map '{map_name}' not found."}
        else:
            target_map = maps[0]

        norm_name = basemap_name.strip().lower()
        is_custom = bool(custom_url) or (norm_name in KNOWN_CUSTOM_BASEMAPS)
        tile_url = custom_url or KNOWN_CUSTOM_BASEMAPS.get(norm_name)

        removed_layers = []
        for lyr in target_map.listLayers():
            if getattr(lyr, "isBasemapLayer", False):
                removed_layers.append(lyr.name)
                target_map.removeLayer(lyr)

        if is_custom and tile_url:
            new_layer = target_map.addDataFromPath(tile_url)
            if new_layer:
                new_layer.name = basemap_name
                try:
                    cim = new_layer.getDefinition("V3")
                    cim.layerType = "BasemapBackground"
                    cim.name = basemap_name
                    new_layer.setDefinition(cim)
                except Exception:
                    pass
        else:
            resolved_name = BUILTIN_BASEMAPS.get(norm_name, basemap_name)
            target_map.addBasemap(resolved_name)

        lyrx_path = None
        project_dir = resolve_project_dir(active_aprx, clean_proj)
        effective_proj = getattr(active_aprx, "filePath", None) or clean_proj
        if export_lyrx:
            lyrx_path = os.path.join(project_dir, "Active_Basemap.lyrx")
            for lyr in target_map.listLayers():
                if getattr(lyr, "isBasemapLayer", False):
                    try:
                        lyr.saveACopy(lyrx_path)
                        break
                    except Exception:
                        pass

        state_file = os.path.join(project_dir, "active_basemap_state.json")
        try:
            state = {}
            if os.path.exists(state_file):
                try:
                    with open(state_file, "r", encoding="utf-8") as f:
                        state = json.load(f)
                except Exception:
                    pass
            state.update({
                "basemap_name": basemap_name,
                "is_custom": is_custom,
                "tile_url": tile_url,
                "map_name": target_map.name,
                "project_path": effective_proj,
                "lyrx_path": lyrx_path,
                "timestamp": time.time(),
            })
            with open(state_file, "w", encoding="utf-8") as f:
                json.dump(state, f, indent=2)
        except Exception:
            pass

        saved_path = None
        if save_copy_path:
            clean_save = sanitize_path(save_copy_path)
            active_aprx.saveACopy(clean_save)
            saved_path = clean_save
        elif owned_aprx:
            try:
                active_aprx.save()
                saved_path = clean_proj
            except OSError:
                return locked_project_error(clean_proj)
        else:
            saved_path = effective_proj

        return {
            "success": True,
            "map_name": target_map.name,
            "basemap_applied": basemap_name,
            "is_custom_xyz": is_custom,
            "removed_layers": removed_layers,
            "saved_project": saved_path,
            "lyrx_exported": lyrx_path,
        }
    finally:
        if owned_aprx:
            target_map = None
            active_aprx = None
            gc.collect()


def set_map_spatial_reference(
    project_path: str,
    epsg_code: int,
    map_name: Optional[str] = None,
    save_copy_path: Optional[str] = None,
    aprx: Any = None,
    use_bridge: bool = True,
) -> Dict[str, Any]:
    """Set the spatial reference (coordinate system / EPSG) of a project map."""
    clean_proj = sanitize_path(project_path)
    if aprx is None:
        bridged = try_bridge_call(
            "projects",
            "set_map_spatial_reference",
            {
                "project_path": clean_proj,
                "epsg_code": epsg_code,
                "map_name": map_name,
                "save_copy_path": save_copy_path,
            },
            clean_proj,
            use_bridge,
        )
        if bridged is not None:
            return bridged
        if not os.path.isfile(clean_proj):
            return {"success": False, "error": f"Project file not found at: {clean_proj}"}

    sr = arcpy.SpatialReference(int(epsg_code))
    if not sr or not sr.name:
        return {"success": False, "error": f"Invalid EPSG code: {epsg_code}"}

    if aprx is None:
        try:
            active_aprx = arcpy.mp.ArcGISProject(clean_proj)
        except OSError:
            return locked_project_error(clean_proj)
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
                return {"success": False, "error": f"Map '{map_name}' not found."}
        else:
            target_map = maps[0]

        prev_sr = target_map.spatialReference.name
        prev_code = target_map.spatialReference.factoryCode

        target_map.spatialReference = sr

        project_dir = resolve_project_dir(active_aprx, clean_proj)
        effective_proj = getattr(active_aprx, "filePath", None) or clean_proj

        state_file = os.path.join(project_dir, "active_basemap_state.json")
        try:
            state = {}
            if os.path.exists(state_file):
                with open(state_file, "r", encoding="utf-8") as f:
                    state = json.load(f)
            state["spatial_reference"] = {
                "factory_code": sr.factoryCode,
                "name": sr.name,
                "type": sr.type,
                "linear_unit": sr.linearUnitName,
            }
            with open(state_file, "w", encoding="utf-8") as f:
                json.dump(state, f, indent=2)
        except Exception:
            pass

        saved_path = None
        if save_copy_path:
            clean_save = sanitize_path(save_copy_path)
            active_aprx.saveACopy(clean_save)
            saved_path = clean_save
        elif owned_aprx:
            try:
                active_aprx.save()
                saved_path = clean_proj
            except OSError:
                return locked_project_error(clean_proj)
        else:
            saved_path = effective_proj

        return {
            "success": True,
            "map_name": target_map.name,
            "previous_spatial_reference": f"{prev_sr} (EPSG:{prev_code})",
            "new_spatial_reference": {
                "name": sr.name,
                "factory_code": sr.factoryCode,
                "type": sr.type,
                "linear_unit_name": sr.linearUnitName,
            },
            "saved_project": saved_path,
        }
    finally:
        if owned_aprx:
            target_map = None
            sr = None
            active_aprx = None
            gc.collect()
