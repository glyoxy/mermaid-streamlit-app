from __future__ import annotations

from dataclasses import dataclass

try:
    from ..renderer import RenderRequest, RenderResult
except ImportError:
    from renderer import RenderRequest, RenderResult


@dataclass(frozen=True)
class RenderIntent:
    intent_id: int
    revision: int
    reason: str
    created_at: float
    debounce_until: float
    force: bool
    source_hash: str
    config_hash: str
    render_key: str


@dataclass(frozen=True)
class RenderJob:
    owner_id: str
    job_id: int
    intent_id: int
    revision: int
    render_key: str
    request: RenderRequest
    created_at: float


@dataclass(frozen=True)
class WorkerResult:
    owner_id: str
    job_id: int
    intent_id: int
    revision: int
    render_key: str
    result: RenderResult
    completed_at: float
