"""MCP tool adapters and ToolSpecs for Data Management operations."""

from __future__ import annotations

from typing import Any, Dict, Optional
from mcp.types import ToolAnnotations

from ...utils import arcpy_safe
from .._mcp_adapter import ToolSpec
from .schemas import (
    AddFieldRequest,
    CreateFeatureClassRequest,
    CreateFileGDBRequest,
    DeleteDatasetRequest,
    DescribeDatasetOutput,
    DescribeDatasetRequest,
    ExportDatasetRequest,
    ListGDBContentsRequest,
    ListGdbContentsOutput,
)
from .service import DataManagementService


@arcpy_safe
def create_file_gdb(out_folder_path: str, gdb_name: str) -> Dict[str, Any]:
    """Create a new File Geodatabase (.gdb) in the target folder."""
    req = CreateFileGDBRequest(out_folder_path=out_folder_path, gdb_name=gdb_name)
    return DataManagementService.create_file_gdb(req.out_folder_path, req.gdb_name)


@arcpy_safe
def create_feature_class(
    out_path: str,
    out_name: str,
    geometry_type: str = "POLYGON",
    spatial_reference_wkid: int = 4326,
    has_m: str = "DISABLED",
    has_z: str = "DISABLED",
) -> Dict[str, Any]:
    """Create an empty feature class in a File Geodatabase or folder."""
    req = CreateFeatureClassRequest(
        out_path=out_path,
        out_name=out_name,
        geometry_type=geometry_type,
        spatial_reference_wkid=spatial_reference_wkid,
        has_m=has_m,
        has_z=has_z,
    )
    return DataManagementService.create_feature_class(
        out_path=req.out_path,
        out_name=req.out_name,
        geometry_type=req.geometry_type,
        spatial_reference_wkid=req.spatial_reference_wkid,
        has_m=req.has_m,
        has_z=req.has_z,
    )


@arcpy_safe
def list_gdb_contents(gdb_path: str) -> Dict[str, Any]:
    """Catalog all feature datasets, feature classes, tables, and rasters in a File Geodatabase."""
    req = ListGDBContentsRequest(gdb_path=gdb_path)
    return DataManagementService.list_gdb_contents(req.gdb_path)


@arcpy_safe
def describe_dataset(dataset_path: str) -> Dict[str, Any]:
    """Return metadata, field schema, extent, geometry type, and spatial reference for a dataset."""
    req = DescribeDatasetRequest(dataset_path=dataset_path)
    return DataManagementService.describe_dataset(req.dataset_path)


@arcpy_safe
def export_dataset(
    in_data: str,
    out_data: str,
    where_clause: Optional[str] = None,
) -> Dict[str, Any]:
    """Export datasets between Shapefile, GDB Feature Class, and GeoJSON (use `run_geoprocessing_tool('ExportTable_conversion', ...)` for CSV)."""
    req = ExportDatasetRequest(
        in_data=in_data,
        out_data=out_data,
        where_clause=where_clause,
    )
    return DataManagementService.export_dataset(
        in_data=req.in_data,
        out_data=req.out_data,
        where_clause=req.where_clause,
    )


@arcpy_safe
def add_field(
    in_table: str,
    field_name: str,
    field_type: str = "TEXT",
    field_length: int = 255,
    field_alias: Optional[str] = None,
    field_is_nullable: bool = True,
) -> Dict[str, Any]:
    """Add an attribute field to an existing feature class or table."""
    req = AddFieldRequest(
        in_table=in_table,
        field_name=field_name,
        field_type=field_type,
        field_length=field_length,
        field_alias=field_alias,
        field_is_nullable=field_is_nullable,
    )
    return DataManagementService.add_field(
        in_table=req.in_table,
        field_name=req.field_name,
        field_type=req.field_type,
        field_length=req.field_length,
        field_alias=req.field_alias,
        field_is_nullable=req.field_is_nullable,
    )


@arcpy_safe
def delete_dataset(target_data: str) -> Dict[str, Any]:
    """Permanently delete a feature class, shapefile, table, or raster dataset."""
    req = DeleteDatasetRequest(target_data=target_data)
    return DataManagementService.delete_dataset(req.target_data)


TOOL_SPECS = (
    ToolSpec(
        fn=create_file_gdb,
        annotations=ToolAnnotations(
            title="Create File Geodatabase",
            read_only_hint=False,
            destructive_hint=False,
            idempotent_hint=True,
            open_world_hint=False,
        ),
        request_model=CreateFileGDBRequest,
    ),
    ToolSpec(
        fn=create_feature_class,
        annotations=ToolAnnotations(
            title="Create Feature Class",
            read_only_hint=False,
            destructive_hint=False,
            idempotent_hint=True,
            open_world_hint=False,
        ),
        request_model=CreateFeatureClassRequest,
    ),
    ToolSpec(
        fn=list_gdb_contents,
        annotations=ToolAnnotations(
            title="List Geodatabase Contents",
            read_only_hint=True,
            destructive_hint=False,
            idempotent_hint=True,
            open_world_hint=False,
        ),
        request_model=ListGDBContentsRequest,
        output_model=ListGdbContentsOutput,
    ),
    ToolSpec(
        fn=describe_dataset,
        annotations=ToolAnnotations(
            title="Describe Dataset",
            read_only_hint=True,
            destructive_hint=False,
            idempotent_hint=True,
            open_world_hint=False,
        ),
        request_model=DescribeDatasetRequest,
        output_model=DescribeDatasetOutput,
    ),
    ToolSpec(
        fn=export_dataset,
        annotations=ToolAnnotations(
            title="Export Dataset",
            read_only_hint=False,
            destructive_hint=False,
            idempotent_hint=True,
            open_world_hint=False,
        ),
        request_model=ExportDatasetRequest,
    ),
    ToolSpec(
        fn=add_field,
        annotations=ToolAnnotations(
            title="Add Field",
            read_only_hint=False,
            destructive_hint=False,
            idempotent_hint=False,
            open_world_hint=False,
        ),
        request_model=AddFieldRequest,
    ),
    ToolSpec(
        fn=delete_dataset,
        annotations=ToolAnnotations(
            title="Delete Dataset",
            read_only_hint=False,
            destructive_hint=True,
            idempotent_hint=True,
            open_world_hint=False,
        ),
        request_model=DeleteDatasetRequest,
    ),
)
