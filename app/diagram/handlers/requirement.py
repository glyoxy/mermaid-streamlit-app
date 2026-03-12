from __future__ import annotations

from .base import HandlerContext, PrefixHandler
from ..types import MermaidType


class RequirementHandler(PrefixHandler):
    mermaid_type = MermaidType.REQUIREMENT
    first_line_prefixes = ("requirementdiagram",)
    tips = (
        "Use stable requirement IDs and short descriptive text.",
        "Model containment and derivation relationships explicitly.",
        "Keep requirement types consistent across the diagram.",
    )
    diagnostic_hints = (
        "Requirement diagrams are strongest when IDs and traceability links are explicit.",
        "Avoid free-text-only requirements without identifiers.",
    )
    snippets = {
        "Requirement Block Starter": "  requirement R1 {\n    id: REQ-001\n    text: System shall validate input\n    risk: medium\n    verifymethod: test\n  }\n",
    }

    def lint(self, context: HandlerContext) -> list[str]:
        warnings: list[str] = []
        lower = "\n".join(context.semantic_lines).lower()
        if "requirement " not in lower:
            warnings.append("Requirement: add at least one `requirement` block.")
        if "id:" not in lower:
            warnings.append("Requirement: include `id:` fields for traceability.")
        return warnings


HANDLER = RequirementHandler()
