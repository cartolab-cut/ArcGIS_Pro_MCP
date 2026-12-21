"""ArcGIS Pro Project (.aprx) and Map management service facade."""

from __future__ import annotations

from ._inspection import get_layer_properties, inspect_project, list_map_layers
from ._layers import add_layer_to_map, export_map
from ._map_ops import (
    BUILTIN_BASEMAPS,
    KNOWN_CUSTOM_BASEMAPS,
    set_basemap,
    set_map_spatial_reference,
)


class ProjectService:
    """Service layer encapsulating ArcGIS Pro project (.aprx) and map operations."""

    inspect_project = staticmethod(inspect_project)
    list_map_layers = staticmethod(list_map_layers)
    get_layer_properties = staticmethod(get_layer_properties)
    export_map = staticmethod(export_map)
    add_layer_to_map = staticmethod(add_layer_to_map)
    set_basemap = staticmethod(set_basemap)
    set_map_spatial_reference = staticmethod(set_map_spatial_reference)


__all__ = [
    "BUILTIN_BASEMAPS",
    "KNOWN_CUSTOM_BASEMAPS",
    "ProjectService",
]
