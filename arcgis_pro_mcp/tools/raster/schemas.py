"""Pydantic v2 request and output schemas for Raster and Terrain Analysis tools."""

from __future__ import annotations

from typing import Any, Dict, Literal, Optional
from pydantic import Field

from ...models.base import BaseMCPModel, BaseMCPOutputModel
from ...models.enums import AspectMethod, SlopeMeasurement


class DescribeRasterRequest(BaseMCPModel):
    """Parameters for describing a raster dataset."""

    raster_path: str = Field(description="Path to raster file (.tif, .img, GDB raster, etc.).")


class CreateHillshadeRequest(BaseMCPModel):
    """Parameters for creating a shaded relief raster."""

    in_elevation_raster: str = Field(description="Input elevation DEM raster path.")
    out_raster: str = Field(description="Destination path for hillshade raster.")
    azimuth: float = Field(default=315.0, ge=0.0, le=360.0, description="Sun azimuth angle in degrees (0-360).")
    altitude: float = Field(default=45.0, ge=0.0, le=90.0, description="Sun altitude angle above horizon (0-90).")
    model_shadows: Literal["NO_SHADOWS", "SHADOWS"] = Field(
        default="NO_SHADOWS",
        description="Whether to model local horizon shadows.",
    )
    z_factor: float = Field(default=1.0, gt=0.0, description="Vertical exaggeration factor (> 0).")


class CalculateSlopeRequest(BaseMCPModel):
    """Parameters for slope analysis."""

    in_elevation_raster: str = Field(description="Input elevation DEM raster path.")
    out_raster: str = Field(description="Destination slope raster path.")
    output_measurement: SlopeMeasurement = Field(
        default=SlopeMeasurement.DEGREE,
        description="Slope output units ('DEGREE' or 'PERCENT_RISE').",
    )
    z_factor: float = Field(default=1.0, gt=0.0, description="Vertical exaggeration factor (> 0).")


class CalculateAspectRequest(BaseMCPModel):
    """Parameters for aspect analysis."""

    in_elevation_raster: str = Field(description="Input elevation DEM raster path.")
    out_raster: str = Field(description="Destination aspect raster path.")
    method: AspectMethod = Field(
        default=AspectMethod.PLANAR,
        description="Calculation method ('PLANAR' or 'GEODESIC').",
    )


class CreateContoursRequest(BaseMCPModel):
    """Parameters for contour line generation."""

    in_elevation_raster: str = Field(description="Input elevation DEM raster path.")
    out_feature_class: str = Field(description="Destination contour polyline feature class path.")
    contour_interval: float = Field(default=10.0, gt=0.0, description="Elevation interval between contours (> 0).")
    base_contour: float = Field(default=0.0, description="Base contour elevation starting point.")
    z_factor: float = Field(default=1.0, gt=0.0, description="Vertical scaling factor (> 0).")


class ExtractRasterByMaskRequest(BaseMCPModel):
    """Parameters for raster mask extraction."""

    in_raster: str = Field(description="Input raster to clip.")
    mask_data: str = Field(description="Mask polygon feature class or raster boundary.")
    out_raster: str = Field(description="Destination path for masked raster.")


class DescribeRasterOutput(BaseMCPOutputModel):
    """Structured output for `describe_raster`."""

    success: bool
    raster_path: str
    format: Optional[str] = None
    band_count: int
    width_pixels: int
    height_pixels: int
    cell_size_x: float
    cell_size_y: float
    pixel_type: str
    no_data_value: Any = None
    extent: Optional[Dict[str, Any]] = None
    spatial_reference: Optional[Dict[str, Any]] = None
    statistics: Optional[Dict[str, Any]] = None
