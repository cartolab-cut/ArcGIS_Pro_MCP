"""Pydantic v2 request schemas for System and Environment tools."""

from __future__ import annotations
from typing import Optional, Union
from pydantic import Field

from ...models.base import BaseMCPModel
from ...models.enums import ExtensionAction


class ManageExtensionRequest(BaseMCPModel):
    """Parameters for checking extension licenses."""
    extension_name: str = Field(description="Extension name (e.g. 'Spatial', '3D', 'Network').")
    action: Union[ExtensionAction, str] = Field(
        default=ExtensionAction.STATUS,
        description="'status', 'check_out', 'check_in'.",
    )


class SetArcGISEnvironmentRequest(BaseMCPModel):
    """Parameters for setting ArcPy environment variables."""
    workspace: Optional[str] = Field(default=None, description="Current workspace path.")
    scratch_workspace: Optional[str] = Field(default=None, description="Scratch workspace path.")
    overwrite_output: Optional[bool] = Field(default=None, description="Allow overwriting existing outputs.")
    extent: Optional[str] = Field(default=None, description="Bounding coordinate extent.")
    output_coordinate_system: Optional[Union[int, str]] = Field(default=None, description="Output coordinate system EPSG.")
