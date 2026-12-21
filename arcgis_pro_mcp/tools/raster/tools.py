"""MCP tool adapters and ToolSpecs for Raster and Terrain Surface Analysis."""

from __future__ import annotations

from typing import Any, Dict
from mcp.types import ToolAnnotations

from ...utils import arcpy_safe
from .._mcp_adapter import ToolSpec
from .schemas import (
    CalculateAspectRequest,
    CalculateSlopeRequest,
    CreateContoursRequest,
    CreateHillshadeRequest,
    DescribeRasterOutput,
    DescribeRasterRequest,
    ExtractRasterByMaskRequest,
)
from .service import RasterService


@arcpy_safe
def describe_raster(raster_path: str) -> Dict[str, Any]:
    """Retrieve metadata, band count, cell size, pixel type, extent, and statistics for a raster."""
    req = DescribeRasterRequest(raster_path=raster_path)
    return RasterService.describe_raster(req.raster_path)


@arcpy_safe
def create_hillshade(
    in_elevation_raster: str,
    out_raster: str,
    azimuth: float = 315.0,
    altitude: float = 45.0,
    model_shadows: str = "NO_SHADOWS",
    z_factor: float = 1.0,
) -> Dict[str, Any]:
    """Generate a shaded relief (hillshade) raster from a DEM (automatically checks out Spatial/3D Analyst)."""
    req = CreateHillshadeRequest(
        in_elevation_raster=in_elevation_raster,
        out_raster=out_raster,
        azimuth=azimuth,
        altitude=altitude,
        model_shadows=model_shadows,
        z_factor=z_factor,
    )
    return RasterService.create_hillshade(
        in_elevation_raster=req.in_elevation_raster,
        out_raster=req.out_raster,
        azimuth=req.azimuth,
        altitude=req.altitude,
        model_shadows=req.model_shadows,
        z_factor=req.z_factor,
    )


@arcpy_safe
def calculate_slope(
    in_elevation_raster: str,
    out_raster: str,
    output_measurement: str = "DEGREE",
    z_factor: float = 1.0,
) -> Dict[str, Any]:
    """Calculate terrain slope from an elevation raster (automatically checks out Spatial/3D Analyst)."""
    req = CalculateSlopeRequest(
        in_elevation_raster=in_elevation_raster,
        out_raster=out_raster,
        output_measurement=output_measurement,
        z_factor=z_factor,
    )
    return RasterService.calculate_slope(
        in_elevation_raster=req.in_elevation_raster,
        out_raster=req.out_raster,
        output_measurement=req.output_measurement,
        z_factor=req.z_factor,
    )


@arcpy_safe
def calculate_aspect(
    in_elevation_raster: str,
    out_raster: str,
    method: str = "PLANAR",
) -> Dict[str, Any]:
    """Calculate terrain aspect (downhill slope compass direction) from a DEM (uses Spatial/3D Analyst)."""
    req = CalculateAspectRequest(
        in_elevation_raster=in_elevation_raster,
        out_raster=out_raster,
        method=method,
    )
    return RasterService.calculate_aspect(
        in_elevation_raster=req.in_elevation_raster,
        out_raster=req.out_raster,
        method=req.method,
    )


@arcpy_safe
def create_contours(
    in_elevation_raster: str,
    out_feature_class: str,
    contour_interval: float = 10.0,
    base_contour: float = 0.0,
    z_factor: float = 1.0,
) -> Dict[str, Any]:
    """Generate elevation contour polylines from a DEM raster (uses Spatial/3D Analyst)."""
    req = CreateContoursRequest(
        in_elevation_raster=in_elevation_raster,
        out_feature_class=out_feature_class,
        contour_interval=contour_interval,
        base_contour=base_contour,
        z_factor=z_factor,
    )
    return RasterService.create_contours(
        in_elevation_raster=req.in_elevation_raster,
        out_feature_class=req.out_feature_class,
        contour_interval=req.contour_interval,
        base_contour=req.base_contour,
        z_factor=req.z_factor,
    )


@arcpy_safe
def extract_raster_by_mask(
    in_raster: str,
    mask_data: str,
    out_raster: str,
) -> Dict[str, Any]:
    """Extract raster cells inside a polygon or raster mask (uses Spatial Analyst or falls back to Clip)."""
    req = ExtractRasterByMaskRequest(
        in_raster=in_raster,
        mask_data=mask_data,
        out_raster=out_raster,
    )
    return RasterService.extract_raster_by_mask(
        in_raster=req.in_raster,
        mask_data=req.mask_data,
        out_raster=req.out_raster,
    )


TOOL_SPECS = (
    ToolSpec(
        fn=describe_raster,
        annotations=ToolAnnotations(
            title="Describe Raster",
            read_only_hint=True,
            destructive_hint=False,
            idempotent_hint=True,
            open_world_hint=False,
        ),
        request_model=DescribeRasterRequest,
        output_model=DescribeRasterOutput,
    ),
    ToolSpec(
        fn=create_hillshade,
        annotations=ToolAnnotations(
            title="Create Hillshade",
            read_only_hint=False,
            destructive_hint=False,
            idempotent_hint=True,
            open_world_hint=False,
        ),
        request_model=CreateHillshadeRequest,
    ),
    ToolSpec(
        fn=calculate_slope,
        annotations=ToolAnnotations(
            title="Calculate Slope",
            read_only_hint=False,
            destructive_hint=False,
            idempotent_hint=True,
            open_world_hint=False,
        ),
        request_model=CalculateSlopeRequest,
    ),
    ToolSpec(
        fn=calculate_aspect,
        annotations=ToolAnnotations(
            title="Calculate Aspect",
            read_only_hint=False,
            destructive_hint=False,
            idempotent_hint=True,
            open_world_hint=False,
        ),
        request_model=CalculateAspectRequest,
    ),
    ToolSpec(
        fn=create_contours,
        annotations=ToolAnnotations(
            title="Create Contours",
            read_only_hint=False,
            destructive_hint=False,
            idempotent_hint=True,
            open_world_hint=False,
        ),
        request_model=CreateContoursRequest,
    ),
    ToolSpec(
        fn=extract_raster_by_mask,
        annotations=ToolAnnotations(
            title="Extract Raster by Mask",
            read_only_hint=False,
            destructive_hint=False,
            idempotent_hint=True,
            open_world_hint=False,
        ),
        request_model=ExtractRasterByMaskRequest,
    ),
)
