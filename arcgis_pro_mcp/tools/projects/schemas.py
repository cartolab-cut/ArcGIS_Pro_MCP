"""Pydantic v2 request schemas for Project and Map tools."""

from __future__ import annotations
from typing import Optional, Union
from pydantic import Field

from ...models.base import BaseMCPModel
from ...models.enums import RasterExportFormat


class InspectProjectRequest(BaseMCPModel):
    """Parameters for inspecting an ArcGIS Pro project."""
    project_path: str = Field(description="Path to .aprx project file.")


class ListMapLayersRequest(BaseMCPModel):
    """Parameters for listing layers in a project map."""
    project_path: str = Field(description="Path to .aprx project file.")
    map_name: Optional[str] = Field(default=None, description="Map name in project.")


class GetLayerPropertiesRequest(BaseMCPModel):
    """Parameters for inspecting layer properties."""
    project_path: str = Field(description="Path to .aprx project file.")
    map_name: str = Field(description="Map name.")
    layer_name: str = Field(description="Layer name.")


class AddLayerToMapRequest(BaseMCPModel):
    """Parameters for adding a layer to a map."""
    project_path: str = Field(description="Path to .aprx project file.")
    map_name: str = Field(description="Map name.")
    data_path: str = Field(description="Path to feature class, shapefile, or raster.")
    save_copy_path: Optional[str] = Field(default=None, description="Optional path to save modified .aprx.")


class ExportMapRequest(BaseMCPModel):
    """Parameters for exporting a map layout."""
    project_path: str = Field(description="Path to .aprx project file.")
    map_name: str = Field(description="Name of the map.")
    output_image_path: str = Field(description="Destination file path.")
    width: int = Field(default=1920, description="Image width in pixels.")
    height: int = Field(default=1080, description="Image height in pixels.")
    resolution_dpi: int = Field(default=300, description="Resolution DPI.")
    format_type: Union[RasterExportFormat, str] = Field(
        default=RasterExportFormat.PNG,
        description="Format (PNG, JPEG, PDF, TIFF).",
    )


class SetBasemapRequest(BaseMCPModel):
    """Parameters for setting a project map basemap."""
    project_path: str = Field(description="Path to .aprx project file.")
    basemap_name: str = Field(description="Gallery basemap name or custom XYZ provider.")
    map_name: Optional[str] = Field(default=None, description="Map name in project.")
    custom_url: Optional[str] = Field(default=None, description="Optional custom tile URL template.")
    save_copy_path: Optional[str] = Field(default=None, description="Optional path to save copy.")
    export_lyrx: bool = Field(default=False, description="Export companion Active_Basemap.lyrx only when requested.")


class SetSpatialReferenceRequest(BaseMCPModel):
    """Parameters for setting a project map coordinate system."""
    project_path: str = Field(description="Path to .aprx project file.")
    epsg_code: int = Field(description="EPSG / factory code (e.g. 4326, 3857, 2100).")
    map_name: Optional[str] = Field(default=None, description="Map name in project.")
    save_copy_path: Optional[str] = Field(default=None, description="Optional path to save copy.")
