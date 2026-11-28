"""Documentation MCP resource handlers for RULES.md and SKILLS.md."""

from __future__ import annotations
import json
import sys
from pathlib import Path
from typing import List


def _candidate_doc_paths(filename: str) -> List[Path]:
    """Return deterministic candidate paths for root markdown docs."""
    return [
        Path(__file__).resolve().parents[2] / filename,
        Path(sys.prefix) / "share" / "arcgis_pro_mcp" / filename,
        Path.cwd() / filename,
    ]


def _load_root_markdown(filename: str) -> str:
    """Resolve and read a root markdown document across repo and installed wheel layouts."""
    candidates = _candidate_doc_paths(filename)
    for path in candidates:
        if path.is_file():
            return path.read_text(encoding="utf-8")
    return json.dumps(
        {
            "success": False,
            "error": f"Documentation file '{filename}' not found.",
            "searched_paths": [str(p) for p in candidates],
        },
        indent=2,
    )


def get_rules_resource() -> str:
    """Return the canonical project and ArcGIS Pro rules (RULES.md)."""
    return _load_root_markdown("RULES.md")


def get_skills_resource() -> str:
    """Return reusable ArcGIS Pro MCP operational workflows (SKILLS.md)."""
    return _load_root_markdown("SKILLS.md")
