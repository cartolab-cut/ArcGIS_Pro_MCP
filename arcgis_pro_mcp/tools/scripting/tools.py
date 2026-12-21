"""MCP tool adapters and ToolSpecs for dynamic ArcPy scripting."""

from __future__ import annotations

from typing import Any, Dict, List, Optional
from mcp.types import ToolAnnotations

from ...utils import arcpy_safe
from .._mcp_adapter import ToolSpec
from .schemas import ExecuteArcPyCodeRequest
from .service import ScriptingService


@arcpy_safe
def execute_arcpy_code(
    code: str,
    return_variables: Optional[List[str]] = None,
    target_active_pro: bool = False,
) -> Dict[str, Any]:
    """Execute Python/ArcPy code and capture stdout, stderr, geoprocessing messages, and requested variables."""
    req = ExecuteArcPyCodeRequest(
        code=code,
        return_variables=return_variables,
        target_active_pro=target_active_pro,
    )
    return ScriptingService.execute_arcpy_code(
        code=req.code,
        return_variables=req.return_variables,
        target_active_pro=req.target_active_pro,
    )


TOOL_SPECS = (
    ToolSpec(
        fn=execute_arcpy_code,
        annotations=ToolAnnotations(
            title="Execute ArcPy Code",
            read_only_hint=False,
            destructive_hint=True,
            idempotent_hint=False,
            open_world_hint=True,
        ),
        request_model=ExecuteArcPyCodeRequest,
    ),
)
