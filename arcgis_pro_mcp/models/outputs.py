"""Backward-compatible re-export facade for typed MCP tool outputSchema models.

Each output model is owned by its respective discipline `schemas.py` module.
"""

from __future__ import annotations

from arcgis_pro_mcp.tools.analysis.schemas import QueryFeaturesOutput
from arcgis_pro_mcp.tools.data_management.schemas import (
    DescribeDatasetOutput,
    ListGdbContentsOutput,
)
from arcgis_pro_mcp.tools.projects.schemas import (
    InspectProjectOutput,
    ListMapLayersOutput,
)
from arcgis_pro_mcp.tools.raster.schemas import DescribeRasterOutput
from arcgis_pro_mcp.tools.system.schemas import SystemInfoOutput

__all__ = [
    "InspectProjectOutput",
    "ListMapLayersOutput",
    "ListGdbContentsOutput",
    "DescribeDatasetOutput",
    "QueryFeaturesOutput",
    "DescribeRasterOutput",
    "SystemInfoOutput",
]
