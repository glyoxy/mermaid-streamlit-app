from __future__ import annotations

from .base import HandlerContext, PrefixHandler
from ..types import MermaidType


class KanbanHandler(PrefixHandler):
    mermaid_type = MermaidType.KANBAN
    first_line_prefixes = ("kanban",)
    tips = (
        "Define clear lane names for work-state transitions.",
        "Keep card titles brief and action-oriented.",
        "Use lane order to reflect process flow.",
    )
    diagnostic_hints = (
        "Kanban diagrams should show explicit progression between lanes.",
        "Avoid overpopulating a single lane in one view.",
    )
    snippets = {
        "Kanban Lane Starter": "  Backlog\n    [Define scope]\n  In Progress\n    [Implement feature]\n  Done\n    [Release]\n",
    }

    def lint(self, context: HandlerContext) -> list[str]:
        warnings: list[str] = []
        lines = context.semantic_lines[1:]
        lane_like = [line for line in lines if line and not line.startswith("[")]
        if len(lane_like) < 2:
            warnings.append("Kanban: define at least two lanes.")
        if not any("[" in line and "]" in line for line in lines):
            warnings.append("Kanban: add at least one card item.")
        return warnings


HANDLER = KanbanHandler()
