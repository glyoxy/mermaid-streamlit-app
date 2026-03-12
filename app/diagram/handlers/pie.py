from __future__ import annotations

from .base import PrefixHandler
from ..types import MermaidType


class PieHandler(PrefixHandler):
    mermaid_type = MermaidType.PIE
    first_line_prefixes = ("pie",)


HANDLER = PieHandler()
