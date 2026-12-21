"""MCP tool adapters and ToolSpecs for Attribute Query and Spatial Analysis."""

from __future__ import annotations

from typing import Any, Dict, List, Optional
from mcp.types import ToolAnnotations

from ...utils import arcpy_safe
from .._mcp_adapter import ToolSpec
from .schemas import (
    CalculateFieldRequest,
    GetSummaryStatisticsRequest,
    QueryFeaturesOutput,
    QueryFeaturesRequest,
    SelectFeaturesByAttributeRequest,
    SelectFeaturesByLocationRequest,
)
from .service import AnalysisService


@arcpy_safe
def query_features(
    feature_class: str,
    where_clause: Optional[str] = None,
    fields: Optional[List[str]] = None,
    limit: int = 50,
    offset: int = 0,
    include_geometry_wkt: bool = False,
) -> Dict[str, Any]:
    """Query rows from a feature class or table using an optional SQL WHERE clause and pagination."""
    req = QueryFeaturesRequest(
        feature_class=feature_class,
        where_clause=where_clause,
        fields=fields,
        limit=limit,
        offset=offset,
        include_geometry_wkt=include_geometry_wkt,
    )
    return AnalysisService.query_features(
        feature_class=req.feature_class,
        where_clause=req.where_clause,
        fields=req.fields,
        limit=req.limit,
        offset=req.offset,
        include_geometry_wkt=req.include_geometry_wkt,
    )


@arcpy_safe
def calculate_field(
    in_table: str,
    field: str,
    expression: str,
    expression_type: str = "PYTHON3",
    code_block: Optional[str] = None,
) -> Dict[str, Any]:
    """Calculate or update attribute values for a field in a table or feature class."""
    req = CalculateFieldRequest(
        in_table=in_table,
        field=field,
        expression=expression,
        expression_type=expression_type,
        code_block=code_block,
    )
    return AnalysisService.calculate_field(
        in_table=req.in_table,
        field=req.field,
        expression=req.expression,
        expression_type=req.expression_type,
        code_block=req.code_block,
    )


@arcpy_safe
def select_features_by_attribute(
    in_layer: str,
    out_feature_class: str,
    where_clause: str,
) -> Dict[str, Any]:
    """Select features matching an SQL WHERE clause and export them to a new feature class."""
    req = SelectFeaturesByAttributeRequest(
        in_layer=in_layer,
        out_feature_class=out_feature_class,
        where_clause=where_clause,
    )
    return AnalysisService.select_features_by_attribute(
        in_layer=req.in_layer,
        out_feature_class=req.out_feature_class,
        where_clause=req.where_clause,
    )


@arcpy_safe
def select_features_by_location(
    target_layer: str,
    selecting_features: str,
    out_feature_class: str,
    overlap_type: str = "INTERSECT",
    search_distance: Optional[str] = None,
    invert_spatial_relationship: bool = False,
) -> Dict[str, Any]:
    """Select features by spatial relationship to another dataset and export the selection."""
    req = SelectFeaturesByLocationRequest(
        target_layer=target_layer,
        selecting_features=selecting_features,
        out_feature_class=out_feature_class,
        overlap_type=overlap_type,
        search_distance=search_distance,
        invert_spatial_relationship=invert_spatial_relationship,
    )
    return AnalysisService.select_features_by_location(
        target_layer=req.target_layer,
        selecting_features=req.selecting_features,
        out_feature_class=req.out_feature_class,
        overlap_type=req.overlap_type,
        search_distance=req.search_distance,
        invert_spatial_relationship=req.invert_spatial_relationship,
    )


@arcpy_safe
def get_summary_statistics(
    in_table: str,
    statistics_fields: List[List[str]],
    case_fields: Optional[List[str]] = None,
    out_table: Optional[str] = None,
) -> Dict[str, Any]:
    """Calculate summary statistics (SUM, MEAN, MIN, MAX, STD, COUNT) for table or feature fields."""
    req = GetSummaryStatisticsRequest(
        in_table=in_table,
        statistics_fields=statistics_fields,
        case_fields=case_fields,
        out_table=out_table,
    )
    return AnalysisService.get_summary_statistics(
        in_table=req.in_table,
        statistics_fields=req.statistics_fields,
        case_fields=req.case_fields,
        out_table=req.out_table,
    )


TOOL_SPECS = (
    ToolSpec(
        fn=query_features,
        annotations=ToolAnnotations(
            title="Query Features",
            read_only_hint=True,
            destructive_hint=False,
            idempotent_hint=True,
            open_world_hint=False,
        ),
        request_model=QueryFeaturesRequest,
        output_model=QueryFeaturesOutput,
    ),
    ToolSpec(
        fn=calculate_field,
        annotations=ToolAnnotations(
            title="Calculate Field",
            read_only_hint=False,
            destructive_hint=False,
            idempotent_hint=False,
            open_world_hint=False,
        ),
        request_model=CalculateFieldRequest,
    ),
    ToolSpec(
        fn=select_features_by_attribute,
        annotations=ToolAnnotations(
            title="Select Features by Attribute",
            read_only_hint=False,
            destructive_hint=False,
            idempotent_hint=True,
            open_world_hint=False,
        ),
        request_model=SelectFeaturesByAttributeRequest,
    ),
    ToolSpec(
        fn=select_features_by_location,
        annotations=ToolAnnotations(
            title="Select Features by Location",
            read_only_hint=False,
            destructive_hint=False,
            idempotent_hint=True,
            open_world_hint=False,
        ),
        request_model=SelectFeaturesByLocationRequest,
    ),
    ToolSpec(
        fn=get_summary_statistics,
        annotations=ToolAnnotations(
            title="Get Summary Statistics",
            read_only_hint=True,
            destructive_hint=False,
            idempotent_hint=True,
            open_world_hint=False,
        ),
        request_model=GetSummaryStatisticsRequest,
    ),
)
