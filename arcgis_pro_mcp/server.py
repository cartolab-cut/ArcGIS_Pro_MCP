"""Main MCP Server instance and registration for ArcGIS Pro."""

from __future__ import annotations
import argparse
from mcp.server.mcpserver import MCPServer

from .prompts import register_all_prompts
from .resources import register_all_resources
from .tools import register_all_tools


def create_server() -> MCPServer:
    """Create and configure the ArcGIS Pro MCP Server with all tools, resources, and prompts."""
    server = MCPServer(
        name="ArcGIS_Pro_MCP",
        instructions="ArcGIS Pro Model Context Protocol Server providing ArcPy geoprocessing, project inspection, raster analysis, cartography, and data management capabilities.",
    )
    register_all_tools(server)
    register_all_resources(server)
    register_all_prompts(server)
    return server


def main() -> None:
    """CLI entry point for running the ArcGIS Pro MCP Server."""
    parser = argparse.ArgumentParser(description="ArcGIS Pro MCP Server")
    parser.add_argument(
        "--transport",
        choices=["stdio", "sse", "streamable-http"],
        default="stdio",
        help="MCP Transport mode (default: stdio)",
    )
    parser.add_argument(
        "--host",
        default="127.0.0.1",
        help="Host address for SSE or HTTP transport (default: 127.0.0.1)",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=8000,
        help="Port for SSE or HTTP transport (default: 8000)",
    )

    args = parser.parse_args()
    server = create_server()

    if args.transport == "stdio":
        server.run(transport="stdio")
    elif args.transport == "sse":
        server.run(transport="sse", host=args.host, port=args.port)
    elif args.transport == "streamable-http":
        server.run(transport="streamable-http", host=args.host, port=args.port)


if __name__ == "__main__":
    main()
