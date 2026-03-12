from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field

try:
    from ..types import MermaidType
except ImportError:
    from diagram.types import MermaidType


@dataclass(frozen=True)
class HandlerContext:
    semantic_lines: list[str]
    raw_source: str
    domain_mode: str


class DiagramTypeHandler(ABC):
    mermaid_type: MermaidType = MermaidType.UNKNOWN
    first_line_prefixes: tuple[str, ...] = ()
    tips: tuple[str, ...] = ()
    diagnostic_hints: tuple[str, ...] = ()
    snippets: dict[str, str] = {}

    @abstractmethod
    def detect(self, first_line: str, source: str) -> bool:
        raise NotImplementedError

    def lint(self, context: HandlerContext) -> list[str]:
        return []

    def tips_list(self) -> list[str]:
        return list(self.tips)

    def diagnostics_list(self) -> list[str]:
        return list(self.diagnostic_hints)

    def snippet_map(self) -> dict[str, str]:
        return dict(self.snippets)


class PrefixHandler(DiagramTypeHandler):
    def detect(self, first_line: str, source: str) -> bool:
        cleaned = first_line.strip().lower()
        if not cleaned:
            return False
        return any(cleaned.startswith(prefix) for prefix in self.first_line_prefixes)
