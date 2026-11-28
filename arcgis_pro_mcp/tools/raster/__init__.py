"""Raster vertical slice: DEM metadata, hillshade, slope, aspect, contours, and masking."""

from mcp.server.mcpserver import MCPServer
from mcp.types import ToolAnnotations

from .service import RasterService
from .tools import (
    calculate_aspect,
    calculate_slope,
    create_contours,
    create_hillshade,
    describe_raster,
    extract_raster_by_mask,
)


def register(server: MCPServer) -> None:
    """Register all raster tools with the MCPServer instance."""
    server.add_tool(
        describe_raster,
        annotations=ToolAnnotations(
            title="Describe Raster",
            read_only_hint=True,
            destructive_hint=False,
            idempotent_hint=True,
        ),
    )
    server.add_tool(
        create_hillshade,
        annotations=ToolAnnotations(
            title="Create Hillshade",
            read_only_hint=False,
            destructive_hint=False,
            idempotent_hint=True,
        ),
    )
    server.add_tool(
        calculate_slope,
        annotations=ToolAnnotations(
            title="Calculate Slope",
            read_only_hint=False,
            destructive_hint=False,
            idempotent_hint=True,
        ),
    )
    server.add_tool(
        calculate_aspect,
        annotations=ToolAnnotations(
            title="Calculate Aspect",
            read_only_hint=False,
            destructive_hint=False,
            idempotent_hint=True,
        ),
    )
    server.add_tool(
        create_contours,
        annotations=ToolAnnotations(
            title="Create Contours",
            read_only_hint=False,
            destructive_hint=False,
            idempotent_hint=True,
        ),
    )
    server.add_tool(
        extract_raster_by_mask,
        annotations=ToolAnnotations(
            title="Extract Raster by Mask",
            read_only_hint=False,
            destructive_hint=False,
            idempotent_hint=True,
        ),
    )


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
