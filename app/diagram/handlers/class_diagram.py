from __future__ import annotations

from .base import PrefixHandler
from ..types import MermaidType


class ClassDiagramHandler(PrefixHandler):
    mermaid_type = MermaidType.CLASS_DIAGRAM
    first_line_prefixes = ("classdiagram",)


HANDLER = ClassDiagramHandler()
