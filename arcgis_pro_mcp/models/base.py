"""Base Pydantic v2 model for ArcGIS Pro MCP Server."""

from pydantic import BaseModel, ConfigDict


class BaseMCPModel(BaseModel):
    """Base Pydantic model with lenient string coercion and documentation support."""

    model_config = ConfigDict(
        use_enum_values=True,
        populate_by_name=True,
        arbitrary_types_allowed=True,
        extra="allow",
    )
