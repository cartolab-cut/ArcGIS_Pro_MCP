"""Pydantic v2 request schemas for Raster and Terrain Analysis tools."""

from __future__ import annotations
from typing import Union
from pydantic import Field

from ...models.base import BaseMCPModel
from ...models.enums import AspectMethod, SlopeMeasurement


class DescribeRasterRequest(BaseMCPModel):
    """Parameters for describing a raster dataset."""
    raster_path: str = Field(description="Path to raster dataset or image file.")


class CreateHillshadeRequest(BaseMCPModel):
    """Parameters for creating a shaded relief raster."""
    in_dem: str = Field(description="Input elevation raster DEM.")
    out_raster: str = Field(description="Destination path for hillshade raster.")
    azimuth: float = Field(default=315.0, ge=0.0, le=360.0, description="Light source azimuth angle (0-360).")
    altitude: float = Field(default=45.0, ge=0.0, le=90.0, description="Light source altitude angle (0-90).")
    z_factor: float = Field(default=1.0, gt=0.0, description="Vertical exaggeration factor.")


class CalculateSlopeRequest(BaseMCPModel):
    """Parameters for slope analysis."""
    in_dem: str = Field(description="Input elevation raster DEM.")
    out_raster: str = Field(description="Output slope raster path.")
    output_measurement: Union[SlopeMeasurement, str] = Field(
        default=SlopeMeasurement.DEGREE,
        description="'DEGREE' or 'PERCENT_RISE'.",
    )
    z_factor: float = Field(default=1.0, gt=0.0, description="Vertical exaggeration factor.")


class CalculateAspectRequest(BaseMCPModel):
    """Parameters for aspect analysis."""
    in_dem: str = Field(description="Input elevation raster DEM.")
    out_raster: str = Field(description="Output aspect raster path.")
    method: Union[AspectMethod, str] = Field(default=AspectMethod.PLANAR, description="'PLANAR' or 'GEODESIC'.")


class CreateContoursRequest(BaseMCPModel):
    """Parameters for contour line generation."""
    in_dem: str = Field(description="Input elevation raster DEM.")
    out_feature_class: str = Field(description="Output contour feature class path.")
    interval: float = Field(gt=0.0, description="Contour elevation interval (e.g. 10.0, 50.0).")
    base_contour: float = Field(default=0.0, description="Base contour elevation (default: 0.0).")
    z_factor: float = Field(default=1.0, gt=0.0, description="Vertical exaggeration factor.")


class ExtractRasterByMaskRequest(BaseMCPModel):
    """Parameters for raster mask extraction."""
    in_raster: str = Field(description="Input raster to clip.")
    in_mask_data: str = Field(description="Mask feature class or raster boundary.")
    out_raster: str = Field(description="Destination path for masked raster.")
