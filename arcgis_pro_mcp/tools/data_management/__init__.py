"""Data Management vertical slice: GDB, feature classes, schema, export, and delete."""

from mcp.server.mcpserver import MCPServer

from .._mcp_adapter import register_tool_specs
from .service import DataManagementService
from .tools import (
    TOOL_SPECS,
    add_field,
    create_feature_class,
    create_file_gdb,
    delete_dataset,
    describe_dataset,
    export_dataset,
    list_gdb_contents,
)


def register(server: MCPServer) -> None:
    """Register all data management tools with the MCPServer instance."""
    register_tool_specs(server, TOOL_SPECS)


__all__ = [
    "DataManagementService",
    "create_file_gdb",
    "create_feature_class",
    "list_gdb_contents",
    "describe_dataset",
    "export_dataset",
    "add_field",
    "delete_dataset",
    "register",
]
