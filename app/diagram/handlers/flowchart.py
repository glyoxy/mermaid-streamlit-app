from __future__ import annotations

from .base import PrefixHandler
from ..types import MermaidType


class FlowchartHandler(PrefixHandler):
    mermaid_type = MermaidType.FLOWCHART
    first_line_prefixes = ("flowchart", "graph")


HANDLER = FlowchartHandler()
