from __future__ import annotations

from .base import HandlerContext, PrefixHandler
from ..types import MermaidType


class XYChartHandler(PrefixHandler):
    mermaid_type = MermaidType.XYCHART
    first_line_prefixes = ("xychart", "xychart-beta")
    tips = (
        "Define both x-axis and y-axis semantics explicitly.",
        "Use line/bar series names that match domain metrics.",
        "Keep category count reasonable for readability.",
    )
    diagnostic_hints = (
        "XY charts should expose units in axis labels where possible.",
        "Large category sets are better split into focused charts.",
    )
    snippets = {
        "XYChart Starter": "  title Throughput Trend\n  x-axis [Mon, Tue, Wed, Thu, Fri]\n  y-axis Requests 0 --> 500\n  line [120, 180, 240, 260, 300]\n",
    }

    def lint(self, context: HandlerContext) -> list[str]:
        warnings: list[str] = []
        lower = "\n".join(context.semantic_lines).lower()
        if "x-axis" not in lower:
            warnings.append("XYChart: add an `x-axis` declaration.")
        if "y-axis" not in lower:
            warnings.append("XYChart: add a `y-axis` declaration.")
        if "line " not in lower and "bar " not in lower:
            warnings.append("XYChart: add at least one `line` or `bar` series.")
        return warnings


HANDLER = XYChartHandler()
