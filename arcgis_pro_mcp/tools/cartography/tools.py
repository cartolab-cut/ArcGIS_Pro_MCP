"""MCP tool adapters and ToolSpecs for Cartography, Symbology, and Labeling."""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Union
from mcp.types import ToolAnnotations

from ...utils import arcpy_safe
from .._mcp_adapter import ToolSpec
from .schemas import (
    ApplySymbologyFromLayerRequest,
    CreateLayerFileRequest,
    SetLayerLabelsRequest,
    SetLayerSymbologyRequest,
)
from .service import CartographyService


@arcpy_safe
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
) -> Dict[str, Any]:
    """Apply a symbology renderer directly to a layer (returns WCAG 2.1 contrast ratios; keeps `export_lyrx=False` by default)."""
    req = SetLayerSymbologyRequest(
        project_path=project_path,
        map_name=map_name,
        layer_name=layer_name,
        renderer_type=renderer_type,
        symbol_color=symbol_color,
        symbol_size=symbol_size,
        outline_color=outline_color,
        outline_width=outline_width,
        field_name=field_name,
        color_ramp_name=color_ramp_name,
        break_count=break_count,
        classification_method=classification_method,
        save_copy_path=save_copy_path,
        export_lyrx=export_lyrx,
    )
    return CartographyService.set_layer_symbology(
        project_path=req.project_path,
        map_name=req.map_name,
        layer_name=req.layer_name,
        renderer_type=req.renderer_type,
        symbol_color=req.symbol_color,
        symbol_size=req.symbol_size,
        outline_color=req.outline_color,
        outline_width=req.outline_width,
        field_name=req.field_name,
        color_ramp_name=req.color_ramp_name,
        break_count=req.break_count,
        classification_method=req.classification_method,
        save_copy_path=req.save_copy_path,
        export_lyrx=req.export_lyrx,
    )


@arcpy_safe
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
) -> Dict[str, Any]:
    """Configure layer label visibility, Arcade expression, and font styling (with WCAG 2.1 contrast checks)."""
    req = SetLayerLabelsRequest(
        project_path=project_path,
        map_name=map_name,
        layer_name=layer_name,
        enable_labels=enable_labels,
        expression=expression,
        font_size=font_size,
        font_color=font_color,
        font_family=font_family,
        sql_query=sql_query,
        save_copy_path=save_copy_path,
    )
    return CartographyService.set_layer_labels(
        project_path=req.project_path,
        map_name=req.map_name,
        layer_name=req.layer_name,
        enable_labels=req.enable_labels,
        expression=req.expression,
        font_size=req.font_size,
        font_color=req.font_color,
        font_family=req.font_family,
        sql_query=req.sql_query,
        save_copy_path=req.save_copy_path,
    )


@arcpy_safe
def apply_symbology_from_layer(
    in_layer: str,
    symbology_layer: str,
    symbology_fields: Optional[str] = None,
    update_symbology: str = "DEFAULT",
) -> Dict[str, Any]:
    """Apply symbology from a standalone .lyrx file or reference layer to a target layer."""
    req = ApplySymbologyFromLayerRequest(
        in_layer=in_layer,
        symbology_layer=symbology_layer,
        symbology_fields=symbology_fields,
        update_symbology=update_symbology,
    )
    return CartographyService.apply_symbology_from_layer(
        in_layer=req.in_layer,
        symbology_layer=req.symbology_layer,
        symbology_fields=req.symbology_fields,
        update_symbology=req.update_symbology,
    )


@arcpy_safe
def create_layer_file(
    project_path: str,
    map_name: str,
    layer_name: str,
    out_lyrx_path: str,
) -> Dict[str, Any]:
    """Export a styled project layer to a standalone .lyrx file when explicitly requested."""
    req = CreateLayerFileRequest(
        project_path=project_path,
        map_name=map_name,
        layer_name=layer_name,
        out_lyrx_path=out_lyrx_path,
    )
    return CartographyService.create_layer_file(
        project_path=req.project_path,
        map_name=req.map_name,
        layer_name=req.layer_name,
        out_lyrx_path=req.out_lyrx_path,
    )


TOOL_SPECS = (
    ToolSpec(
        fn=set_layer_symbology,
        annotations=ToolAnnotations(
            title="Set Layer Symbology",
            read_only_hint=False,
            destructive_hint=False,
            idempotent_hint=True,
            open_world_hint=False,
        ),
        request_model=SetLayerSymbologyRequest,
    ),
    ToolSpec(
        fn=set_layer_labels,
        annotations=ToolAnnotations(
            title="Set Layer Labels",
            read_only_hint=False,
            destructive_hint=False,
            idempotent_hint=True,
            open_world_hint=False,
        ),
        request_model=SetLayerLabelsRequest,
    ),
    ToolSpec(
        fn=apply_symbology_from_layer,
        annotations=ToolAnnotations(
            title="Apply Symbology From Layer",
            read_only_hint=False,
            destructive_hint=False,
            idempotent_hint=True,
            open_world_hint=False,
        ),
        request_model=ApplySymbologyFromLayerRequest,
    ),
    ToolSpec(
        fn=create_layer_file,
        annotations=ToolAnnotations(
            title="Create Layer File (.lyrx)",
            read_only_hint=False,
            destructive_hint=False,
            idempotent_hint=True,
            open_world_hint=False,
        ),
        request_model=CreateLayerFileRequest,
    ),
)
