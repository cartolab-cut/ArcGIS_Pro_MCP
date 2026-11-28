"""Pydantic v2 request schemas for Scripting tools."""

from __future__ import annotations
from typing import List, Optional
from pydantic import Field

from ...models.base import BaseMCPModel


class ExecuteArcPyCodeRequest(BaseMCPModel):
    """Parameters for executing dynamic ArcPy Python code."""
    code: str = Field(description="Python script string to execute.")
    return_variables: Optional[List[str]] = Field(default=None, description="Names of variables to capture and return.")
