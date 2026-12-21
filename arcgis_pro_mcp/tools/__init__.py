"""Consolidated tool exports and registration for ArcGIS Pro MCP Server."""

from typing import Any

try:
    from mcp.server.mcpserver import MCPServer
    _HAS_MCP = True
except ImportError:
    MCPServer = Any  # type: ignore[assignment,misc]
    _HAS_MCP = False

if _HAS_MCP:
    from . import (
        analysis,
        cartography,
        data_management,
        geoprocessing,
        projects,
        raster,
        scripting,
        system,
    )
    from .analysis import (
        calculate_field,
        get_summary_statistics,
        query_features,
        select_features_by_attribute,
        select_features_by_location,
    )
    from .cartography import (
        apply_symbology_from_layer,
        create_layer_file,
        set_layer_labels,
        set_layer_symbology,
    )
    from .data_management import (
        add_field,
        create_feature_class,
        create_file_gdb,
        delete_dataset,
        describe_dataset,
        export_dataset,
        list_gdb_contents,
    )
    from .geoprocessing import (
        buffer_analysis,
        clip_analysis,
        dissolve_features,
        intersect_analysis,
        run_geoprocessing_tool,
        spatial_join,
    )
    from .projects import (
        add_layer_to_map,
        export_map,
        get_layer_properties,
        inspect_project,
        list_map_layers,
        set_basemap,
        set_map_spatial_reference,
    )
    from .raster import (
        calculate_aspect,
        calculate_slope,
        create_contours,
        create_hillshade,
        describe_raster,
        extract_raster_by_mask,
    )
    from .scripting import execute_arcpy_code
    from .system import (
        get_arcgis_system_info,
        manage_extension,
        set_arcgis_environment,
    )

    TOOL_CATEGORIES = (
        system,
        projects,
        cartography,
        geoprocessing,
        data_management,
        analysis,
        raster,
        scripting,
    )
else:
    TOOL_CATEGORIES = ()


def register_all_tools(server: MCPServer) -> None:
    """Register all categorized tool slices with the MCPServer instance."""
    for category in TOOL_CATEGORIES:
        category.register(server)


__all__ = [
    # System
    "get_arcgis_system_info",
    "set_arcgis_environment",
    "manage_extension",
    # Projects
    "inspect_project",
    "list_map_layers",
    "get_layer_properties",
    "export_map",
    "add_layer_to_map",
    "set_basemap",
    "set_map_spatial_reference",
    # Cartography & Symbology
    "set_layer_symbology",
    "set_layer_labels",
    "apply_symbology_from_layer",
    "create_layer_file",
    # Geoprocessing
    "run_geoprocessing_tool",
    "buffer_analysis",
    "clip_analysis",
    "intersect_analysis",
    "spatial_join",
    "dissolve_features",
    # Data Management
    "create_file_gdb",
    "create_feature_class",
    "list_gdb_contents",
    "describe_dataset",
    "export_dataset",
    "add_field",
    "delete_dataset",
    # Analysis & Query
    "query_features",
    "calculate_field",
    "select_features_by_attribute",
    "select_features_by_location",
    "get_summary_statistics",
    # Raster
    "describe_raster",
    "create_hillshade",
    "calculate_slope",
    "calculate_aspect",
    "create_contours",
    "extract_raster_by_mask",
    # Scripting
    "execute_arcpy_code",
]
