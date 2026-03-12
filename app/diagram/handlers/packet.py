from __future__ import annotations

from .base import HandlerContext, PrefixHandler
from ..types import MermaidType


class PacketHandler(PrefixHandler):
    mermaid_type = MermaidType.PACKET
    first_line_prefixes = ("packet", "packet-beta")
    tips = (
        "Use packet headers and fields with consistent naming.",
        "Represent protocol hierarchy from outer to inner payload.",
        "Keep field-level detail focused on the analysis goal.",
    )
    diagnostic_hints = (
        "Packet diagrams are easier to consume when field names follow protocol specs.",
        "Avoid encoding every optional field in one diagram.",
    )
    snippets = {
        "Packet Field Starter": "  Packet Ethernet {\n    field dst_mac\n    field src_mac\n    field ether_type\n  }\n",
    }

    def lint(self, context: HandlerContext) -> list[str]:
        warnings: list[str] = []
        lower = "\n".join(context.semantic_lines).lower()
        if "packet " not in lower:
            warnings.append("Packet: add at least one `Packet` block.")
        if "field " not in lower:
            warnings.append("Packet: add `field` definitions inside packet blocks.")
        return warnings


HANDLER = PacketHandler()
