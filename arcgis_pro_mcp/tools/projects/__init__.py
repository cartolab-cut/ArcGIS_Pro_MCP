"""Projects vertical slice: .aprx inspection, maps, basemaps, CRS, and export."""

from mcp.server.mcpserver import MCPServer
from mcp.types import ToolAnnotations

from .service import ProjectService
from .tools import (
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
    server.add_tool(
        inspect_project,
        annotations=ToolAnnotations(
            title="Inspect ArcGIS Pro Project",
            read_only_hint=True,
            destructive_hint=False,
            idempotent_hint=True,
        ),
    )
    server.add_tool(
        list_map_layers,
        annotations=ToolAnnotations(
            title="List Map Layers",
            read_only_hint=True,
            destructive_hint=False,
            idempotent_hint=True,
        ),
    )
    server.add_tool(
        get_layer_properties,
        annotations=ToolAnnotations(
            title="Get Layer Properties",
            read_only_hint=True,
            destructive_hint=False,
            idempotent_hint=True,
        ),
    )
    server.add_tool(
        export_map,
        annotations=ToolAnnotations(
            title="Export Map",
            read_only_hint=False,
            destructive_hint=False,
            idempotent_hint=True,
        ),
    )
    server.add_tool(
        add_layer_to_map,
        annotations=ToolAnnotations(
            title="Add Layer to Map",
            read_only_hint=False,
            destructive_hint=False,
            idempotent_hint=True,
        ),
    )
    server.add_tool(
        set_basemap,
        annotations=ToolAnnotations(
            title="Set Basemap",
            read_only_hint=False,
            destructive_hint=False,
            idempotent_hint=True,
        ),
    )
    server.add_tool(
        set_map_spatial_reference,
        annotations=ToolAnnotations(
            title="Set Map Spatial Reference",
            read_only_hint=False,
            destructive_hint=False,
            idempotent_hint=True,
        ),
    )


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
