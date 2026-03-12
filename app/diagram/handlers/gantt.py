from __future__ import annotations

from .base import PrefixHandler
from ..types import MermaidType


class GanttHandler(PrefixHandler):
    mermaid_type = MermaidType.GANTT
    first_line_prefixes = ("gantt",)


HANDLER = GanttHandler()
