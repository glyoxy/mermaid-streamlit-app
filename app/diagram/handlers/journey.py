from __future__ import annotations

from .base import PrefixHandler
from ..types import MermaidType


class JourneyHandler(PrefixHandler):
    mermaid_type = MermaidType.JOURNEY
    first_line_prefixes = ("journey",)


HANDLER = JourneyHandler()
