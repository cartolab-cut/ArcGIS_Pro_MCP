"""MCP tool adapters and ToolSpecs for System and Environment operations."""

from __future__ import annotations

from typing import Any, Dict, Optional
from mcp.types import ToolAnnotations

from ...utils import arcpy_safe
from .._mcp_adapter import ToolSpec
from .schemas import ManageExtensionRequest, SetArcGISEnvironmentRequest, SystemInfoOutput
from .service import SystemService


@arcpy_safe
def get_arcgis_system_info() -> Dict[str, Any]:
    """Return active ArcGIS Pro version, build, license level, environments, and extension status."""
    return SystemService.get_system_info()


@arcpy_safe
def set_arcgis_environment(
    workspace: Optional[str] = None,
    scratch_workspace: Optional[str] = None,
    overwrite_output: Optional[bool] = None,
    output_coordinate_system_wkid: Optional[int] = None,
    parallel_processing_factor: Optional[str] = None,
) -> Dict[str, Any]:
    """Update process-global ArcGIS geoprocessing environment settings (`arcpy.env`)."""
    req = SetArcGISEnvironmentRequest(
        workspace=workspace,
        scratch_workspace=scratch_workspace,
        overwrite_output=overwrite_output,
        output_coordinate_system_wkid=output_coordinate_system_wkid,
        parallel_processing_factor=parallel_processing_factor,
    )
    return SystemService.set_environment(
        workspace=req.workspace,
        scratch_workspace=req.scratch_workspace,
        overwrite_output=req.overwrite_output,
        output_coordinate_system_wkid=req.output_coordinate_system_wkid,
        parallel_processing_factor=req.parallel_processing_factor,
    )


@arcpy_safe
def manage_extension(
    extension_name: str,
    action: str = "check_out",
) -> Dict[str, Any]:
    """Check availability, check out, or check in an ArcGIS Pro extension license."""
    req = ManageExtensionRequest(
        extension_name=extension_name,
        action=action,
    )
    return SystemService.manage_extension(
        extension_name=req.extension_name,
        action=req.action,
    )


TOOL_SPECS = (
    ToolSpec(
        fn=get_arcgis_system_info,
        annotations=ToolAnnotations(
            title="Get ArcGIS System Info",
            read_only_hint=True,
            destructive_hint=False,
            idempotent_hint=True,
            open_world_hint=False,
        ),
        output_model=SystemInfoOutput,
    ),
    ToolSpec(
        fn=set_arcgis_environment,
        annotations=ToolAnnotations(
            title="Set ArcGIS Environment",
            read_only_hint=False,
            destructive_hint=False,
            idempotent_hint=True,
            open_world_hint=False,
        ),
        request_model=SetArcGISEnvironmentRequest,
    ),
    ToolSpec(
        fn=manage_extension,
        annotations=ToolAnnotations(
            title="Manage Extension License",
            read_only_hint=False,
            destructive_hint=False,
            idempotent_hint=True,
            open_world_hint=False,
        ),
        request_model=ManageExtensionRequest,
    ),
)
