"""Pydantic v2 request and output schemas for Data Management tools."""

from __future__ import annotations

from typing import Any, Dict, List, Literal, Optional
from pydantic import Field, field_validator

from ...models.base import BaseMCPModel, BaseMCPOutputModel
from ...models.enums import FieldType, GeometryType


class CreateFileGDBRequest(BaseMCPModel):
    """Parameters for creating a File Geodatabase (.gdb)."""

    out_folder_path: str = Field(description="Folder where the File Geodatabase will be created.")
    gdb_name: str = Field(description="Geodatabase name (with or without .gdb extension).")


class CreateFeatureClassRequest(BaseMCPModel):
    """Parameters for creating a feature class."""

    out_path: str = Field(description="Destination geodatabase (.gdb) or folder path.")
    out_name: str = Field(description="Name of the new feature class.")
    geometry_type: GeometryType = Field(
        default=GeometryType.POLYGON,
        description="Feature geometry type.",
    )
    spatial_reference_wkid: int = Field(
        default=4326,
        description="WKID / EPSG code (e.g., 4326 for WGS84, 3857 for Web Mercator, 2100 for GGRS87).",
    )
    has_m: Literal["ENABLED", "DISABLED"] = Field(
        default="DISABLED",
        description="Include M-values (linear referencing).",
    )
    has_z: Literal["ENABLED", "DISABLED"] = Field(
        default="DISABLED",
        description="Include Z-values (3D elevation).",
    )

    @field_validator("geometry_type", mode="before")
    @classmethod
    def validate_geometry_type(cls, v: Any) -> str:
        if isinstance(v, GeometryType):
            return v.value
        s = str(v).strip().upper()
        valid = [e.value for e in GeometryType]
        if s not in valid:
            raise ValueError(f"Invalid geometry_type '{v}'. Must be one of: {valid}")
        return s


class ListGDBContentsRequest(BaseMCPModel):
    """Parameters for inspecting File GDB contents."""

    gdb_path: str = Field(description="Path to the File Geodatabase (.gdb).")


class DescribeDatasetRequest(BaseMCPModel):
    """Parameters for describing a dataset."""

    dataset_path: str = Field(description="Path to shapefile, GDB feature class, table, or raster.")


class ExportDatasetRequest(BaseMCPModel):
    """Parameters for converting/exporting spatial datasets."""

    in_data: str = Field(description="Input feature class or table.")
    out_data: str = Field(description="Destination path (.shp, inside .gdb, or .geojson).")
    where_clause: Optional[str] = Field(default=None, description="Optional SQL WHERE clause filter.")


class AddFieldRequest(BaseMCPModel):
    """Parameters for adding a field/column to a feature class or table."""

    in_table: str = Field(description="Table or feature class path.")
    field_name: str = Field(description="Name of the new field.")
    field_type: FieldType = Field(
        default=FieldType.TEXT,
        description="ArcPy attribute field type.",
    )
    field_length: int = Field(default=255, ge=1, description="Character length for TEXT fields.")
    field_alias: Optional[str] = Field(default=None, description="Optional human-readable field alias.")
    field_is_nullable: bool = Field(default=True, description="Whether NULL values are permitted.")


class DeleteDatasetRequest(BaseMCPModel):
    """Parameters for deleting a dataset."""

    target_data: str = Field(description="Path to feature class, shapefile, table, or raster to delete.")


class ListGdbContentsOutput(BaseMCPOutputModel):
    """Structured output for `list_gdb_contents`."""

    success: bool
    gdb_path: str
    feature_datasets: List[Dict[str, Any]] = Field(default_factory=list)
    standalone_feature_classes: List[str] = Field(default_factory=list)
    tables: List[str] = Field(default_factory=list)
    rasters: List[str] = Field(default_factory=list)
    total_items: int


class DescribeDatasetOutput(BaseMCPOutputModel):
    """Structured output for `describe_dataset`."""

    success: bool
    path: str
    name: str
    data_type: str
    spatial_reference: Optional[Dict[str, Any]] = None
    extent: Optional[Dict[str, Any]] = None
    shape_type: Optional[str] = None
    fields: Optional[List[Dict[str, Any]]] = None
    record_count: Optional[int] = None
