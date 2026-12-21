"""Raster vertical slice: DEM metadata, hillshade, slope, aspect, contours, and masking."""

from mcp.server.mcpserver import MCPServer

from .._mcp_adapter import register_tool_specs
from .service import RasterService
from .tools import (
    TOOL_SPECS,
    calculate_aspect,
    calculate_slope,
    create_contours,
    create_hillshade,
    describe_raster,
    extract_raster_by_mask,
)


def register(server: MCPServer) -> None:
    """Register all raster tools with the MCPServer instance."""
    register_tool_specs(server, TOOL_SPECS)


__all__ = [
    "RasterService",
    "describe_raster",
    "create_hillshade",
    "calculate_slope",
    "calculate_aspect",
    "create_contours",
    "extract_raster_by_mask",
    "register",
]
