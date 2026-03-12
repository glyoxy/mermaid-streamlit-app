from __future__ import annotations

from .base import PrefixHandler
from ..types import MermaidType


class ERHandler(PrefixHandler):
    mermaid_type = MermaidType.ER
    first_line_prefixes = ("erdiagram",)


HANDLER = ERHandler()
