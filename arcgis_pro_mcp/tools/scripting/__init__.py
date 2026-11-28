"""Scripting vertical slice: dynamic ArcPy code execution."""

from mcp.server.mcpserver import MCPServer
from mcp.types import ToolAnnotations

from .service import ScriptingService
from .tools import execute_arcpy_code


def register(server: MCPServer) -> None:
    """Register all scripting tools with the MCPServer instance."""
    server.add_tool(
        execute_arcpy_code,
        annotations=ToolAnnotations(
            title="Execute ArcPy Code",
            read_only_hint=False,
            destructive_hint=True,
            idempotent_hint=False,
        ),
    )


__all__ = [
    "ScriptingService",
    "execute_arcpy_code",
    "register",
]
