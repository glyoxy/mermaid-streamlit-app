from __future__ import annotations

from .base import HandlerContext, PrefixHandler
from ..types import MermaidType


class SankeyHandler(PrefixHandler):
    mermaid_type = MermaidType.SANKEY
    first_line_prefixes = ("sankey", "sankey-beta")
    tips = (
        "Use consistent source/target labels to avoid duplicate nodes.",
        "Ensure link values are numeric and comparable.",
        "Group flows by stage for readability.",
    )
    diagnostic_hints = (
        "Sankey quality depends on clean source-target naming consistency.",
        "Large value ranges may visually dominate weaker but important flows.",
    )
    snippets = {
        "Sankey Link Starter": "  Source,Target,10\n  Target,Outcome,7\n",
    }

    def lint(self, context: HandlerContext) -> list[str]:
        warnings: list[str] = []
        data_lines = [line for line in context.semantic_lines[1:] if line and not line.lower().startswith("title")]
        if not data_lines:
            warnings.append("Sankey: add data lines in `source,target,value` format.")
            return warnings
        if not any("," in line for line in data_lines):
            warnings.append("Sankey: expected comma-separated flow rows.")
        if any(line.count(",") < 2 for line in data_lines if "," in line):
            warnings.append("Sankey: each row should include source, target, and value.")
        return warnings


HANDLER = SankeyHandler()
