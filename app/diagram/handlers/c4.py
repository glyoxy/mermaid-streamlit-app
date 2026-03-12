from __future__ import annotations

from .base import HandlerContext, PrefixHandler
from ..types import MermaidType


class C4Handler(PrefixHandler):
    mermaid_type = MermaidType.C4
    first_line_prefixes = ("c4context", "c4container", "c4component", "c4dynamic", "c4deployment")
    tips = (
        "Pick the correct C4 level (`Context`, `Container`, `Component`, `Dynamic`, `Deployment`).",
        "Keep relationships directional and concise.",
        "Use consistent actor/system naming across levels.",
    )
    diagnostic_hints = (
        "C4 diagrams are most useful when each level stays scoped and uncluttered.",
        "Avoid mixing multiple C4 abstraction levels in one diagram.",
    )
    snippets = {
        "C4 Relationship Starter": "Rel(User, App, \"Uses\", \"HTTPS\")\n",
    }

    def lint(self, context: HandlerContext) -> list[str]:
        warnings: list[str] = []
        lower = "\n".join(context.semantic_lines).lower()
        if "rel(" not in lower and "rel_" not in lower:
            warnings.append("C4: add at least one `Rel(...)` relationship.")
        if not any(token in lower for token in ("person(", "system(", "container(", "component(")):
            warnings.append("C4: add core elements such as Person/System/Container/Component.")
        return warnings


HANDLER = C4Handler()
