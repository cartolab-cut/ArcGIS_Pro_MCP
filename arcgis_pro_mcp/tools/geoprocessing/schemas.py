"""Pydantic v2 request schemas for Geoprocessing tools."""

from __future__ import annotations
from typing import Any, Dict, List, Optional, Union
from pydantic import Field

from ...models.base import BaseMCPModel
from ...models.enums import DissolveOption, LineEndType, LineSide, SpatialRelationship


class RunGeoprocessingToolRequest(BaseMCPModel):
    """Parameters for running any ArcPy geoprocessing tool."""
    tool_name: str = Field(description="Geoprocessing tool name (e.g. 'Buffer_analysis').")
    arguments: Optional[Dict[str, Any]] = Field(default=None, description="Keyword arguments for the tool.")


class BufferAnalysisRequest(BaseMCPModel):
    """Parameters for buffer geoprocessing."""
    in_features: str = Field(description="Input features to be buffered.")
    out_feature_class: str = Field(description="Destination path for buffered features.")
    buffer_distance_or_field: str = Field(
        description="Distance with units (e.g., '500 Meters', '2 Kilometers') or numeric field name."
    )
    line_side: Union[LineSide, str] = Field(default=LineSide.FULL, description="'FULL', 'LEFT', 'RIGHT', 'OUTSIDE_ONLY'.")
    line_end_type: Union[LineEndType, str] = Field(default=LineEndType.ROUND, description="'ROUND' or 'FLAT'.")
    dissolve_option: Union[DissolveOption, str] = Field(default=DissolveOption.NONE, description="'NONE', 'ALL', 'LIST'.")


class ClipAnalysisRequest(BaseMCPModel):
    """Parameters for polygon or feature clipping."""
    in_features: str = Field(description="Features to be clipped.")
    clip_features: str = Field(description="Clipping boundary features.")
    out_feature_class: str = Field(description="Destination clipped feature class path.")
    cluster_tolerance: Optional[str] = Field(default=None, description="Tolerance distance with units.")


class IntersectAnalysisRequest(BaseMCPModel):
    """Parameters for geometric intersection."""
    in_features: List[str] = Field(description="List of feature classes to intersect.")
    out_feature_class: str = Field(description="Output intersected feature class.")
    join_attributes: str = Field(default="ALL", description="'ALL', 'NO_FID', 'ONLY_FID'.")
    cluster_tolerance: Optional[str] = Field(default=None, description="Tolerance distance.")
    output_type: str = Field(default="INPUT", description="'INPUT', 'LINE', 'POINT'.")


class SpatialJoinRequest(BaseMCPModel):
    """Parameters for spatial join."""
    target_features: str = Field(description="Target layer features.")
    join_features: str = Field(description="Join layer features.")
    out_feature_class: str = Field(description="Output joined feature class.")
    join_operation: str = Field(default="JOIN_ONE_TO_ONE", description="'JOIN_ONE_TO_ONE' or 'JOIN_ONE_TO_MANY'.")
    join_type: str = Field(default="KEEP_ALL", description="'KEEP_ALL' or 'KEEP_COMMON'.")
    match_option: Union[SpatialRelationship, str] = Field(
        default=SpatialRelationship.INTERSECT,
        description="Spatial match option (e.g. 'INTERSECT', 'WITHIN_A_DISTANCE', 'CONTAINS').",
    )
    search_radius: Optional[str] = Field(default=None, description="Distance with units for distance joins.")


class DissolveFeaturesRequest(BaseMCPModel):
    """Parameters for dissolving features by attribute."""
    in_features: str = Field(description="Input features.")
    out_feature_class: str = Field(description="Output dissolved feature class.")
    dissolve_fields: Optional[List[str]] = Field(default=None, description="Fields to aggregate on.")
    statistics_fields: Optional[List[List[str]]] = Field(default=None, description="Optional statistics aggregations.")
    multi_part: bool = Field(default=True, description="Create multipart features.")
