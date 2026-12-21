"""Pydantic v2 request and output schemas for Attribute Query and Analysis tools."""

from __future__ import annotations

from typing import Any, Dict, List, Literal, Optional
from pydantic import Field

from ...models.base import BaseMCPModel, BaseMCPOutputModel
from ...models.enums import SpatialRelationship


class QueryFeaturesRequest(BaseMCPModel):
    """Parameters for querying table or feature class rows."""

    feature_class: str = Field(description="Path to feature class or table.")
    where_clause: Optional[str] = Field(
        default=None,
        description="SQL WHERE clause (e.g., \"POPULATION > 50000\" or \"STATUS = 'Active'\").",
    )
    fields: Optional[List[str]] = Field(
        default=None,
        description="Field names to return (unknown or geometry fields are silently skipped; defaults to all non-geometry fields).",
    )
    limit: int = Field(default=50, ge=1, le=1000, description="Max rows to return (1-1000).")
    offset: int = Field(default=0, ge=0, description="Number of initial rows to skip for pagination.")
    include_geometry_wkt: bool = Field(
        default=False,
        description="When True, include a `geometry_wkt` key inside each item of `records`.",
    )


class CalculateFieldRequest(BaseMCPModel):
    """Parameters for calculating values in a field."""

    in_table: str = Field(description="Path to table or feature class.")
    field: str = Field(description="Name of field to update.")
    expression: str = Field(
        description="Calculation expression (e.g., '!POPULATION! / !AREA_SQKM!' or 'auto_code(!NAME!)')."
    )
    expression_type: Literal["PYTHON3", "ARCADE", "SQL"] = Field(
        default="PYTHON3",
        description="Expression engine ('PYTHON3', 'ARCADE', or 'SQL').",
    )
    code_block: Optional[str] = Field(
        default=None,
        description="Optional multi-line Python helper function block.",
    )


class SelectFeaturesByAttributeRequest(BaseMCPModel):
    """Parameters for selecting features using an attribute query."""

    in_layer: str = Field(description="Input layer or feature class.")
    out_feature_class: str = Field(description="Destination feature class path.")
    where_clause: str = Field(description="SQL WHERE clause.")


class SelectFeaturesByLocationRequest(BaseMCPModel):
    """Parameters for selecting features using a spatial relationship."""

    target_layer: str = Field(description="Features to select from.")
    selecting_features: str = Field(description="Features used to evaluate the spatial relationship.")
    out_feature_class: str = Field(description="Destination feature class path.")
    overlap_type: SpatialRelationship = Field(
        default=SpatialRelationship.INTERSECT,
        description="Spatial relationship type.",
    )
    search_distance: Optional[str] = Field(
        default=None,
        description="Distance string with units (e.g., '500 Meters') for 'WITHIN_A_DISTANCE'.",
    )
    invert_spatial_relationship: bool = Field(
        default=False,
        description="If True, select features that do NOT satisfy the relationship.",
    )


class GetSummaryStatisticsRequest(BaseMCPModel):
    """Parameters for calculating summary statistics."""

    in_table: str = Field(description="Input table or feature class path.")
    statistics_fields: List[List[str]] = Field(
        description="List of [field_name, stat_type] pairs (e.g., [['POPULATION', 'SUM'], ['AREA', 'MEAN']])."
    )
    case_fields: Optional[List[str]] = Field(
        default=None,
        description="Optional group-by field names.",
    )
    out_table: Optional[str] = Field(
        default=None,
        description="Optional output table path (uses fast 'memory/' workspace if omitted).",
    )


class QueryFeaturesOutput(BaseMCPOutputModel):
    """Structured output for `query_features`."""

    success: bool
    feature_class: str
    where_clause: str
    returned_count: int
    total_matched_in_scan: int
    offset: int
    fields: List[str]
    records: List[Dict[str, Any]]
