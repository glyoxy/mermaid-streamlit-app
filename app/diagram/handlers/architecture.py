from __future__ import annotations

from .base import HandlerContext, PrefixHandler
from ..types import MermaidType


class ArchitectureHandler(PrefixHandler):
    mermaid_type = MermaidType.ARCHITECTURE
    first_line_prefixes = ("architecture-beta", "architecture")
    tips = (
        "Group related services into bounded domains.",
        "Show interface direction and protocol at integration boundaries.",
        "Separate runtime and data plane concerns when possible.",
    )
    diagnostic_hints = (
        "Architecture diagrams should highlight boundaries, not every implementation detail.",
        "Label critical dependencies and bottlenecks clearly.",
    )
    snippets = {
        "Architecture Service Starter": "  group app(cloud)[Application]\n  service api(server)[API] in app\n  service db(database)[Database] in app\n  api:R --> L:db\n",
    }

    def lint(self, context: HandlerContext) -> list[str]:
        warnings: list[str] = []
        lower = "\n".join(context.semantic_lines).lower()
        if "service " not in lower:
            warnings.append("Architecture: add at least one `service` declaration.")
        if "group " not in lower:
            warnings.append("Architecture: consider `group` declarations for boundaries.")
        return warnings


HANDLER = ArchitectureHandler()
