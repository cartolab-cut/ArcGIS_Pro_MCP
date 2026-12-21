"""Layer symbology rendering and color parsing helpers."""

from __future__ import annotations

import gc
import os
from typing import Any, Dict, List, Optional, Union
import arcpy

from ...utils import is_wcag_accessible, sanitize_path
from .._bridge_helpers import locked_project_error, resolve_project_dir, try_bridge_call


def parse_color_spec(color_val: Any) -> Optional[Dict[str, List[int]]]:
    """Parse hex strings, RGB lists, or color dicts into ArcPy CIM color dictionaries.

    Examples:
        '#FF0000' -> {'RGB': [255, 0, 0, 100]}
        [0, 128, 255] -> {'RGB': [0, 128, 255, 100]}
        [0, 128, 255, 80] -> {'RGB': [0, 128, 255, 80]}
        {'RGB': [255, 0, 0, 100]} -> {'RGB': [255, 0, 0, 100]}
    """
    if not color_val:
        return None

    if isinstance(color_val, dict) and "RGB" in color_val:
        return color_val

    if isinstance(color_val, (list, tuple)):
        vals = [int(v) for v in color_val]
        if len(vals) == 3:
            return {"RGB": [vals[0], vals[1], vals[2], 100]}
        elif len(vals) >= 4:
            return {"RGB": [vals[0], vals[1], vals[2], vals[3]]}

    if isinstance(color_val, str):
        c = color_val.strip().lstrip("#")
        if len(c) == 6:
            r = int(c[0:2], 16)
            g = int(c[2:4], 16)
            b = int(c[4:6], 16)
            return {"RGB": [r, g, b, 100]}
        elif len(c) == 8:
            r = int(c[0:2], 16)
            g = int(c[2:4], 16)
            b = int(c[4:6], 16)
            a = int(c[6:8], 16)
            return {"RGB": [r, g, b, a]}

    return None


def set_layer_symbology(
    project_path: str,
    map_name: str,
    layer_name: str,
    renderer_type: str = "SimpleRenderer",
    symbol_color: Optional[Union[Dict[str, Any], List[int], str]] = None,
    symbol_size: Optional[float] = None,
    outline_color: Optional[Union[Dict[str, Any], List[int], str]] = None,
    outline_width: Optional[float] = None,
    field_name: Optional[str] = None,
    color_ramp_name: Optional[str] = None,
    break_count: Optional[int] = 5,
    classification_method: Optional[str] = "NaturalBreaks",
    save_copy_path: Optional[str] = None,
    export_lyrx: bool = False,
    aprx: Any = None,
    use_bridge: bool = True,
) -> Dict[str, Any]:
    """Configure symbology renderer (SimpleRenderer, UniqueValueRenderer, GraduatedColorsRenderer)."""
    clean_proj = sanitize_path(project_path)
    if aprx is None:
        bridged = try_bridge_call(
            "cartography",
            "set_layer_symbology",
            {
                "project_path": clean_proj,
                "map_name": map_name,
                "layer_name": layer_name,
                "renderer_type": renderer_type,
                "symbol_color": symbol_color,
                "symbol_size": symbol_size,
                "outline_color": outline_color,
                "outline_width": outline_width,
                "field_name": field_name,
                "color_ramp_name": color_ramp_name,
                "break_count": break_count,
                "classification_method": classification_method,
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

        if not hasattr(target_layer, "symbology"):
            return {"success": False, "error": f"Layer '{layer_name}' does not support symbology."}

        sym = target_layer.symbology
        clean_renderer = str(renderer_type).strip()

        available_fields: List[str] = []
        try:
            desc = arcpy.da.Describe(target_layer)
            available_fields = [f.name for f in desc.get("fields", [])]
        except Exception:
            pass

        if field_name and available_fields and field_name not in available_fields:
            return {
                "success": False,
                "error": f"Field '{field_name}' not found on layer '{target_layer.name}'. Available fields: {available_fields}",
            }

        # 1. SimpleRenderer
        if clean_renderer.lower() in ("simplerenderer", "simple"):
            if sym.renderer.type != "SimpleRenderer":
                sym.updateRenderer("SimpleRenderer")

            parsed_color = parse_color_spec(symbol_color)
            if parsed_color and hasattr(sym.renderer.symbol, "color"):
                sym.renderer.symbol.color = parsed_color

            if symbol_size is not None:
                if hasattr(sym.renderer.symbol, "size"):
                    sym.renderer.symbol.size = float(symbol_size)
                elif hasattr(sym.renderer.symbol, "width"):
                    sym.renderer.symbol.width = float(symbol_size)

            parsed_outline = parse_color_spec(outline_color)
            if parsed_outline and hasattr(sym.renderer.symbol, "outlineColor"):
                sym.renderer.symbol.outlineColor = parsed_outline

            if outline_width is not None and hasattr(sym.renderer.symbol, "outlineWidth"):
                sym.renderer.symbol.outlineWidth = float(outline_width)

            target_layer.symbology = sym

        # 2. UniqueValueRenderer
        elif clean_renderer.lower() in ("uniquevaluerenderer", "unique_value", "uniquevalue"):
            sym.updateRenderer("UniqueValueRenderer")
            if field_name:
                sym.renderer.fields = [field_name]

            if color_ramp_name:
                ramps = active_aprx.listColorRamps(color_ramp_name)
                if ramps:
                    sym.renderer.colorRamp = ramps[0]
            else:
                all_ramps = active_aprx.listColorRamps()
                if all_ramps:
                    sym.renderer.colorRamp = all_ramps[0]

            target_layer.symbology = sym

        # 3. GraduatedColorsRenderer
        elif clean_renderer.lower() in ("graduatedcolorsrenderer", "graduated_colors", "graduatedcolors"):
            if break_count is not None and int(break_count) < 2:
                return {
                    "success": False,
                    "error": f"GraduatedColorsRenderer requires break_count >= 2, got {break_count}.",
                }

            sym.updateRenderer("GraduatedColorsRenderer")
            if field_name:
                sym.renderer.classificationField = field_name
            if break_count:
                sym.renderer.breakCount = int(break_count)
            if classification_method and hasattr(sym.renderer, "classificationMethod"):
                try:
                    sym.renderer.classificationMethod = str(classification_method)
                except Exception:
                    pass

            if color_ramp_name:
                ramps = active_aprx.listColorRamps(color_ramp_name)
                if ramps:
                    sym.renderer.colorRamp = ramps[0]
            else:
                all_ramps = active_aprx.listColorRamps()
                if all_ramps:
                    sym.renderer.colorRamp = all_ramps[0]

            target_layer.symbology = sym

        else:
            return {
                "success": False,
                "error": f"Unsupported renderer type '{renderer_type}'. Supported: 'SimpleRenderer', 'UniqueValueRenderer', 'GraduatedColorsRenderer'.",
            }

        # Evaluate WCAG accessibility if color is provided
        accessibility_info = None
        if symbol_color:
            accessibility_info = {
                "against_white_bg": is_wcag_accessible(symbol_color, "#FFFFFF", min_ratio=3.0),
                "against_dark_bg": is_wcag_accessible(symbol_color, "#000000", min_ratio=3.0),
            }

        project_dir = resolve_project_dir(active_aprx, clean_proj)
        effective_proj = getattr(active_aprx, "filePath", None) or clean_proj
        lyrx_exported = None
        if export_lyrx:
            sanitized_name = "".join(c for c in target_layer.name if c.isalnum() or c in ("_", "-"))
            lyrx_exported = os.path.join(project_dir, f"{sanitized_name}.lyrx")
            try:
                target_layer.saveACopy(lyrx_exported)
            except Exception:
                lyrx_exported = None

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
            "layer_name": target_layer.name,
            "map_name": target_map.name,
            "renderer_type": clean_renderer,
            "classification_field": field_name,
            "saved_project": saved_path,
            "lyrx_exported": lyrx_exported,
            "accessibility": accessibility_info,
        }
    finally:
        if owned_aprx:
            sym = None
            target_layer = None
            target_map = None
            active_aprx = None
            gc.collect()
