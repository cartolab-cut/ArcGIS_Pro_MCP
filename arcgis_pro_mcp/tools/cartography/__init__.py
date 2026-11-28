"""Cartography vertical slice: symbology, labeling, and .lyrx tools."""

from mcp.server.mcpserver import MCPServer
from mcp.types import ToolAnnotations

from .service import CartographyService
from .tools import (
    apply_symbology_from_layer,
    create_layer_file,
    set_layer_labels,
    set_layer_symbology,
)


def register(server: MCPServer) -> None:
    """Register all cartography tools with the MCPServer instance."""
    server.add_tool(
        set_layer_symbology,
        annotations=ToolAnnotations(
            title="Set Layer Symbology",
            read_only_hint=False,
            destructive_hint=False,
            idempotent_hint=True,
        ),
    )
    server.add_tool(
        set_layer_labels,
        annotations=ToolAnnotations(
            title="Set Layer Labels",
            read_only_hint=False,
            destructive_hint=False,
            idempotent_hint=True,
        ),
    )
    server.add_tool(
        apply_symbology_from_layer,
        annotations=ToolAnnotations(
            title="Apply Symbology From Layer",
            read_only_hint=False,
            destructive_hint=False,
            idempotent_hint=True,
        ),
    )
    server.add_tool(
        create_layer_file,
        annotations=ToolAnnotations(
            title="Create Layer File (.lyrx)",
            read_only_hint=False,
            destructive_hint=False,
            idempotent_hint=True,
        ),
    )


__all__ = [
    "CartographyService",
    "set_layer_symbology",
    "set_layer_labels",
    "apply_symbology_from_layer",
    "create_layer_file",
    "register",
]
