from __future__ import annotations

from .base import PrefixHandler
from ..types import MermaidType


class SequenceHandler(PrefixHandler):
    mermaid_type = MermaidType.SEQUENCE
    first_line_prefixes = ("sequencediagram",)


HANDLER = SequenceHandler()
