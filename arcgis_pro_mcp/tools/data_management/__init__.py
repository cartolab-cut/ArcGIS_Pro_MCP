"""Data Management vertical slice: GDB, feature classes, schema, export, and delete."""

from mcp.server.mcpserver import MCPServer
from mcp.types import ToolAnnotations

from .service import DataManagementService
from .tools import (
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
    server.add_tool(
        create_file_gdb,
        annotations=ToolAnnotations(
            title="Create File Geodatabase",
            read_only_hint=False,
            destructive_hint=False,
            idempotent_hint=True,
        ),
    )
    server.add_tool(
        create_feature_class,
        annotations=ToolAnnotations(
            title="Create Feature Class",
            read_only_hint=False,
            destructive_hint=False,
            idempotent_hint=True,
        ),
    )
    server.add_tool(
        list_gdb_contents,
        annotations=ToolAnnotations(
            title="List Geodatabase Contents",
            read_only_hint=True,
            destructive_hint=False,
            idempotent_hint=True,
        ),
    )
    server.add_tool(
        describe_dataset,
        annotations=ToolAnnotations(
            title="Describe Dataset",
            read_only_hint=True,
            destructive_hint=False,
            idempotent_hint=True,
        ),
    )
    server.add_tool(
        export_dataset,
        annotations=ToolAnnotations(
            title="Export Dataset",
            read_only_hint=False,
            destructive_hint=False,
            idempotent_hint=True,
        ),
    )
    server.add_tool(
        add_field,
        annotations=ToolAnnotations(
            title="Add Field",
            read_only_hint=False,
            destructive_hint=False,
            idempotent_hint=False,
        ),
    )
    server.add_tool(
        delete_dataset,
        annotations=ToolAnnotations(
            title="Delete Dataset",
            read_only_hint=False,
            destructive_hint=True,
            idempotent_hint=True,
        ),
    )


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
