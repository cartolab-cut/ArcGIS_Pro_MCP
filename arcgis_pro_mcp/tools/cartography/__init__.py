"""Cartography vertical slice: symbology, labeling, and .lyrx tools."""

from mcp.server.mcpserver import MCPServer

from .._mcp_adapter import register_tool_specs
from .service import CartographyService
from .tools import (
    TOOL_SPECS,
    apply_symbology_from_layer,
    create_layer_file,
    set_layer_labels,
    set_layer_symbology,
)


def register(server: MCPServer) -> None:
    """Register all cartography tools with the MCPServer instance."""
    register_tool_specs(server, TOOL_SPECS)


__all__ = [
    "CartographyService",
    "set_layer_symbology",
    "set_layer_labels",
    "apply_symbology_from_layer",
    "create_layer_file",
    "register",
]
