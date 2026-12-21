"""Project layer addition and layout export helpers."""

from __future__ import annotations

import gc
import os
from typing import Any, Dict, Optional
import arcpy

from ...utils import sanitize_path
from .._bridge_helpers import locked_project_error, try_bridge_call


def export_map(
    project_path: str,
    map_name: str,
    output_image_path: str,
    width: int = 1920,
    height: int = 1080,
    resolution_dpi: int = 300,
    format_type: str = "PNG",
    aprx: Any = None,
    use_bridge: bool = True,
) -> Dict[str, Any]:
    """Export a project map layout to an image or document."""
    clean_proj = sanitize_path(project_path)
    clean_out = sanitize_path(output_image_path)

    if aprx is None:
        bridged = try_bridge_call(
            "projects",
            "export_map",
            {
                "project_path": clean_proj,
                "map_name": map_name,
                "output_image_path": clean_out,
                "width": width,
                "height": height,
                "resolution_dpi": resolution_dpi,
                "format_type": format_type,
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

        exported = False
        for l in active_aprx.listLayouts():
            for mf in l.listElements("MAPFRAME_ELEMENT"):
                if mf.map and mf.map.name.lower() == target_map.name.lower():
                    fmt = str(format_type).upper()
                    if fmt == "PNG":
                        l.exportToPNG(clean_out, resolution=resolution_dpi)
                    elif fmt in ("JPEG", "JPG"):
                        l.exportToJPEG(clean_out, resolution=resolution_dpi)
                    elif fmt == "PDF":
                        l.exportToPDF(clean_out, resolution=resolution_dpi)
                    elif fmt == "TIFF":
                        l.exportToTIFF(clean_out, resolution=resolution_dpi)
                    else:
                        l.exportToPNG(clean_out, resolution=resolution_dpi)
                    exported = True
                    return {
                        "success": True,
                        "message": f"Exported map layout frame to {clean_out}",
                        "output_path": clean_out,
                        "layout_used": l.name,
                    }

        if not exported:
            return {
                "success": False,
                "error": f"No layout containing a MapFrame for map '{map_name}' was found. In ArcGIS Pro, map exports are rendered via Layout MapFrames.",
                "available_layouts": [l.name for l in active_aprx.listLayouts()],
            }
    finally:
        if owned_aprx:
            target_map = None
            active_aprx = None
            gc.collect()


def add_layer_to_map(
    project_path: str,
    map_name: str,
    data_path: str,
    save_copy_path: Optional[str] = None,
    aprx: Any = None,
    use_bridge: bool = True,
) -> Dict[str, Any]:
    """Add a spatial dataset into a project map."""
    clean_proj = sanitize_path(project_path)
    clean_data = sanitize_path(data_path)

    if aprx is None:
        bridged = try_bridge_call(
            "projects",
            "add_layer_to_map",
            {
                "project_path": clean_proj,
                "map_name": map_name,
                "data_path": clean_data,
                "save_copy_path": save_copy_path,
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

    owned_aprx = aprx is None
    try:
        target_map = None
        for m in active_aprx.listMaps():
            if m.name.lower() == map_name.lower():
                target_map = m
                break
        if not target_map:
            return {"success": False, "error": f"Map '{map_name}' not found."}

        target_map.addDataFromPath(clean_data)

        if save_copy_path:
            clean_save = sanitize_path(save_copy_path)
            active_aprx.saveACopy(clean_save)
            out_project = clean_save
        elif owned_aprx:
            try:
                active_aprx.save()
                out_project = clean_proj
            except OSError:
                return locked_project_error(clean_proj)
        else:
            out_project = getattr(active_aprx, "filePath", None) or clean_proj

        return {
            "success": True,
            "message": f"Successfully added {clean_data} to map '{target_map.name}'.",
            "saved_project": out_project,
        }
    finally:
        if owned_aprx:
            target_map = None
            active_aprx = None
            gc.collect()
