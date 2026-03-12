from __future__ import annotations

from .base import HandlerContext, PrefixHandler
from ..types import MermaidType


class TimelineHandler(PrefixHandler):
    mermaid_type = MermaidType.TIMELINE
    first_line_prefixes = ("timeline",)
    tips = (
        "Use `title` to anchor the narrative context.",
        "Group related events with `section` blocks.",
        "Keep event labels short and include key dates in text.",
    )
    diagnostic_hints = (
        "Timeline diagrams read best in left-to-right flow with concise milestones.",
        "If dense, split by quarter or workstream using sections.",
    )
    snippets = {
        "Timeline Section Starter": "section Planning\n  Kickoff : 2026-03-01\n",
    }

    def lint(self, context: HandlerContext) -> list[str]:
        warnings: list[str] = []
        lower = "\n".join(context.semantic_lines).lower()
        if "title" not in lower:
            warnings.append("Timeline: add a `title` line for readability.")
        if "section" not in lower:
            warnings.append("Timeline: consider `section` blocks to group events.")
        return warnings


HANDLER = TimelineHandler()
