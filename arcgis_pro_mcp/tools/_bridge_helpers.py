"""Shared Live Bridge helpers for project- and cartography-scoped ArcPy services."""

from __future__ import annotations

import os
from typing import Any, Dict, Optional

from ..bridge_client import default_bridge_client, make_bridge_error


def try_bridge_call(
    module: str,
    tool_name: str,
    args: Dict[str, Any],
    project_path: str,
    use_bridge: bool,
) -> Optional[Dict[str, Any]]:
    """Route to the live ArcGIS Pro bridge if active; return None when Pro is closed."""
    if not use_bridge:
        return None
    bridge_info = default_bridge_client.get_live_bridge_info()
    if bridge_info is None:
        return None
    return default_bridge_client.execute(
        tool_name=tool_name,
        module=module,
        args=args,
        project_path=project_path,
        command_type="gp_python",
        bridge_info=bridge_info,
    )


def locked_project_error(clean_proj: str) -> Dict[str, Any]:
    """Return a structured BRIDGE_NOT_RUNNING error when an .aprx file is locked."""
    return make_bridge_error(
        "BRIDGE_NOT_RUNNING",
        (
            f"ArcGIS Pro has '{clean_proj}' open and locked, and the ArcGIS Pro MCP Live Bridge is not running. "
            f"Open the MCP Live Bridge Dockpane in ArcGIS Pro and click Connect."
        ),
    )


def resolve_project_dir(aprx_obj: Any, fallback_path: str) -> str:
    """Resolve the directory of the active ArcGISProject or fall back to fallback_path."""
    effective_path = getattr(aprx_obj, "filePath", None) or fallback_path
    return os.path.dirname(os.path.abspath(effective_path))
