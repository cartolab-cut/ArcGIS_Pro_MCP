"""Analysis vertical slice: queries, field calculation, selections, and statistics."""

from mcp.server.mcpserver import MCPServer
from mcp.types import ToolAnnotations

from .service import AnalysisService
from .tools import (
    calculate_field,
    get_summary_statistics,
    query_features,
    select_features_by_attribute,
    select_features_by_location,
)


def register(server: MCPServer) -> None:
    """Register all analysis tools with the MCPServer instance."""
    server.add_tool(
        query_features,
        annotations=ToolAnnotations(
            title="Query Features",
            read_only_hint=True,
            destructive_hint=False,
            idempotent_hint=True,
        ),
    )
    server.add_tool(
        calculate_field,
        annotations=ToolAnnotations(
            title="Calculate Field",
            read_only_hint=False,
            destructive_hint=False,
            idempotent_hint=False,
        ),
    )
    server.add_tool(
        select_features_by_attribute,
        annotations=ToolAnnotations(
            title="Select Features by Attribute",
            read_only_hint=False,
            destructive_hint=False,
            idempotent_hint=True,
        ),
    )
    server.add_tool(
        select_features_by_location,
        annotations=ToolAnnotations(
            title="Select Features by Location",
            read_only_hint=False,
            destructive_hint=False,
            idempotent_hint=True,
        ),
    )
    server.add_tool(
        get_summary_statistics,
        annotations=ToolAnnotations(
            title="Get Summary Statistics",
            read_only_hint=True,
            destructive_hint=False,
            idempotent_hint=True,
        ),
    )


__all__ = [
    "AnalysisService",
    "query_features",
    "calculate_field",
    "select_features_by_attribute",
    "select_features_by_location",
    "get_summary_statistics",
    "register",
]
