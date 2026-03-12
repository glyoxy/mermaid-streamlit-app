from __future__ import annotations

from .base import HandlerContext, PrefixHandler
from ..types import MermaidType


class MindmapHandler(PrefixHandler):
    mermaid_type = MermaidType.MINDMAP
    first_line_prefixes = ("mindmap",)
    tips = (
        "Start with one clear root and 3-7 first-level branches.",
        "Use indentation depth sparingly; very deep trees are hard to scan.",
        "Use short nouns for nodes and move detail to notes.",
    )
    diagnostic_hints = (
        "Mindmap clarity drops quickly beyond 4 depth levels.",
        "Use sibling balancing to avoid one-sided trees.",
    )
    snippets = {
        "Mindmap Branch Starter": "  Root\n    Branch A\n      Detail A1\n    Branch B\n",
    }

    def lint(self, context: HandlerContext) -> list[str]:
        warnings: list[str] = []
        lines = context.semantic_lines
        if len(lines) < 2:
            warnings.append("Mindmap: add a root node under `mindmap`.")
        lower_lines = [item.lower() for item in lines]
        if all(line.startswith("mindmap") or line.startswith("root") for line in lower_lines):
            warnings.append("Mindmap: add child branches under the root node.")
        return warnings


HANDLER = MindmapHandler()
