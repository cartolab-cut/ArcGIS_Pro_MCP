"""System vertical slice: ArcGIS Pro info, environment settings, and license extensions."""

from mcp.server.mcpserver import MCPServer
from mcp.types import ToolAnnotations

from .service import SystemService
from .tools import (
    get_arcgis_system_info,
    manage_extension,
    set_arcgis_environment,
)


def register(server: MCPServer) -> None:
    """Register all system tools with the MCPServer instance."""
    server.add_tool(
        get_arcgis_system_info,
        annotations=ToolAnnotations(
            title="Get ArcGIS System Info",
            read_only_hint=True,
            destructive_hint=False,
            idempotent_hint=True,
        ),
    )
    server.add_tool(
        set_arcgis_environment,
        annotations=ToolAnnotations(
            title="Set ArcGIS Environment",
            read_only_hint=False,
            destructive_hint=False,
            idempotent_hint=True,
        ),
    )
    server.add_tool(
        manage_extension,
        annotations=ToolAnnotations(
            title="Manage Extension License",
            read_only_hint=False,
            destructive_hint=False,
            idempotent_hint=True,
        ),
    )


__all__ = [
    "SystemService",
    "get_arcgis_system_info",
    "set_arcgis_environment",
    "manage_extension",
    "register",
]
