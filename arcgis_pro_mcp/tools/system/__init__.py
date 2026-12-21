"""System vertical slice: ArcGIS Pro info, environment settings, and license extensions."""

from mcp.server.mcpserver import MCPServer

from .._mcp_adapter import register_tool_specs
from .service import SystemService
from .tools import (
    TOOL_SPECS,
    get_arcgis_system_info,
    manage_extension,
    set_arcgis_environment,
)


def register(server: MCPServer) -> None:
    """Register all system tools with the MCPServer instance."""
    register_tool_specs(server, TOOL_SPECS)


__all__ = [
    "SystemService",
    "get_arcgis_system_info",
    "set_arcgis_environment",
    "manage_extension",
    "register",
]
