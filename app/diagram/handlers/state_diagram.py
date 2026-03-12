from __future__ import annotations

from .base import PrefixHandler
from ..types import MermaidType


class StateDiagramHandler(PrefixHandler):
    mermaid_type = MermaidType.STATE_DIAGRAM
    first_line_prefixes = ("statediagram",)


HANDLER = StateDiagramHandler()
