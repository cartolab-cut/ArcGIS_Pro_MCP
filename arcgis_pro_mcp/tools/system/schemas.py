"""Pydantic v2 request and output schemas for System and Environment tools."""

from __future__ import annotations

from typing import Any, Dict, Optional
from pydantic import Field

from ...models.base import BaseMCPModel, BaseMCPOutputModel
from ...models.enums import ExtensionAction


class ManageExtensionRequest(BaseMCPModel):
    """Parameters for checking or toggling ArcGIS Pro extension licenses."""

    extension_name: str = Field(
        description="Extension name (e.g., 'Spatial', '3D', 'Network', 'ImageAnalyst')."
    )
    action: ExtensionAction = Field(
        default=ExtensionAction.CHECK_OUT,
        description="License action: 'status', 'check_out', or 'check_in'.",
    )


class SetArcGISEnvironmentRequest(BaseMCPModel):
    """Parameters for updating global ArcPy geoprocessing environment variables."""

    workspace: Optional[str] = Field(
        default=None,
        description="Primary geodatabase or folder workspace path.",
    )
    scratch_workspace: Optional[str] = Field(
        default=None,
        description="Scratch geodatabase or folder workspace path.",
    )
    overwrite_output: Optional[bool] = Field(
        default=None,
        description="Allow overwriting existing output datasets.",
    )
    output_coordinate_system_wkid: Optional[int] = Field(
        default=None,
        description="WKID / EPSG code for output geometries (e.g., 4326, 3857).",
    )
    parallel_processing_factor: Optional[str] = Field(
        default=None,
        description="Parallel processing setting (e.g., '50%', '0', '4').",
    )


class SystemInfoOutput(BaseMCPOutputModel):
    """Structured output for `get_arcgis_system_info`."""

    success: bool
    product_name: str
    version: str
    build_number: str
    install_dir: str
    license_level: str
    environment: Dict[str, Any]
    extensions: Dict[str, Any]
