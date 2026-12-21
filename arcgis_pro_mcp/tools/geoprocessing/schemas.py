"""Pydantic v2 request schemas for Geoprocessing tools."""

from __future__ import annotations

from typing import Any, Dict, List, Literal, Optional
from pydantic import Field

from ...models.base import BaseMCPModel
from ...models.enums import DissolveOption, LineEndType, LineSide, SpatialRelationship


class RunGeoprocessingToolRequest(BaseMCPModel):
    """Parameters for running any ArcPy geoprocessing tool."""

    tool_name: str = Field(description="Geoprocessing tool name (e.g., 'Buffer_analysis', 'RepairGeometry_management').")
    arguments: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Keyword arguments passed to the ArcPy geoprocessing tool.",
    )


class BufferAnalysisRequest(BaseMCPModel):
    """Parameters for buffer geoprocessing."""

    in_features: str = Field(description="Input features to buffer.")
    out_feature_class: str = Field(description="Destination path for buffered features.")
    buffer_distance_or_field: str = Field(
        description="Distance with units (e.g., '500 Meters', '2 Kilometers') or numeric field name."
    )
    line_side: LineSide = Field(default=LineSide.FULL, description="Side of line/polygon to buffer.")
    line_end_type: LineEndType = Field(default=LineEndType.ROUND, description="Shape of line buffer ends.")
    dissolve_option: DissolveOption = Field(default=DissolveOption.NONE, description="Buffer overlap dissolve mode.")


class ClipAnalysisRequest(BaseMCPModel):
    """Parameters for polygon or feature clipping."""

    in_features: str = Field(description="Features to clip.")
    clip_features: str = Field(description="Clipping boundary polygon features.")
    out_feature_class: str = Field(description="Destination clipped feature class path.")
    cluster_tolerance: Optional[str] = Field(
        default=None,
        description="Optional XY cluster tolerance distance with units.",
    )


class IntersectAnalysisRequest(BaseMCPModel):
    """Parameters for geometric intersection."""

    in_features: List[str] = Field(description="List of feature classes to intersect.")
    out_feature_class: str = Field(description="Output intersected feature class path.")
    join_attributes: Literal["ALL", "NO_FID", "ONLY_FID"] = Field(
        default="ALL",
        description="Attributes to transfer to the output.",
    )
    cluster_tolerance: Optional[str] = Field(default=None, description="Optional XY cluster tolerance distance.")
    output_type: Literal["INPUT", "LINE", "POINT"] = Field(
        default="INPUT",
        description="Output geometry type.",
    )


class SpatialJoinRequest(BaseMCPModel):
    """Parameters for spatial join."""

    target_features: str = Field(description="Target features receiving joined attributes.")
    join_features: str = Field(description="Join features supplying attributes.")
    out_feature_class: str = Field(description="Output joined feature class path.")
    join_operation: Literal["JOIN_ONE_TO_ONE", "JOIN_ONE_TO_MANY"] = Field(
        default="JOIN_ONE_TO_ONE",
        description="Output cardinality for multiple matches.",
    )
    join_type: Literal["KEEP_ALL", "KEEP_COMMON"] = Field(
        default="KEEP_ALL",
        description="Whether to keep unmatched target features.",
    )
    match_option: SpatialRelationship = Field(
        default=SpatialRelationship.INTERSECT,
        description="Spatial relationship rule used to match features.",
    )
    search_radius: Optional[str] = Field(
        default=None,
        description="Search distance with units for distance-based joins.",
    )


class DissolveFeaturesRequest(BaseMCPModel):
    """Parameters for dissolving features by attribute."""

    in_features: str = Field(description="Input features to aggregate.")
    out_feature_class: str = Field(description="Output dissolved feature class path.")
    dissolve_fields: Optional[List[str]] = Field(
        default=None,
        description="Field names on which to group and dissolve features.",
    )
    statistics_fields: Optional[List[List[str]]] = Field(
        default=None,
        description="Optional [field_name, stat_type] summary aggregations.",
    )
    multi_part: bool = Field(default=True, description="Allow multipart features in the output.")
