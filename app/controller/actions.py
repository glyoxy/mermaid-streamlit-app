from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class RenderEntrypoint:
    source: str
    output_format: str
    theme: str
    scale: float
    transparent_background: bool
    live_preview: bool
    manual_render: bool
    debounce_ms: int
    last_change_ts: float
    is_large_diagram: bool
    rendered_key: str | None
    rendered_output_exists: bool


@dataclass(frozen=True)
class ProjectEntrypoint:
    loaded_path: str = ""


@dataclass(frozen=True)
class ExportEntrypoint:
    project_name: str
    domain_mode: str
    export_preset: str

