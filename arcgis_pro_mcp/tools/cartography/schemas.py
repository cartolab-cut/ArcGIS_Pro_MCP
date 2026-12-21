"""Pydantic v2 request schemas for Cartography tools."""

from __future__ import annotations

from typing import Any, Dict, List, Literal, Optional, Union
from pydantic import Field

from ...models.base import BaseMCPModel
from ...models.enums import ClassificationMethod, SymbologyRendererType


class SetLayerSymbologyRequest(BaseMCPModel):
    """Parameters for configuring layer symbology renderers."""

    project_path: str = Field(description="Path to .aprx project file.")
    map_name: str = Field(description="Name of the map containing the layer.")
    layer_name: str = Field(description="Name of target layer.")
    renderer_type: SymbologyRendererType = Field(
        default=SymbologyRendererType.SIMPLE,
        description="Symbology renderer type.",
    )
    symbol_color: Optional[Union[Dict[str, Any], List[int], str]] = Field(
        default=None,
        description="Color as RGB list [r, g, b] or [r, g, b, a], hex '#RRGGBB', or {'RGB': [r, g, b, a]}.",
    )
    symbol_size: Optional[float] = Field(default=None, description="Point symbol size (points) or line width.")
    outline_color: Optional[Union[Dict[str, Any], List[int], str]] = Field(
        default=None,
        description="Outline color for polygon or point symbols.",
    )
    outline_width: Optional[float] = Field(default=None, description="Outline width in points.")
    field_name: Optional[str] = Field(
        default=None,
        description="Classification field for UniqueValueRenderer or GraduatedColorsRenderer.",
    )
    color_ramp_name: Optional[str] = Field(
        default=None,
        description="Color ramp name from project styles (e.g., 'Viridis', 'Plasma', 'Cividis').",
    )
    break_count: Optional[int] = Field(
        default=5,
        ge=2,
        le=32,
        description="Number of classes for GraduatedColorsRenderer (2-32).",
    )
    classification_method: Optional[ClassificationMethod] = Field(
        default=ClassificationMethod.NATURAL_BREAKS,
        description="Classification method for graduated renderers.",
    )
    save_copy_path: Optional[str] = Field(
        default=None,
        description="Optional path to save a copy instead of modifying the open .aprx.",
    )
    export_lyrx: bool = Field(
        default=False,
        description="Export companion .lyrx file only when explicitly requested.",
    )


class SetLayerLabelsRequest(BaseMCPModel):
    """Parameters for configuring layer labeling."""

    project_path: str = Field(description="Path to .aprx project file.")
    map_name: str = Field(description="Map name.")
    layer_name: str = Field(description="Layer name.")
    enable_labels: bool = Field(default=True, description="Enable or disable label visibility.")
    expression: Optional[str] = Field(
        default=None,
        description="Arcade label expression (e.g., '$feature.FieldName' or '\"Name: \" + $feature.Name').",
    )
    font_size: Optional[float] = Field(default=10.0, description="Label font size in points.")
    font_color: Optional[Union[Dict[str, Any], List[int], str]] = Field(
        default=None,
        description="Font color as RGB list [r, g, b, a] or hex string.",
    )
    font_family: Optional[str] = Field(default="Arial", description="Font family name.")
    sql_query: Optional[str] = Field(default=None, description="Optional SQL query filtering labeled features.")
    save_copy_path: Optional[str] = Field(default=None, description="Optional path to save a copy of the .aprx.")


class ApplySymbologyFromLayerRequest(BaseMCPModel):
    """Parameters for applying symbology from a .lyrx file or reference layer."""

    in_layer: str = Field(description="Target layer path or name.")
    symbology_layer: str = Field(description="Source .lyrx file or reference layer with symbology.")
    symbology_fields: Optional[str] = Field(
        default=None,
        description="Field mapping rule (e.g., 'VALUE_FIELD cat cat').",
    )
    update_symbology: Literal["DEFAULT", "UPDATE", "MAINTAIN"] = Field(
        default="DEFAULT",
        description="Symbology update mode.",
    )


class CreateLayerFileRequest(BaseMCPModel):
    """Parameters for exporting a layer definition to .lyrx."""

    project_path: str = Field(description="Path to .aprx project file.")
    map_name: str = Field(description="Map name.")
    layer_name: str = Field(description="Layer name.")
    out_lyrx_path: str = Field(description="Destination .lyrx file path.")
