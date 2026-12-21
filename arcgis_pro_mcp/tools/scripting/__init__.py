"""Scripting vertical slice: dynamic ArcPy code execution."""

from mcp.server.mcpserver import MCPServer

from .._mcp_adapter import register_tool_specs
from .service import ScriptingService
from .tools import TOOL_SPECS, execute_arcpy_code


def register(server: MCPServer) -> None:
    """Register all scripting tools with the MCPServer instance."""
    register_tool_specs(server, TOOL_SPECS)


__all__ = [
    "ScriptingService",
    "execute_arcpy_code",
    "register",
]
