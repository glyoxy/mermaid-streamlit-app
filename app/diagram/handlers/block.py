from __future__ import annotations

from .base import HandlerContext, PrefixHandler
from ..types import MermaidType


class BlockHandler(PrefixHandler):
    mermaid_type = MermaidType.BLOCK
    first_line_prefixes = ("block-beta", "block")
    tips = (
        "Define blocks with explicit boundaries and labels.",
        "Use block nesting only when it conveys architecture layers.",
        "Keep labels concise and domain-oriented.",
    )
    diagnostic_hints = (
        "Block diagrams benefit from consistent naming conventions.",
        "Flatten overly nested structures for readability.",
    )
    snippets = {
        "Block Diagram Starter": "  block \"Ingestion\" {\n    A[Source]\n    B[Parser]\n  }\n",
    }

    def lint(self, context: HandlerContext) -> list[str]:
        warnings: list[str] = []
        lower = "\n".join(context.semantic_lines).lower()
        if "block " not in lower and "{" not in lower:
            warnings.append("Block: add at least one `block` section.")
        return warnings


HANDLER = BlockHandler()
