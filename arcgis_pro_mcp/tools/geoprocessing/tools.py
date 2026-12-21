"""MCP tool adapters and ToolSpecs for Geoprocessing operations."""

from __future__ import annotations

from typing import Any, Dict, List, Optional
from mcp.types import ToolAnnotations

from ...utils import arcpy_safe
from .._mcp_adapter import ToolSpec
from .schemas import (
    BufferAnalysisRequest,
    ClipAnalysisRequest,
    DissolveFeaturesRequest,
    IntersectAnalysisRequest,
    RunGeoprocessingToolRequest,
    SpatialJoinRequest,
)
from .service import GeoprocessingService


@arcpy_safe
def run_geoprocessing_tool(
    tool_name: str,
    arguments: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Dynamically execute any licensed ArcPy geoprocessing tool by name (e.g., `Buffer_analysis`)."""
    req = RunGeoprocessingToolRequest(
        tool_name=tool_name,
        arguments=arguments,
    )
    return GeoprocessingService.run_geoprocessing_tool(
        tool_name=req.tool_name,
        arguments=req.arguments,
    )


@arcpy_safe
def buffer_analysis(
    in_features: str,
    out_feature_class: str,
    buffer_distance_or_field: str,
    line_side: str = "FULL",
    line_end_type: str = "ROUND",
    dissolve_option: str = "NONE",
) -> Dict[str, Any]:
    """Create buffer polygons around input features (automatically uses geodesic buffers for geographic CRS)."""
    req = BufferAnalysisRequest(
        in_features=in_features,
        out_feature_class=out_feature_class,
        buffer_distance_or_field=buffer_distance_or_field,
        line_side=line_side,
        line_end_type=line_end_type,
        dissolve_option=dissolve_option,
    )
    return GeoprocessingService.buffer_analysis(
        in_features=req.in_features,
        out_feature_class=req.out_feature_class,
        buffer_distance_or_field=req.buffer_distance_or_field,
        line_side=req.line_side,
        line_end_type=req.line_end_type,
        dissolve_option=req.dissolve_option,
    )


@arcpy_safe
def clip_analysis(
    in_features: str,
    clip_features: str,
    out_feature_class: str,
    cluster_tolerance: Optional[str] = None,
) -> Dict[str, Any]:
    """Clip input features to the boundary of polygon clip features."""
    req = ClipAnalysisRequest(
        in_features=in_features,
        clip_features=clip_features,
        out_feature_class=out_feature_class,
        cluster_tolerance=cluster_tolerance,
    )
    return GeoprocessingService.clip_analysis(
        in_features=req.in_features,
        clip_features=req.clip_features,
        out_feature_class=req.out_feature_class,
        cluster_tolerance=req.cluster_tolerance,
    )


@arcpy_safe
def intersect_analysis(
    in_features: List[str],
    out_feature_class: str,
    join_attributes: str = "ALL",
    cluster_tolerance: Optional[str] = None,
    output_type: str = "INPUT",
) -> Dict[str, Any]:
    """Compute the geometric intersection of multiple input feature classes."""
    req = IntersectAnalysisRequest(
        in_features=in_features,
        out_feature_class=out_feature_class,
        join_attributes=join_attributes,
        cluster_tolerance=cluster_tolerance,
        output_type=output_type,
    )
    return GeoprocessingService.intersect_analysis(
        in_features=req.in_features,
        out_feature_class=req.out_feature_class,
        join_attributes=req.join_attributes,
        cluster_tolerance=req.cluster_tolerance,
        output_type=req.output_type,
    )


@arcpy_safe
def spatial_join(
    target_features: str,
    join_features: str,
    out_feature_class: str,
    join_operation: str = "JOIN_ONE_TO_ONE",
    join_type: str = "KEEP_ALL",
    match_option: str = "INTERSECT",
    search_radius: Optional[str] = None,
) -> Dict[str, Any]:
    """Join attributes from join features to target features based on a spatial relationship."""
    req = SpatialJoinRequest(
        target_features=target_features,
        join_features=join_features,
        out_feature_class=out_feature_class,
        join_operation=join_operation,
        join_type=join_type,
        match_option=match_option,
        search_radius=search_radius,
    )
    return GeoprocessingService.spatial_join(
        target_features=req.target_features,
        join_features=req.join_features,
        out_feature_class=req.out_feature_class,
        join_operation=req.join_operation,
        join_type=req.join_type,
        match_option=req.match_option,
        search_radius=req.search_radius,
    )


@arcpy_safe
def dissolve_features(
    in_features: str,
    out_feature_class: str,
    dissolve_fields: Optional[List[str]] = None,
    statistics_fields: Optional[List[List[str]]] = None,
    multi_part: bool = True,
) -> Dict[str, Any]:
    """Aggregate features sharing attribute values and optionally compute summary statistics."""
    req = DissolveFeaturesRequest(
        in_features=in_features,
        out_feature_class=out_feature_class,
        dissolve_fields=dissolve_fields,
        statistics_fields=statistics_fields,
        multi_part=multi_part,
    )
    return GeoprocessingService.dissolve_features(
        in_features=req.in_features,
        out_feature_class=req.out_feature_class,
        dissolve_fields=req.dissolve_fields,
        statistics_fields=req.statistics_fields,
        multi_part=req.multi_part,
    )


TOOL_SPECS = (
    ToolSpec(
        fn=run_geoprocessing_tool,
        annotations=ToolAnnotations(
            title="Run Geoprocessing Tool",
            read_only_hint=False,
            destructive_hint=True,
            idempotent_hint=False,
            open_world_hint=True,
        ),
        request_model=RunGeoprocessingToolRequest,
    ),
    ToolSpec(
        fn=buffer_analysis,
        annotations=ToolAnnotations(
            title="Buffer Analysis",
            read_only_hint=False,
            destructive_hint=False,
            idempotent_hint=True,
            open_world_hint=False,
        ),
        request_model=BufferAnalysisRequest,
    ),
    ToolSpec(
        fn=clip_analysis,
        annotations=ToolAnnotations(
            title="Clip Analysis",
            read_only_hint=False,
            destructive_hint=False,
            idempotent_hint=True,
            open_world_hint=False,
        ),
        request_model=ClipAnalysisRequest,
    ),
    ToolSpec(
        fn=intersect_analysis,
        annotations=ToolAnnotations(
            title="Intersect Analysis",
            read_only_hint=False,
            destructive_hint=False,
            idempotent_hint=True,
            open_world_hint=False,
        ),
        request_model=IntersectAnalysisRequest,
    ),
    ToolSpec(
        fn=spatial_join,
        annotations=ToolAnnotations(
            title="Spatial Join",
            read_only_hint=False,
            destructive_hint=False,
            idempotent_hint=True,
            open_world_hint=False,
        ),
        request_model=SpatialJoinRequest,
    ),
    ToolSpec(
        fn=dissolve_features,
        annotations=ToolAnnotations(
            title="Dissolve Features",
            read_only_hint=False,
            destructive_hint=False,
            idempotent_hint=True,
            open_world_hint=False,
        ),
        request_model=DissolveFeaturesRequest,
    ),
)
