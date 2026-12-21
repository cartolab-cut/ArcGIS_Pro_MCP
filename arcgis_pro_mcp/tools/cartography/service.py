"""Cartography, symbology, and labeling service facade."""

from __future__ import annotations

from ._labeling import set_layer_labels
from ._layer_files import apply_symbology_from_layer, create_layer_file
from ._symbology import parse_color_spec, set_layer_symbology


class CartographyService:
    """Service layer encapsulating layer symbology, renderers, labeling, and layer file creation."""

    set_layer_symbology = staticmethod(set_layer_symbology)
    set_layer_labels = staticmethod(set_layer_labels)
    apply_symbology_from_layer = staticmethod(apply_symbology_from_layer)
    create_layer_file = staticmethod(create_layer_file)


__all__ = [
    "parse_color_spec",
    "CartographyService",
]
