"""Geoprocessing vertical slice: spatial analysis and dynamic GP runner."""

from mcp.server.mcpserver import MCPServer
from mcp.types import ToolAnnotations

from .service import GeoprocessingService
from .tools import (
    buffer_analysis,
    clip_analysis,
    dissolve_features,
    intersect_analysis,
    run_geoprocessing_tool,
    spatial_join,
)


def register(server: MCPServer) -> None:
    """Register all geoprocessing tools with the MCPServer instance."""
    server.add_tool(
        run_geoprocessing_tool,
        annotations=ToolAnnotations(
            title="Run Geoprocessing Tool",
            read_only_hint=False,
            destructive_hint=True,
            idempotent_hint=False,
        ),
    )
    server.add_tool(
        buffer_analysis,
        annotations=ToolAnnotations(
            title="Buffer Analysis",
            read_only_hint=False,
            destructive_hint=False,
            idempotent_hint=True,
        ),
    )
    server.add_tool(
        clip_analysis,
        annotations=ToolAnnotations(
            title="Clip Analysis",
            read_only_hint=False,
            destructive_hint=False,
            idempotent_hint=True,
        ),
    )
    server.add_tool(
        intersect_analysis,
        annotations=ToolAnnotations(
            title="Intersect Analysis",
            read_only_hint=False,
            destructive_hint=False,
            idempotent_hint=True,
        ),
    )
    server.add_tool(
        spatial_join,
        annotations=ToolAnnotations(
            title="Spatial Join",
            read_only_hint=False,
            destructive_hint=False,
            idempotent_hint=True,
        ),
    )
    server.add_tool(
        dissolve_features,
        annotations=ToolAnnotations(
            title="Dissolve Features",
            read_only_hint=False,
            destructive_hint=False,
            idempotent_hint=True,
        ),
    )


__all__ = [
    "GeoprocessingService",
    "run_geoprocessing_tool",
    "buffer_analysis",
    "clip_analysis",
    "intersect_analysis",
    "spatial_join",
    "dissolve_features",
    "register",
]
