"""ArcGIS Pro Model Context Protocol (MCP) Server.

Enables AI coding assistants and LLMs to interact with ArcGIS Pro and ArcPy.
"""

__version__ = "1.0.0"
__all__ = ["create_server", "main"]


def __getattr__(name: str):
    """Lazily import server entry points so in-Pro toolboxes work without the mcp package."""
    if name in ("create_server", "main"):
        from . import server
        return getattr(server, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
