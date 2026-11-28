"""Pydantic v2 request schemas for Attribute Query and Analysis tools."""

from __future__ import annotations
from typing import List, Optional, Union
from pydantic import Field

from ...models.base import BaseMCPModel
from ...models.enums import SpatialRelationship


class QueryFeaturesRequest(BaseMCPModel):
    """Parameters for querying table or feature class rows."""
    feature_class: str = Field(description="Path to feature class or table.")
    where_clause: Optional[str] = Field(default=None, description="SQL WHERE clause.")
    fields: Optional[List[str]] = Field(default=None, description="Fields to return.")
    limit: int = Field(default=50, ge=1, le=1000, description="Max rows to return (1-1000).")
    offset: int = Field(default=0, ge=0, description="Number of rows to skip.")
    include_geometry_wkt: bool = Field(default=False, description="Include geometry as Well-Known Text (WKT).")


class CalculateFieldRequest(BaseMCPModel):
    """Parameters for calculating values in a field."""
    in_table: str = Field(description="Path to table or feature class.")
    field: str = Field(description="Field to update.")
    expression: str = Field(description="Calculation expression.")
    expression_type: str = Field(default="PYTHON3", description="Expression engine.")
    code_block: Optional[str] = Field(default=None, description="Optional Python code block.")


class SelectFeaturesByAttributeRequest(BaseMCPModel):
    """Parameters for selecting features using an attribute query."""
    in_layer: str = Field(description="Input layer or feature class.")
    out_feature_class: str = Field(description="Destination feature class.")
    where_clause: str = Field(description="SQL WHERE clause.")


class SelectFeaturesByLocationRequest(BaseMCPModel):
    """Parameters for selecting features using a spatial relationship."""
    target_layer: str = Field(description="Features to select from.")
    selecting_features: str = Field(description="Selecting features.")
    out_feature_class: str = Field(description="Output feature class.")
    overlap_type: Union[SpatialRelationship, str] = Field(
        default=SpatialRelationship.INTERSECT,
        description="Spatial relationship type.",
    )
    search_distance: Optional[str] = Field(default=None, description="Search distance with units.")
    invert_spatial_relationship: bool = Field(default=False, description="Invert selection result.")


class GetSummaryStatisticsRequest(BaseMCPModel):
    """Parameters for calculating summary statistics."""
    in_table: str = Field(description="Input table or feature class path.")
    out_table: Optional[str] = Field(
        default=None,
        description="Optional output summary table path (uses high-speed 'memory/' workspace if omitted).",
    )
    statistics_fields: List[List[str]] = Field(
        description="Statistics fields list (e.g. [['POPULATION', 'SUM'], ['AREA', 'MEAN']])."
    )
    case_fields: Optional[List[str]] = Field(default=None, description="Optional group-by field names.")
