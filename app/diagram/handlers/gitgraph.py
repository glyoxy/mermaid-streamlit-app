from __future__ import annotations

from .base import HandlerContext, PrefixHandler
from ..types import MermaidType


class GitGraphHandler(PrefixHandler):
    mermaid_type = MermaidType.GITGRAPH
    first_line_prefixes = ("gitgraph",)
    tips = (
        "Use branch names that match your actual workflow.",
        "Annotate significant commits with short tags/messages.",
        "Show merges and cherry-picks only where they add clarity.",
    )
    diagnostic_hints = (
        "Git graph readability depends on branch naming and minimal noise.",
        "Large release histories should be split by milestone.",
    )
    snippets = {
        "GitGraph Starter": "  commit id: \"init\"\n  branch feature-x\n  checkout feature-x\n  commit id: \"feature\"\n  checkout main\n  merge feature-x\n",
    }

    def lint(self, context: HandlerContext) -> list[str]:
        warnings: list[str] = []
        lower = "\n".join(context.semantic_lines).lower()
        if "commit" not in lower:
            warnings.append("GitGraph: add at least one `commit` node.")
        if "branch" not in lower:
            warnings.append("GitGraph: consider explicit `branch` declarations.")
        return warnings


HANDLER = GitGraphHandler()
