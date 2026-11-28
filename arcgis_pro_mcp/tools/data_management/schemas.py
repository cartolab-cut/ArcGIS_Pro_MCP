"""Pydantic v2 request schemas for Data Management tools."""

from __future__ import annotations
from typing import Any, Optional, Union
from pydantic import Field, field_validator

from ...models.base import BaseMCPModel
from ...models.enums import FieldType, GeometryType


class CreateFileGDBRequest(BaseMCPModel):
    """Parameters for creating a File Geodatabase (.gdb)."""
    out_folder_path: str = Field(description="Folder where the geodatabase will be created.")
    gdb_name: str = Field(description="Name of the geodatabase (with or without .gdb extension).")


class CreateFeatureClassRequest(BaseMCPModel):
    """Parameters for creating a feature class."""
    out_path: str = Field(description="Destination geodatabase or folder path.")
    out_name: str = Field(description="Name of the new feature class.")
    geometry_type: Union[GeometryType, str] = Field(
        default=GeometryType.POLYGON,
        description="Geometry type: POINT, MULTIPOINT, POLYLINE, POLYGON, MULTIPATCH.",
    )
    spatial_reference_wkid: int = Field(
        default=4326,
        description="WKID code (e.g. 4326 for WGS84, 3857 for Web Mercator, 2100 for GGRS87).",
    )
    has_m: str = Field(default="DISABLED", description="'ENABLED' or 'DISABLED'.")
    has_z: str = Field(default="DISABLED", description="'ENABLED' or 'DISABLED'.")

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
    """Parameters for converting/exporting datasets."""
    in_data: str = Field(description="Input feature class or table.")
    out_data: str = Field(description="Destination path (e.g. .shp, inside .gdb, .geojson).")
    where_clause: Optional[str] = Field(default=None, description="Optional SQL WHERE clause filter.")


class AddFieldRequest(BaseMCPModel):
    """Parameters for adding a field/column to a feature class or table."""
    in_table: str = Field(description="Table or feature class path.")
    field_name: str = Field(description="Name of the field to add.")
    field_type: Union[FieldType, str] = Field(
        default=FieldType.TEXT,
        description="Field type: TEXT, FLOAT, DOUBLE, SHORT, LONG, DATE, BLOB.",
    )
    field_length: int = Field(default=255, description="Character length for TEXT fields.")
    field_alias: Optional[str] = Field(default=None, description="Human-readable alias name.")
    field_is_nullable: bool = Field(default=True, description="Whether NULL values are permitted.")


class DeleteDatasetRequest(BaseMCPModel):
    """Parameters for deleting a dataset."""
    dataset_path: str = Field(description="Path to feature class, shapefile, table, or raster to delete.")
