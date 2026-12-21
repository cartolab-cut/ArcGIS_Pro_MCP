"""Pydantic v2 request schemas for Scripting tools."""

from __future__ import annotations

from typing import List, Optional
from pydantic import Field

from ...models.base import BaseMCPModel


class ExecuteArcPyCodeRequest(BaseMCPModel):
    """Parameters for executing dynamic ArcPy Python code."""

    code: str = Field(description="Python/ArcPy script string to execute.")
    return_variables: Optional[List[str]] = Field(
        default=None,
        description="Variable names created in the script whose serialized values should be returned.",
    )
    target_active_pro: bool = Field(
        default=False,
        description="If True (or if code uses ArcGISProject('CURRENT')), route execution to the Live Bridge Add-in.",
    )
