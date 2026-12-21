"""Layer dynamic labeling and CIM font styling helpers."""

from __future__ import annotations

import gc
import os
from typing import Any, Dict, List, Optional, Union
import arcpy

from ...utils import is_wcag_accessible, sanitize_path
from .._bridge_helpers import locked_project_error, try_bridge_call
from ._symbology import parse_color_spec


def set_layer_labels(
    project_path: str,
    map_name: str,
    layer_name: str,
    enable_labels: bool = True,
    expression: Optional[str] = None,
    font_size: Optional[float] = 10.0,
    font_color: Optional[Union[Dict[str, Any], List[int], str]] = None,
    font_family: Optional[str] = "Arial",
    sql_query: Optional[str] = None,
    save_copy_path: Optional[str] = None,
    aprx: Any = None,
    use_bridge: bool = True,
) -> Dict[str, Any]:
    """Configure layer label visibility, Arcade expression, and font properties."""
    clean_proj = sanitize_path(project_path)
    if aprx is None:
        bridged = try_bridge_call(
            "cartography",
            "set_layer_labels",
            {
                "project_path": clean_proj,
                "map_name": map_name,
                "layer_name": layer_name,
                "enable_labels": enable_labels,
                "expression": expression,
                "font_size": font_size,
                "font_color": font_color,
                "font_family": font_family,
                "sql_query": sql_query,
                "save_copy_path": save_copy_path,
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

        if not target_layer.supports("SHOWLABELS"):
            return {"success": False, "error": f"Layer '{layer_name}' does not support labeling."}

        target_layer.showLabels = bool(enable_labels)

        if enable_labels:
            label_classes = target_layer.listLabelClasses()
            if not label_classes and hasattr(target_layer, "createLabelClass"):
                lc = target_layer.createLabelClass("Class 1", expression or "$feature.OBJECTID")
                label_classes = [lc]

            for lc in label_classes:
                if expression:
                    lc.expression = expression
                if sql_query is not None:
                    lc.SQLQuery = sql_query

                if font_size or font_color or font_family:
                    try:
                        cim = lc.getDefinition("V3")
                        if font_size:
                            cim.textSymbol.symbol.height = float(font_size)
                        if font_family:
                            cim.textSymbol.symbol.fontFamilyName = str(font_family)
                        parsed_col = parse_color_spec(font_color)
                        if parsed_col:
                            rgb_vals = parsed_col.get("RGB")
                            if rgb_vals and hasattr(cim.textSymbol.symbol, "symbol") and hasattr(cim.textSymbol.symbol.symbol, "symbolLayers"):
                                for sl in cim.textSymbol.symbol.symbol.symbolLayers:
                                    if hasattr(sl, "color") and hasattr(sl.color, "values"):
                                        sl.color.values = rgb_vals
                        lc.setDefinition(cim)
                    except Exception:
                        pass

        # Evaluate WCAG accessibility if font color is provided
        accessibility_info = None
        if font_color:
            accessibility_info = {
                "against_white_bg": is_wcag_accessible(font_color, "#FFFFFF", min_ratio=4.5),
                "against_dark_bg": is_wcag_accessible(font_color, "#000000", min_ratio=4.5),
            }

        effective_proj = getattr(active_aprx, "filePath", None) or clean_proj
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
            "labels_enabled": bool(enable_labels),
            "expression": expression,
            "font_size": font_size,
            "font_family": font_family,
            "saved_project": saved_path,
            "accessibility": accessibility_info,
        }
    finally:
        if owned_aprx:
            target_layer = None
            target_map = None
            active_aprx = None
            gc.collect()
