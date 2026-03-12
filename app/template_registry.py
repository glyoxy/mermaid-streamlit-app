from __future__ import annotations

import json
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

try:
    from .diagram.types import MermaidType
except ImportError:
    from diagram.types import MermaidType

DOMAIN_MODES = [
    "General Mermaid",
    "Clinical Pathway",
    "Laboratory Workflow",
    "AI System",
    "PKM Architecture",
    "Governance / Risk",
    "Project Timeline",
]
DEFAULT_DOMAIN_MODE = DOMAIN_MODES[0]
TEMPLATE_FILE = Path(__file__).resolve().parent / "templates.json"
SUPPORTED_TEMPLATE_DIAGRAM_TYPES = {item.value for item in MermaidType}

MODE_GUIDANCE: dict[str, list[str]] = {
    "General Mermaid": [
        "Use this mode for custom Mermaid authoring with no domain constraints.",
        "Start from a template if you want quicker structure.",
    ],
    "Clinical Pathway": [
        "Model start point, assessment, decision, treatment, and follow-up explicitly.",
        "Keep decision node labels short and outcome-specific.",
    ],
    "Laboratory Workflow": [
        "Separate pre-analytical, analytical, and post-analytical sections.",
        "Show escalation points for incidents and governance review.",
    ],
    "AI System": [
        "Include data sources, storage, orchestration, interfaces, and outputs.",
        "Model feedback loops for post-deployment improvement.",
    ],
    "PKM Architecture": [
        "Show ingest, transform, index, retrieval, and execution paths.",
        "Keep local storage and sync boundaries explicit.",
    ],
    "Governance / Risk": [
        "Include triage, escalation threshold, review body, and closure actions.",
        "Capture ownership and approval checkpoints clearly.",
    ],
    "Project Timeline": [
        "Prefer `gantt` diagrams and keep milestones obvious.",
        "Use sections to separate workstreams and governance checkpoints.",
    ],
}


@dataclass(frozen=True)
class TemplateDefinition:
    template_id: str
    name: str
    domain_mode: str
    diagram_type: str
    description: str
    source: str
    tags: tuple[str, ...]


def _template_source(entry: dict[str, object]) -> str:
    source = str(entry.get("source", "")).strip()
    if source:
        return source
    source_lines = entry.get("source_lines", [])
    if not isinstance(source_lines, list):
        return ""
    return "\n".join(str(line) for line in source_lines).strip()


def _normalize_entry(entry: dict[str, object]) -> TemplateDefinition:
    template_id = str(entry.get("id", "")).strip()
    name = str(entry.get("name", "")).strip()
    domain_mode = str(entry.get("domain_mode", DEFAULT_DOMAIN_MODE)).strip() or DEFAULT_DOMAIN_MODE
    diagram_type = str(entry.get("diagram_type", "flowchart")).strip() or "flowchart"
    if diagram_type not in SUPPORTED_TEMPLATE_DIAGRAM_TYPES:
        diagram_type = MermaidType.UNKNOWN.value
    description = str(entry.get("description", "")).strip()
    source = _template_source(entry)
    raw_tags = entry.get("tags", [])
    tags = tuple(str(tag).strip() for tag in raw_tags if str(tag).strip()) if isinstance(raw_tags, list) else ()

    if not template_id or not name or not source:
        raise ValueError(f"Invalid template definition: id/name/source required ({entry})")

    if domain_mode not in DOMAIN_MODES:
        domain_mode = DEFAULT_DOMAIN_MODE

    return TemplateDefinition(
        template_id=template_id,
        name=name,
        domain_mode=domain_mode,
        diagram_type=diagram_type,
        description=description,
        source=source,
        tags=tags,
    )


def _load_catalog(path: Path) -> list[TemplateDefinition]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    raw_templates = payload.get("templates", payload) if isinstance(payload, dict) else payload
    if not isinstance(raw_templates, list):
        raise ValueError("Template catalog must be a list or {'templates': [...]} object.")
    templates = [_normalize_entry(entry) for entry in raw_templates if isinstance(entry, dict)]
    templates.sort(key=lambda item: (DOMAIN_MODES.index(item.domain_mode), item.name.lower()))
    return templates


@lru_cache(maxsize=1)
def _cached_default_catalog() -> tuple[TemplateDefinition, ...]:
    return tuple(_load_catalog(TEMPLATE_FILE))


def load_template_catalog(path: Path | None = None) -> list[TemplateDefinition]:
    if path is None:
        return list(_cached_default_catalog())
    return _load_catalog(path)


def templates_for_mode(
    domain_mode: str,
    catalog: list[TemplateDefinition] | None = None,
) -> list[TemplateDefinition]:
    templates = catalog or load_template_catalog()
    return [template for template in templates if template.domain_mode == domain_mode]


def get_template_by_id(
    template_id: str,
    catalog: list[TemplateDefinition] | None = None,
) -> TemplateDefinition | None:
    templates = catalog or load_template_catalog()
    for template in templates:
        if template.template_id == template_id:
            return template
    return None


def mode_guidance(domain_mode: str) -> list[str]:
    return MODE_GUIDANCE.get(domain_mode, MODE_GUIDANCE[DEFAULT_DOMAIN_MODE])
