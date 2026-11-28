"""MCP Resource handlers providing contextual ArcGIS Pro runtime and documentation data."""

from __future__ import annotations
import json
import arcpy
from mcp.server.mcpserver import MCPServer

from ..tools.system.tools import get_arcgis_system_info
from .docs import get_rules_resource, get_skills_resource


def get_system_info_resource() -> str:
    """Return JSON containing ArcGIS Pro runtime version, build, and license level."""
    info = get_arcgis_system_info()
    return json.dumps(info, indent=2)


def get_available_toolboxes_resource() -> str:
    """Return a JSON catalog of active geoprocessing toolboxes accessible via ArcPy."""
    toolboxes = [
        {"name": "analysis", "alias": "analysis", "description": "Spatial Analysis Tools (Buffer, Clip, Intersect, Spatial Join)"},
        {"name": "management", "alias": "management", "description": "Data Management Tools (Feature Class, Table, Fields, Projections)"},
        {"name": "conversion", "alias": "conversion", "description": "Format Conversion Tools (JSON, GeoJSON, CAD, Shapefiles, KML)"},
        {"name": "sa", "alias": "sa", "description": "Spatial Analyst (Map Algebra, Hydrology, Surface, Interpolation)"},
        {"name": "ddd", "alias": "ddd", "description": "3D Analyst Tools (TIN, Terrain, Hillshade, Slope, Contours)"},
        {"name": "cartography", "alias": "cartography", "description": "Cartography & Generalization Tools"},
        {"name": "stats", "alias": "stats", "description": "Spatial Statistics Tools (Hotspot Analysis, Clustering)"},
        {"name": "mp", "alias": "mp", "description": "ArcGIS Pro Mapping Automation Module (Projects, Maps, Layouts)"},
        {"name": "da", "alias": "da", "description": "Data Access Module (SearchCursor, InsertCursor, UpdateCursor, Describe)"},
    ]
    return json.dumps({"toolboxes": toolboxes}, indent=2)


def get_environment_settings_resource() -> str:
    """Return the current state of arcpy.env settings as JSON."""
    settings = {
        "workspace": str(arcpy.env.workspace),
        "scratchWorkspace": str(arcpy.env.scratchWorkspace),
        "scratchGDB": str(arcpy.env.scratchGDB),
        "scratchFolder": str(arcpy.env.scratchFolder),
        "overwriteOutput": bool(arcpy.env.overwriteOutput),
        "parallelProcessingFactor": str(arcpy.env.parallelProcessingFactor),
        "geographicTransformations": str(arcpy.env.geographicTransformations),
    }
    return json.dumps({"arcgis_environments": settings}, indent=2)


def register_all_resources(server: MCPServer) -> None:
    """Register all system and documentation MCP resources on the server."""

    @server.resource("arcgis://system/info")
    def resource_system_info() -> str:
        """Return JSON containing ArcGIS Pro version, build, license level, and system status."""
        return get_system_info_resource()

    @server.resource("arcgis://system/toolboxes")
    def resource_toolboxes() -> str:
        """Return JSON catalog of all available ArcPy geoprocessing toolboxes."""
        return get_available_toolboxes_resource()

    @server.resource("arcgis://system/environments")
    def resource_environments() -> str:
        """Return JSON state of current geoprocessing environments (arcpy.env)."""
        return get_environment_settings_resource()

    @server.resource("arcgis://docs/rules")
    def resource_rules() -> str:
        """Return canonical ArcGIS Pro MCP Server rules (RULES.md)."""
        return get_rules_resource()

    @server.resource("arcgis://docs/skills")
    def resource_skills() -> str:
        """Return operational ArcGIS Pro MCP Server workflows (SKILLS.md)."""
        return get_skills_resource()


__all__ = [
    "get_system_info_resource",
    "get_available_toolboxes_resource",
    "get_environment_settings_resource",
    "get_rules_resource",
    "get_skills_resource",
    "register_all_resources",
]
