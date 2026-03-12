from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class MermaidType(str, Enum):
    UNKNOWN = "unknown"
    FLOWCHART = "flowchart"
    SEQUENCE = "sequence"
    CLASS_DIAGRAM = "class"
    STATE_DIAGRAM = "state"
    ER = "er"
    GANTT = "gantt"
    PIE = "pie"
    JOURNEY = "journey"
    TIMELINE = "timeline"
    MINDMAP = "mindmap"
    QUADRANT = "quadrant"
    SANKEY = "sankey"
    REQUIREMENT = "requirement"
    C4 = "c4"
    KANBAN = "kanban"
    PACKET = "packet"
    GITGRAPH = "gitgraph"
    BLOCK = "block"
    ARCHITECTURE = "architecture"
    RADAR = "radar"
    XYCHART = "xychart"


@dataclass(frozen=True)
class DiagramAnalysis:
    mermaid_type: MermaidType
    warnings: list[str]
    tips: list[str]
    snippets: dict[str, str]
    diagnostic_hints: list[str]
    first_line: str
