"""Standalone .lyrx layer file import and export helpers."""

from __future__ import annotations

import gc
import os
from typing import Any, Dict, Optional
import arcpy

from ...utils import capture_arcpy_messages, sanitize_path
from .._bridge_helpers import locked_project_error, try_bridge_call


def apply_symbology_from_layer(
    in_layer: str,
    symbology_layer: str,
    symbology_fields: Optional[str] = None,
    update_symbology: str = "DEFAULT",
) -> Dict[str, Any]:
    """Apply symbology definition from a .lyrx file or existing layer."""
    clean_in = sanitize_path(in_layer)
    clean_sym = sanitize_path(symbology_layer)

    if not os.path.exists(clean_sym) and not arcpy.Exists(clean_sym):
        return {"success": False, "error": f"Symbology source not found at: {clean_sym}"}

    arcpy.management.ApplySymbologyFromLayer(
        in_layer=clean_in,
        in_symbology_layer=clean_sym,
        symbology_fields=symbology_fields or "#",
        update_symbology=update_symbology,
    )

    return {
        "success": True,
        "message": f"Successfully applied symbology from {clean_sym} to {clean_in}",
        "target_layer": clean_in,
        "symbology_source": clean_sym,
        "geoprocessing_messages": capture_arcpy_messages(),
    }


def create_layer_file(
    project_path: str,
    map_name: str,
    layer_name: str,
    out_lyrx_path: str,
    aprx: Any = None,
    use_bridge: bool = True,
) -> Dict[str, Any]:
    """Export a layer from an ArcGIS Pro project to a standalone .lyrx file."""
    clean_proj = sanitize_path(project_path)
    clean_out = sanitize_path(out_lyrx_path)

    if aprx is None:
        bridged = try_bridge_call(
            "cartography",
            "create_layer_file",
            {
                "project_path": clean_proj,
                "map_name": map_name,
                "layer_name": layer_name,
                "out_lyrx_path": clean_out,
            },
            clean_proj,
            use_bridge,
        )
        if bridged is not None:
            return bridged
        try:
            active_aprx = arcpy.mp.ArcGISProject(clean_proj)
        except OSError:
            return locked_project_error(clean_proj)
    else:
        active_aprx = aprx

    os.makedirs(os.path.dirname(os.path.abspath(clean_out)), exist_ok=True)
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
            return {"success": False, "error": f"Layer '{layer_name}' not found."}

        target_layer.saveACopy(clean_out)
        return {
            "success": True,
            "message": f"Layer '{layer_name}' saved to layer file at {clean_out}",
            "layer_name": layer_name,
            "out_lyrx_path": clean_out,
        }
    finally:
        if owned_aprx:
            target_layer = None
            target_map = None
            active_aprx = None
            gc.collect()
