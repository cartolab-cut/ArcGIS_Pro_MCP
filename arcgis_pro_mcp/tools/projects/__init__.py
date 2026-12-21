"""Projects vertical slice: .aprx inspection, maps, basemaps, CRS, and export."""

from mcp.server.mcpserver import MCPServer

from .._mcp_adapter import register_tool_specs
from .service import ProjectService
from .tools import (
    TOOL_SPECS,
    add_layer_to_map,
    export_map,
    get_layer_properties,
    inspect_project,
    list_map_layers,
    set_basemap,
    set_map_spatial_reference,
)


def register(server: MCPServer) -> None:
    """Register all project and map tools with the MCPServer instance."""
    register_tool_specs(server, TOOL_SPECS)


__all__ = [
    "ProjectService",
    "inspect_project",
    "list_map_layers",
    "get_layer_properties",
    "export_map",
    "add_layer_to_map",
    "set_basemap",
    "set_map_spatial_reference",
    "register",
]
