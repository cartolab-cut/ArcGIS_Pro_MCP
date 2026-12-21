"""Geoprocessing vertical slice: spatial analysis and dynamic GP runner."""

from mcp.server.mcpserver import MCPServer

from .._mcp_adapter import register_tool_specs
from .service import GeoprocessingService
from .tools import (
    TOOL_SPECS,
    buffer_analysis,
    clip_analysis,
    dissolve_features,
    intersect_analysis,
    run_geoprocessing_tool,
    spatial_join,
)


def register(server: MCPServer) -> None:
    """Register all geoprocessing tools with the MCPServer instance."""
    register_tool_specs(server, TOOL_SPECS)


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
