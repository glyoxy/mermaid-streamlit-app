from __future__ import annotations

from .base import HandlerContext, PrefixHandler
from ..types import MermaidType


class QuadrantHandler(PrefixHandler):
    mermaid_type = MermaidType.QUADRANT
    first_line_prefixes = ("quadrantchart",)
    tips = (
        "Define `x-axis` and `y-axis` labels to make tradeoffs explicit.",
        "Use concise item labels and avoid overloading a single quadrant.",
        "Add quadrant labels for decision context.",
    )
    diagnostic_hints = (
        "Quadrant charts should make axis meaning explicit at a glance.",
        "If labels overlap, reduce item text length.",
    )
    snippets = {
        "Quadrant Axes Starter": "  x-axis Low Effort --> High Effort\n  y-axis Low Value --> High Value\n",
    }

    def lint(self, context: HandlerContext) -> list[str]:
        warnings: list[str] = []
        lower = "\n".join(context.semantic_lines).lower()
        if "x-axis" not in lower:
            warnings.append("Quadrant: add an `x-axis` definition.")
        if "y-axis" not in lower:
            warnings.append("Quadrant: add a `y-axis` definition.")
        if "quadrant-1" not in lower and "quadrant 1" not in lower:
            warnings.append("Quadrant: add quadrant labels (for example `quadrant-1`).")
        return warnings


HANDLER = QuadrantHandler()
