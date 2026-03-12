from __future__ import annotations

from .base import HandlerContext, PrefixHandler
from ..types import MermaidType


class RadarHandler(PrefixHandler):
    mermaid_type = MermaidType.RADAR
    first_line_prefixes = ("radar-beta", "radar")
    tips = (
        "Use a small set of dimensions with clear measurement semantics.",
        "Keep scale assumptions explicit and consistent.",
        "Limit series count to preserve readability.",
    )
    diagnostic_hints = (
        "Radar charts become hard to read when too many series overlap.",
        "Axis naming should be unambiguous for cross-team interpretation.",
    )
    snippets = {
        "Radar Axis Starter": "  axis Quality,Speed,Safety,Cost\n  series Baseline,3,4,4,2\n",
    }

    def lint(self, context: HandlerContext) -> list[str]:
        warnings: list[str] = []
        lower = "\n".join(context.semantic_lines).lower()
        if "axis" not in lower:
            warnings.append("Radar: add an `axis` definition.")
        if "series" not in lower:
            warnings.append("Radar: add at least one `series` entry.")
        return warnings


HANDLER = RadarHandler()
