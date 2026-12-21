"""Analysis vertical slice: queries, field calculation, selections, and statistics."""

from mcp.server.mcpserver import MCPServer

from .._mcp_adapter import register_tool_specs
from .service import AnalysisService
from .tools import (
    TOOL_SPECS,
    calculate_field,
    get_summary_statistics,
    query_features,
    select_features_by_attribute,
    select_features_by_location,
)


def register(server: MCPServer) -> None:
    """Register all analysis tools with the MCPServer instance."""
    register_tool_specs(server, TOOL_SPECS)


__all__ = [
    "AnalysisService",
    "query_features",
    "calculate_field",
    "select_features_by_attribute",
    "select_features_by_location",
    "get_summary_statistics",
    "register",
]
