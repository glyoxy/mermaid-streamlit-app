from __future__ import annotations

from dataclasses import dataclass
import re

try:
    from ..presets import tips_for_diagram
    from ..validation import run_validation
    from .handlers.base import HandlerContext
    from .handlers.architecture import HANDLER as ARCHITECTURE_HANDLER
    from .handlers.block import HANDLER as BLOCK_HANDLER
    from .handlers.c4 import HANDLER as C4_HANDLER
    from .handlers.class_diagram import HANDLER as CLASS_HANDLER
    from .handlers.er import HANDLER as ER_HANDLER
    from .handlers.flowchart import HANDLER as FLOWCHART_HANDLER
    from .handlers.gantt import HANDLER as GANTT_HANDLER
    from .handlers.gitgraph import HANDLER as GITGRAPH_HANDLER
    from .handlers.journey import HANDLER as JOURNEY_HANDLER
    from .handlers.kanban import HANDLER as KANBAN_HANDLER
    from .handlers.mindmap import HANDLER as MINDMAP_HANDLER
    from .handlers.packet import HANDLER as PACKET_HANDLER
    from .handlers.pie import HANDLER as PIE_HANDLER
    from .handlers.quadrant import HANDLER as QUADRANT_HANDLER
    from .handlers.radar import HANDLER as RADAR_HANDLER
    from .handlers.requirement import HANDLER as REQUIREMENT_HANDLER
    from .handlers.sankey import HANDLER as SANKEY_HANDLER
    from .handlers.sequence import HANDLER as SEQUENCE_HANDLER
    from .handlers.state_diagram import HANDLER as STATE_HANDLER
    from .handlers.timeline import HANDLER as TIMELINE_HANDLER
    from .handlers.xychart import HANDLER as XYCHART_HANDLER
    from .types import DiagramAnalysis, MermaidType
except ImportError:
    from presets import tips_for_diagram
    from validation import run_validation
    from diagram.handlers.base import HandlerContext
    from diagram.handlers.architecture import HANDLER as ARCHITECTURE_HANDLER
    from diagram.handlers.block import HANDLER as BLOCK_HANDLER
    from diagram.handlers.c4 import HANDLER as C4_HANDLER
    from diagram.handlers.class_diagram import HANDLER as CLASS_HANDLER
    from diagram.handlers.er import HANDLER as ER_HANDLER
    from diagram.handlers.flowchart import HANDLER as FLOWCHART_HANDLER
    from diagram.handlers.gantt import HANDLER as GANTT_HANDLER
    from diagram.handlers.gitgraph import HANDLER as GITGRAPH_HANDLER
    from diagram.handlers.journey import HANDLER as JOURNEY_HANDLER
    from diagram.handlers.kanban import HANDLER as KANBAN_HANDLER
    from diagram.handlers.mindmap import HANDLER as MINDMAP_HANDLER
    from diagram.handlers.packet import HANDLER as PACKET_HANDLER
    from diagram.handlers.pie import HANDLER as PIE_HANDLER
    from diagram.handlers.quadrant import HANDLER as QUADRANT_HANDLER
    from diagram.handlers.radar import HANDLER as RADAR_HANDLER
    from diagram.handlers.requirement import HANDLER as REQUIREMENT_HANDLER
    from diagram.handlers.sankey import HANDLER as SANKEY_HANDLER
    from diagram.handlers.sequence import HANDLER as SEQUENCE_HANDLER
    from diagram.handlers.state_diagram import HANDLER as STATE_HANDLER
    from diagram.handlers.timeline import HANDLER as TIMELINE_HANDLER
    from diagram.handlers.xychart import HANDLER as XYCHART_HANDLER
    from diagram.types import DiagramAnalysis, MermaidType


@dataclass(frozen=True)
class AnalyzerConfig:
    enable_domain_warnings: bool = True


LEGACY_TIP_KEY_MAP: dict[MermaidType, str] = {
    MermaidType.FLOWCHART: "flowchart",
    MermaidType.SEQUENCE: "sequence",
    MermaidType.CLASS_DIAGRAM: "class",
    MermaidType.STATE_DIAGRAM: "state",
    MermaidType.ER: "er",
    MermaidType.GANTT: "gantt",
    MermaidType.PIE: "pie",
    MermaidType.JOURNEY: "journey",
    MermaidType.TIMELINE: "timeline",
    MermaidType.MINDMAP: "mindmap",
    MermaidType.QUADRANT: "quadrant",
    MermaidType.SANKEY: "sankey",
    MermaidType.REQUIREMENT: "requirement",
    MermaidType.C4: "c4",
    MermaidType.KANBAN: "kanban",
    MermaidType.PACKET: "packet",
    MermaidType.GITGRAPH: "gitgraph",
    MermaidType.BLOCK: "block",
    MermaidType.ARCHITECTURE: "architecture",
    MermaidType.RADAR: "radar",
    MermaidType.XYCHART: "xychart",
}


class DiagramAnalyzer:
    def __init__(self, config: AnalyzerConfig | None = None) -> None:
        self.config = config or AnalyzerConfig()
        self.handlers = [
            FLOWCHART_HANDLER,
            SEQUENCE_HANDLER,
            CLASS_HANDLER,
            STATE_HANDLER,
            ER_HANDLER,
            GANTT_HANDLER,
            PIE_HANDLER,
            JOURNEY_HANDLER,
            TIMELINE_HANDLER,
            MINDMAP_HANDLER,
            QUADRANT_HANDLER,
            SANKEY_HANDLER,
            REQUIREMENT_HANDLER,
            C4_HANDLER,
            KANBAN_HANDLER,
            PACKET_HANDLER,
            GITGRAPH_HANDLER,
            BLOCK_HANDLER,
            ARCHITECTURE_HANDLER,
            RADAR_HANDLER,
            XYCHART_HANDLER,
        ]

    @staticmethod
    def _extract_fenced_mermaid(source: str) -> str:
        pattern = re.compile(r"(?P<fence>`{3,}|~{3,})\s*mermaid\s*\n(?P<body>.*?)(?P=fence)", re.IGNORECASE | re.DOTALL)
        match = pattern.search(source)
        if not match:
            return source
        return match.group("body")

    @staticmethod
    def _semantic_lines(source: str) -> list[str]:
        candidate = DiagramAnalyzer._extract_fenced_mermaid(source)
        lines: list[str] = []
        in_directive = False
        for raw in candidate.splitlines():
            stripped = raw.strip()
            if not stripped:
                continue
            if in_directive:
                if "}%%" in stripped:
                    in_directive = False
                continue
            if stripped.startswith("%%{"):
                if "}%%" not in stripped:
                    in_directive = True
                continue
            if stripped.startswith("%%"):
                continue
            lines.append(stripped)
        return lines

    @staticmethod
    def _first_non_empty_line(source: str) -> str:
        semantic = DiagramAnalyzer._semantic_lines(source)
        if not semantic:
            return ""
        return semantic[0]

    def detect_type(self, source: str) -> MermaidType:
        semantic_lines = self._semantic_lines(source)
        first_line = semantic_lines[0].lower() if semantic_lines else ""
        for handler in self.handlers:
            if handler.detect(first_line, "\n".join(semantic_lines) if semantic_lines else source):
                return handler.mermaid_type
        return MermaidType.UNKNOWN

    def analyze(self, source: str, domain_mode: str) -> DiagramAnalysis:
        semantic_lines = self._semantic_lines(source)
        first_line = semantic_lines[0] if semantic_lines else ""
        mermaid_type = self.detect_type(source)
        handler = next((item for item in self.handlers if item.mermaid_type == mermaid_type), None)
        legacy_type = LEGACY_TIP_KEY_MAP.get(mermaid_type, "unknown")
        warnings = run_validation(source, domain_mode, legacy_type)
        if handler is not None:
            warnings.extend(
                handler.lint(
                    HandlerContext(
                        semantic_lines=semantic_lines,
                        raw_source=source,
                        domain_mode=domain_mode,
                    )
                )
            )
        tips = handler.tips_list() if handler is not None and handler.tips_list() else tips_for_diagram(legacy_type)
        snippets = handler.snippet_map() if handler is not None else {}
        diagnostic_hints = handler.diagnostics_list() if handler is not None else []
        if not diagnostic_hints:
            diagnostic_hints = ["Use short labels and split large diagrams for readability."]
        dedup_warnings = list(dict.fromkeys(warnings))
        return DiagramAnalysis(
            mermaid_type=mermaid_type,
            warnings=dedup_warnings,
            tips=tips,
            snippets=snippets,
            diagnostic_hints=diagnostic_hints,
            first_line=first_line,
        )
