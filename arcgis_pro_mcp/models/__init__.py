"""Shared Pydantic base model and enumerations for ArcGIS Pro MCP Server."""

from .base import BaseMCPModel
from .enums import (
    AspectMethod,
    BasemapName,
    ClassificationMethod,
    DissolveOption,
    ExtensionAction,
    FieldType,
    GeometryType,
    LineEndType,
    LineSide,
    RasterExportFormat,
    SlopeMeasurement,
    SpatialRelationship,
    SymbologyRendererType,
)

__all__ = [
    "BaseMCPModel",
    "AspectMethod",
    "BasemapName",
    "ClassificationMethod",
    "DissolveOption",
    "ExtensionAction",
    "FieldType",
    "GeometryType",
    "LineEndType",
    "LineSide",
    "RasterExportFormat",
    "SlopeMeasurement",
    "SpatialRelationship",
    "SymbologyRendererType",
]
