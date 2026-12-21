"""Pydantic v2 request and output schemas for Project and Map tools."""

from __future__ import annotations

from typing import Any, Dict, List, Optional
from pydantic import Field

from ...models.base import BaseMCPModel, BaseMCPOutputModel
from ...models.enums import RasterExportFormat


class InspectProjectRequest(BaseMCPModel):
    """Parameters for inspecting an ArcGIS Pro project."""

    project_path: str = Field(description="Path to .aprx project file.")


class ListMapLayersRequest(BaseMCPModel):
    """Parameters for listing layers in a project map."""

    project_path: str = Field(description="Path to .aprx project file.")
    map_name: Optional[str] = Field(default=None, description="Target map name (defaults to the first map).")


class GetLayerPropertiesRequest(BaseMCPModel):
    """Parameters for inspecting layer properties."""

    project_path: str = Field(description="Path to .aprx project file.")
    map_name: str = Field(description="Name of the map containing the layer.")
    layer_name: str = Field(description="Target layer name.")


class AddLayerToMapRequest(BaseMCPModel):
    """Parameters for adding a layer to a map."""

    project_path: str = Field(description="Path to .aprx project file.")
    map_name: str = Field(description="Target map name.")
    data_path: str = Field(description="Path to feature class, shapefile, or raster dataset.")
    save_copy_path: Optional[str] = Field(
        default=None,
        description="Optional path to save a copy instead of modifying the open .aprx.",
    )


class ExportMapRequest(BaseMCPModel):
    """Parameters for exporting a map layout."""

    project_path: str = Field(description="Path to .aprx project file.")
    map_name: str = Field(description="Name of the map whose Layout MapFrame is exported.")
    output_image_path: str = Field(description="Destination image or document file path.")
    width: int = Field(
        default=1920,
        description="Reserved; exports use Layout MapFrame dimensions and resolution_dpi.",
    )
    height: int = Field(
        default=1080,
        description="Reserved; exports use Layout MapFrame dimensions and resolution_dpi.",
    )
    resolution_dpi: int = Field(default=300, ge=1, description="Export resolution in DPI (e.g., 300 print, 96-150 web).")
    format_type: RasterExportFormat = Field(
        default=RasterExportFormat.PNG,
        description="Output file format ('PNG', 'JPEG', 'JPG', 'PDF', 'TIFF').",
    )


class SetBasemapRequest(BaseMCPModel):
    """Parameters for setting a project map basemap."""

    project_path: str = Field(description="Path to .aprx project file.")
    basemap_name: str = Field(description="Built-in gallery basemap name or custom XYZ provider name.")
    map_name: Optional[str] = Field(default=None, description="Target map name (defaults to first map).")
    custom_url: Optional[str] = Field(default=None, description="Optional custom XYZ tile URL template.")
    save_copy_path: Optional[str] = Field(default=None, description="Optional path to save a copy of the .aprx.")
    export_lyrx: bool = Field(
        default=False,
        description="Export companion Active_Basemap.lyrx only when explicitly requested.",
    )


class SetSpatialReferenceRequest(BaseMCPModel):
    """Parameters for setting a project map coordinate system."""

    project_path: str = Field(description="Path to .aprx project file.")
    epsg_code: int = Field(description="EPSG / factory code (e.g., 4326, 3857, 2100).")
    map_name: Optional[str] = Field(default=None, description="Target map name (defaults to first map).")
    save_copy_path: Optional[str] = Field(default=None, description="Optional path to save a copy of the .aprx.")


class InspectProjectOutput(BaseMCPOutputModel):
    """Structured output for `inspect_project`."""

    success: bool
    project_path: str
    default_geodatabase: Optional[str] = None
    default_toolbox: Optional[str] = None
    home_folder: Optional[str] = None
    maps: List[Dict[str, Any]] = Field(default_factory=list)
    layouts: List[Dict[str, Any]] = Field(default_factory=list)
    undoable: Optional[bool] = None


class ListMapLayersOutput(BaseMCPOutputModel):
    """Structured output for `list_map_layers`."""

    success: bool
    project_path: str
    map_name: str
    layers: List[Dict[str, Any]] = Field(default_factory=list)
    tables: List[Dict[str, Any]] = Field(default_factory=list)
    undoable: Optional[bool] = None
