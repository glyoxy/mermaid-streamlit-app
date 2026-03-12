from __future__ import annotations

from dataclasses import asdict, dataclass
from enum import Enum
import hashlib
import json


class RenderStatus(str, Enum):
    IDLE = "idle"
    PENDING = "pending"
    DEBOUNCING = "debouncing"
    READY = "ready"
    RENDERING = "rendering"
    CANCEL_REQUESTED = "cancel_requested"
    SUPERSEDED = "superseded"
    SUCCESS = "success"
    ERROR = "error"
    PARSE_ERROR = "parse_error"


@dataclass
class RenderIntent:
    intent_id: int
    reason: str
    created_at: float
    debounce_until: float
    force: bool
    source_hash: str
    config_hash: str


@dataclass
class RenderQueueState:
    status: str = RenderStatus.IDLE.value
    last_intent_id: int = 0
    pending: RenderIntent | None = None
    last_seen_source_hash: str = ""
    last_seen_config_hash: str = ""
    next_poll_at: float = 0.0
    last_rendered_key: str = ""
    last_error: str = ""
    active_intent_id: int = 0
    active_render_key: str = ""
    active_started_at: float = 0.0
    cancel_requested_intent_id: int = 0
    last_superseded_intent_id: int = 0
    last_completed_intent_id: int = 0

    @classmethod
    def from_dict(cls, payload: dict[str, object] | None) -> RenderQueueState:
        if not payload:
            return cls()
        pending_payload = payload.get("pending")
        pending: RenderIntent | None = None
        if isinstance(pending_payload, dict):
            pending = RenderIntent(
                intent_id=int(pending_payload.get("intent_id", 0)),
                reason=str(pending_payload.get("reason", "live")),
                created_at=float(pending_payload.get("created_at", 0.0)),
                debounce_until=float(pending_payload.get("debounce_until", 0.0)),
                force=bool(pending_payload.get("force", False)),
                source_hash=str(pending_payload.get("source_hash", "")),
                config_hash=str(pending_payload.get("config_hash", "")),
            )
        return cls(
            status=str(payload.get("status", RenderStatus.IDLE.value)),
            last_intent_id=int(payload.get("last_intent_id", 0)),
            pending=pending,
            last_seen_source_hash=str(payload.get("last_seen_source_hash", "")),
            last_seen_config_hash=str(payload.get("last_seen_config_hash", "")),
            next_poll_at=float(payload.get("next_poll_at", 0.0)),
            last_rendered_key=str(payload.get("last_rendered_key", "")),
            last_error=str(payload.get("last_error", "")),
            active_intent_id=int(payload.get("active_intent_id", 0)),
            active_render_key=str(payload.get("active_render_key", "")),
            active_started_at=float(payload.get("active_started_at", 0.0)),
            cancel_requested_intent_id=int(payload.get("cancel_requested_intent_id", 0)),
            last_superseded_intent_id=int(payload.get("last_superseded_intent_id", 0)),
            last_completed_intent_id=int(payload.get("last_completed_intent_id", 0)),
        )

    def to_dict(self) -> dict[str, object]:
        payload = asdict(self)
        if self.pending is None:
            payload["pending"] = None
        return payload


def source_hash(source: str) -> str:
    return hashlib.sha256(source.encode("utf-8")).hexdigest()


def render_config_hash(
    output_format: str,
    theme: str,
    scale: float,
    transparent_background: bool,
    theme_variables: dict[str, str],
) -> str:
    payload = json.dumps(
        {
            "output_format": output_format,
            "theme": theme,
            "scale": scale,
            "transparent_background": transparent_background,
            "theme_variables": theme_variables,
        },
        sort_keys=True,
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


class RenderIntentQueue:
    def __init__(self, state: RenderQueueState) -> None:
        self.state = state

    @classmethod
    def from_payload(cls, payload: dict[str, object] | None) -> RenderIntentQueue:
        return cls(RenderQueueState.from_dict(payload))

    def payload(self) -> dict[str, object]:
        return self.state.to_dict()

    def enqueue(
        self,
        *,
        reason: str,
        now: float,
        debounce_ms: int,
        force: bool,
        source_hash_value: str,
        config_hash_value: str,
    ) -> RenderIntent:
        if self.state.active_intent_id:
            self.request_cancel_active()
        self.state.last_intent_id += 1
        intent = RenderIntent(
            intent_id=self.state.last_intent_id,
            reason=reason,
            created_at=now,
            debounce_until=now if force else now + debounce_ms / 1000.0,
            force=force,
            source_hash=source_hash_value,
            config_hash=config_hash_value,
        )
        self.state.pending = intent
        self.state.status = RenderStatus.PENDING.value
        self.state.last_seen_source_hash = source_hash_value
        self.state.last_seen_config_hash = config_hash_value
        return intent

    def should_enqueue_live(self, source_hash_value: str, config_hash_value: str) -> bool:
        return (
            source_hash_value != self.state.last_seen_source_hash
            or config_hash_value != self.state.last_seen_config_hash
        )

    def current_ready_intent(self, now: float) -> RenderIntent | None:
        intent = self.state.pending
        if intent is None:
            if self.state.active_intent_id:
                if self.state.cancel_requested_intent_id == self.state.active_intent_id:
                    self.state.status = RenderStatus.CANCEL_REQUESTED.value
                else:
                    self.state.status = RenderStatus.RENDERING.value
            elif self.state.status not in {
                RenderStatus.SUCCESS.value,
                RenderStatus.ERROR.value,
                RenderStatus.PARSE_ERROR.value,
                RenderStatus.SUPERSEDED.value,
            }:
                self.state.status = RenderStatus.IDLE.value
            return None
        if intent.force or now >= intent.debounce_until:
            self.state.status = RenderStatus.READY.value
            return intent
        self.state.status = RenderStatus.DEBOUNCING.value
        return None

    def begin_render(self, intent: RenderIntent, *, render_key: str, now: float) -> bool:
        if not self.state.pending or self.state.pending.intent_id != intent.intent_id:
            return False
        self.state.status = RenderStatus.RENDERING.value
        self.state.active_intent_id = intent.intent_id
        self.state.active_render_key = render_key
        self.state.active_started_at = now
        self.state.pending = None
        return True

    def request_cancel_active(self) -> bool:
        if not self.state.active_intent_id:
            return False
        self.state.cancel_requested_intent_id = self.state.active_intent_id
        if self.state.status == RenderStatus.RENDERING.value:
            self.state.status = RenderStatus.CANCEL_REQUESTED.value
        return True

    def should_discard_result(self, intent_id: int) -> bool:
        if intent_id != self.state.active_intent_id:
            return True
        if self.state.cancel_requested_intent_id == intent_id:
            return True
        return False

    def mark_superseded(self, intent_id: int, reason: str = "") -> None:
        self.state.status = RenderStatus.SUPERSEDED.value
        self.state.last_superseded_intent_id = intent_id
        self.state.last_error = reason
        if self.state.active_intent_id == intent_id:
            self.state.active_intent_id = 0
            self.state.active_render_key = ""
            self.state.active_started_at = 0.0
        if self.state.cancel_requested_intent_id == intent_id:
            self.state.cancel_requested_intent_id = 0

    def complete_fast_success(self, *, render_key: str, intent_id: int) -> None:
        self.state.status = RenderStatus.SUCCESS.value
        self.state.last_rendered_key = render_key
        self.state.last_error = ""
        self.state.last_completed_intent_id = intent_id
        self.state.pending = None
        if self.state.cancel_requested_intent_id == intent_id:
            self.state.cancel_requested_intent_id = 0

    def complete_success(self, *, render_key: str, intent_id: int) -> bool:
        if self.should_discard_result(intent_id):
            self.mark_superseded(intent_id, "Superseded by newer render request.")
            return False
        self.state.status = RenderStatus.SUCCESS.value
        self.state.last_rendered_key = render_key
        self.state.last_error = ""
        self.state.last_completed_intent_id = intent_id
        self.state.active_intent_id = 0
        self.state.active_render_key = ""
        self.state.active_started_at = 0.0
        self.state.cancel_requested_intent_id = 0
        return True

    def complete_error(self, error: str, *, intent_id: int) -> bool:
        if self.should_discard_result(intent_id):
            self.mark_superseded(intent_id, "Superseded by newer render request.")
            return False
        self.state.status = RenderStatus.ERROR.value
        self.state.last_error = error
        self.state.last_completed_intent_id = intent_id
        self.state.active_intent_id = 0
        self.state.active_render_key = ""
        self.state.active_started_at = 0.0
        self.state.cancel_requested_intent_id = 0
        return True

    def set_parse_error(self, error: str) -> None:
        self.state.status = RenderStatus.PARSE_ERROR.value
        self.state.last_error = error
