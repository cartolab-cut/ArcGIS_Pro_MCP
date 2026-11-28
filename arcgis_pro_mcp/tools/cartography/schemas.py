"""Pydantic v2 request schemas for Cartography tools."""

from __future__ import annotations
from typing import Any, Dict, List, Optional, Union
from pydantic import Field

from ...models.base import BaseMCPModel
from ...models.enums import ClassificationMethod, SymbologyRendererType


class SetLayerSymbologyRequest(BaseMCPModel):
    """Parameters for configuring layer symbology renderers.

    Follows WCAG 2.1 cartographic contrast recommendations (>= 3:1 for graphical symbols,
    >= 4.5:1 for critical labels). For choropleths, colorblind-friendly ramps like 'Viridis',
    'Plasma', or 'Cividis' are recommended.
    """
    project_path: str = Field(description="Path to .aprx project file.")
    map_name: str = Field(description="Name of the map containing the layer.")
    layer_name: str = Field(description="Name of target layer.")
    renderer_type: Union[SymbologyRendererType, str] = Field(
        default=SymbologyRendererType.SIMPLE,
        description="Renderer type: 'SimpleRenderer', 'UniqueValueRenderer', 'GraduatedColorsRenderer'.",
    )
    symbol_color: Optional[Union[Dict[str, Any], List[int], str]] = Field(
        default=None,
        description="Color: RGB list [r, g, b] or [r, g, b, a], hex string '#RRGGBB', or dict {'RGB': [r, g, b, a]}.",
    )
    symbol_size: Optional[float] = Field(default=None, description="Symbol size (points) or line width.")
    outline_color: Optional[Union[Dict[str, Any], List[int], str]] = Field(
        default=None,
        description="Outline color for polygon or point symbols.",
    )
    outline_width: Optional[float] = Field(default=None, description="Outline width.")
    field_name: Optional[str] = Field(
        default=None,
        description="Classification field for UniqueValueRenderer or GraduatedColorsRenderer.",
    )
    color_ramp_name: Optional[str] = Field(
        default=None,
        description="Name of color ramp in project styles (e.g. 'Viridis', 'Plasma', 'Pastel Bar').",
    )
    break_count: Optional[int] = Field(
        default=5,
        ge=2,
        le=32,
        description="Number of classes for GraduatedColorsRenderer (2-32).",
    )
    classification_method: Optional[Union[ClassificationMethod, str]] = Field(
        default=ClassificationMethod.NATURAL_BREAKS,
        description="Method: 'NaturalBreaks', 'EqualInterval', 'Quantile', 'GeometricInterval'.",
    )
    save_copy_path: Optional[str] = Field(default=None, description="Optional path to save copy.")
    export_lyrx: bool = Field(default=False, description="Export updated layer as .lyrx file only when explicitly requested.")


class SetLayerLabelsRequest(BaseMCPModel):
    """Parameters for configuring layer labeling."""
    project_path: str = Field(description="Path to .aprx project file.")
    map_name: str = Field(description="Map name.")
    layer_name: str = Field(description="Layer name.")
    enable_labels: bool = Field(default=True, description="Enable or disable label visibility.")
    expression: Optional[str] = Field(
        default=None,
        description="Arcade label expression (e.g. '$feature.FieldName' or '\"Name: \" + $feature.Name').",
    )
    font_size: Optional[float] = Field(default=10.0, description="Label font size in points.")
    font_color: Optional[Union[Dict[str, Any], List[int], str]] = Field(
        default=None,
        description="Font color: RGB list [r, g, b, a] or hex string.",
    )
    font_family: Optional[str] = Field(default="Arial", description="Font family name.")
    sql_query: Optional[str] = Field(default=None, description="Optional SQL query to filter labeled features.")
    save_copy_path: Optional[str] = Field(default=None, description="Optional path to save copy.")


class ApplySymbologyFromLayerRequest(BaseMCPModel):
    """Parameters for applying symbology from a .lyrx file or reference layer."""
    in_layer: str = Field(description="Target layer path or name.")
    symbology_layer: str = Field(description="Source .lyrx file or reference layer with symbology.")
    symbology_fields: Optional[str] = Field(
        default=None,
        description="Field mapping rule (e.g. 'VALUE_FIELD cat cat').",
    )
    update_symbology: str = Field(default="DEFAULT", description="'DEFAULT', 'UPDATE', or 'MAINTAIN'.")


class CreateLayerFileRequest(BaseMCPModel):
    """Parameters for exporting a layer definition to .lyrx."""
    project_path: str = Field(description="Path to .aprx project file.")
    map_name: str = Field(description="Map name.")
    layer_name: str = Field(description="Layer name.")
    out_lyrx_path: str = Field(description="Destination .lyrx file path.")
