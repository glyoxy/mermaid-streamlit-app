from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class DocumentState:
    source: str = ""
    diagram_type: str = "unknown"
    warnings: list[str] = field(default_factory=list)
    line_count: int = 0
    char_count: int = 0


@dataclass
class ProjectState:
    name: str = "untitled-diagram"
    notes: str = ""
    domain_mode: str = "General Mermaid"
    selected_template_id: str = ""
    created: str = ""
    modified: str = ""
    output_format: str = "svg"
    export_preset: str = "Custom"
    theme: str = "default"
    render_scale: float = 3.0
    transparent_background: bool = False
    theme_variables_text: str = "{}"
    last_loaded_project_path: str = ""


@dataclass
class RenderState:
    rendered_output_bytes: bytes | None = None
    rendered_output_name: str | None = None
    rendered_key: str | None = None
    status: str = "idle"
    queue_state: dict[str, object] = field(default_factory=dict)
    error: str | None = None
    stdout: str = ""
    stderr: str = ""
    render_ms: float | None = None
    cache_hit: bool = False
    highres_png_bytes: bytes | None = None
    export_bundle_bytes: bytes | None = None
    export_bundle_name: str | None = None


@dataclass
class UIState:
    preview_zoom: int = 100
    fit_to_width: bool = False
    editor_backend: str = "text_area"
    ace_available: bool = False
    editor_revision: int = 0
    live_preview: bool = True
    debounce_ms: int = 600
    close_requested: bool = False
    render_notice: str | None = None
    auto_open_preview: bool = False
    last_preview_opened_key: str | None = None
    is_large_diagram: bool = False


@dataclass
class HistoryState:
    history: list[str] = field(default_factory=list)
    history_index: int = 0
    last_change_ts: float = 0.0
    last_autosave_hash: str = ""
    last_autosave_ts: float = 0.0


@dataclass
class DiagnosticsState:
    environment_status: Any = None


@dataclass
class AppState:
    document: DocumentState = field(default_factory=DocumentState)
    project: ProjectState = field(default_factory=ProjectState)
    render: RenderState = field(default_factory=RenderState)
    ui: UIState = field(default_factory=UIState)
    history: HistoryState = field(default_factory=HistoryState)
    diagnostics: DiagnosticsState = field(default_factory=DiagnosticsState)
