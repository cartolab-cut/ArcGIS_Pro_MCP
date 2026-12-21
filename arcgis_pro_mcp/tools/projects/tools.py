"""MCP tool adapters and ToolSpecs for Project and Map management."""

from __future__ import annotations

from typing import Any, Dict, Optional
from mcp.types import ToolAnnotations

from ...utils import arcpy_safe
from .._mcp_adapter import ToolSpec
from .schemas import (
    AddLayerToMapRequest,
    ExportMapRequest,
    GetLayerPropertiesRequest,
    InspectProjectOutput,
    InspectProjectRequest,
    ListMapLayersOutput,
    ListMapLayersRequest,
    SetBasemapRequest,
    SetSpatialReferenceRequest,
)
from .service import ProjectService


@arcpy_safe
def inspect_project(project_path: str) -> Dict[str, Any]:
    """Inspect an ArcGIS Pro project (.aprx) and return its maps, layouts, and default databases."""
    req = InspectProjectRequest(project_path=project_path)
    return ProjectService.inspect_project(req.project_path)


@arcpy_safe
def list_map_layers(
    project_path: str,
    map_name: Optional[str] = None,
) -> Dict[str, Any]:
    """List layers, tables, visibility, data sources, and definition queries in a project map."""
    req = ListMapLayersRequest(project_path=project_path, map_name=map_name)
    return ProjectService.list_map_layers(
        project_path=req.project_path,
        map_name=req.map_name,
    )


@arcpy_safe
def get_layer_properties(
    project_path: str,
    map_name: str,
    layer_name: str,
) -> Dict[str, Any]:
    """Return field schema, extent, spatial reference, and feature count for a layer in a map."""
    req = GetLayerPropertiesRequest(
        project_path=project_path,
        map_name=map_name,
        layer_name=layer_name,
    )
    return ProjectService.get_layer_properties(
        project_path=req.project_path,
        map_name=req.map_name,
        layer_name=req.layer_name,
    )


@arcpy_safe
def export_map(
    project_path: str,
    map_name: str,
    output_image_path: str,
    width: int = 1920,
    height: int = 1080,
    resolution_dpi: int = 300,
    format_type: str = "PNG",
) -> Dict[str, Any]:
    """Export a project map via its Layout MapFrame to PNG, JPEG, PDF, or TIFF."""
    req = ExportMapRequest(
        project_path=project_path,
        map_name=map_name,
        output_image_path=output_image_path,
        width=width,
        height=height,
        resolution_dpi=resolution_dpi,
        format_type=format_type,
    )
    return ProjectService.export_map(
        project_path=req.project_path,
        map_name=req.map_name,
        output_image_path=req.output_image_path,
        width=req.width,
        height=req.height,
        resolution_dpi=req.resolution_dpi,
        format_type=req.format_type,
    )


@arcpy_safe
def add_layer_to_map(
    project_path: str,
    map_name: str,
    data_path: str,
    save_copy_path: Optional[str] = None,
) -> Dict[str, Any]:
    """Add a feature class, shapefile, or raster dataset to an ArcGIS Pro map."""
    req = AddLayerToMapRequest(
        project_path=project_path,
        map_name=map_name,
        data_path=data_path,
        save_copy_path=save_copy_path,
    )
    return ProjectService.add_layer_to_map(
        project_path=req.project_path,
        map_name=req.map_name,
        data_path=req.data_path,
        save_copy_path=req.save_copy_path,
    )


@arcpy_safe
def set_basemap(
    project_path: str,
    basemap_name: str,
    map_name: Optional[str] = None,
    custom_url: Optional[str] = None,
    save_copy_path: Optional[str] = None,
    export_lyrx: bool = False,
) -> Dict[str, Any]:
    """Set a project map basemap using a built-in Esri gallery basemap or custom XYZ tile URL."""
    req = SetBasemapRequest(
        project_path=project_path,
        basemap_name=basemap_name,
        map_name=map_name,
        custom_url=custom_url,
        save_copy_path=save_copy_path,
        export_lyrx=export_lyrx,
    )
    return ProjectService.set_basemap(
        project_path=req.project_path,
        basemap_name=req.basemap_name,
        map_name=req.map_name,
        custom_url=req.custom_url,
        save_copy_path=req.save_copy_path,
        export_lyrx=req.export_lyrx,
    )


@arcpy_safe
def set_map_spatial_reference(
    project_path: str,
    epsg_code: int,
    map_name: Optional[str] = None,
    save_copy_path: Optional[str] = None,
) -> Dict[str, Any]:
    """Set the coordinate system (EPSG/WKID) of an ArcGIS Pro project map."""
    req = SetSpatialReferenceRequest(
        project_path=project_path,
        epsg_code=epsg_code,
        map_name=map_name,
        save_copy_path=save_copy_path,
    )
    return ProjectService.set_map_spatial_reference(
        project_path=req.project_path,
        epsg_code=req.epsg_code,
        map_name=req.map_name,
        save_copy_path=req.save_copy_path,
    )


TOOL_SPECS = (
    ToolSpec(
        fn=inspect_project,
        annotations=ToolAnnotations(
            title="Inspect ArcGIS Pro Project",
            read_only_hint=True,
            destructive_hint=False,
            idempotent_hint=True,
            open_world_hint=False,
        ),
        request_model=InspectProjectRequest,
        output_model=InspectProjectOutput,
    ),
    ToolSpec(
        fn=list_map_layers,
        annotations=ToolAnnotations(
            title="List Map Layers",
            read_only_hint=True,
            destructive_hint=False,
            idempotent_hint=True,
            open_world_hint=False,
        ),
        request_model=ListMapLayersRequest,
        output_model=ListMapLayersOutput,
    ),
    ToolSpec(
        fn=get_layer_properties,
        annotations=ToolAnnotations(
            title="Get Layer Properties",
            read_only_hint=True,
            destructive_hint=False,
            idempotent_hint=True,
            open_world_hint=False,
        ),
        request_model=GetLayerPropertiesRequest,
    ),
    ToolSpec(
        fn=export_map,
        annotations=ToolAnnotations(
            title="Export Map",
            read_only_hint=False,
            destructive_hint=False,
            idempotent_hint=True,
            open_world_hint=False,
        ),
        request_model=ExportMapRequest,
    ),
    ToolSpec(
        fn=add_layer_to_map,
        annotations=ToolAnnotations(
            title="Add Layer to Map",
            read_only_hint=False,
            destructive_hint=False,
            idempotent_hint=True,
            open_world_hint=False,
        ),
        request_model=AddLayerToMapRequest,
    ),
    ToolSpec(
        fn=set_basemap,
        annotations=ToolAnnotations(
            title="Set Basemap",
            read_only_hint=False,
            destructive_hint=False,
            idempotent_hint=True,
            open_world_hint=True,
        ),
        request_model=SetBasemapRequest,
    ),
    ToolSpec(
        fn=set_map_spatial_reference,
        annotations=ToolAnnotations(
            title="Set Map Spatial Reference",
            read_only_hint=False,
            destructive_hint=False,
            idempotent_hint=True,
            open_world_hint=False,
        ),
        request_model=SetSpatialReferenceRequest,
    ),
)
