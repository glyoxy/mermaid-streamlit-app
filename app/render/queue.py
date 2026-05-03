from __future__ import annotations

from dataclasses import asdict, dataclass
from enum import Enum
import hashlib
import json

from .jobs import RenderIntent, RenderJob, WorkerResult


class RenderStatus(str, Enum):
    IDLE = "idle"
    QUEUED = "queued"
    DEBOUNCING = "debouncing"
    STARTING = "starting"
    RUNNING = "running"
    SUCCESS = "success"
    FAILED = "failed"
    CANCEL_REQUESTED = "cancel_requested"
    CANCELLED = "cancelled"
    SUPERSEDED = "superseded"
    DISCARDED = "discarded"
    PARSE_ERROR = "parse_error"


@dataclass(frozen=True)
class ReconcileDecision:
    apply_result: bool
    status: str
    error_kind: str


@dataclass
class RenderQueueState:
    status: str = RenderStatus.IDLE.value
    status_message: str = "Idle"
    current_intent_id: int = 0
    current_job_id: int = 0
    authoritative_revision: int = 0
    last_applied_intent_id: int = 0
    last_completed_job_id: int = 0
    pending_count: int = 0
    cancel_supported: bool = True
    last_error_kind: str = ""
    next_poll_at: float = 0.0
    last_seen_source_hash: str = ""
    last_seen_config_hash: str = ""
    active_intent_id: int = 0
    active_job_id: int = 0
    active_revision: int = 0
    active_started_at: float = 0.0
    active_running_published: bool = False
    cancel_requested_intent_id: int = 0
    pending: RenderIntent | None = None
    last_error: str = ""
    last_rendered_key: str = ""

    @classmethod
    def from_dict(cls, payload: dict[str, object] | None) -> RenderQueueState:
        if not payload:
            return cls()
        pending_payload = payload.get("pending")
        pending: RenderIntent | None = None
        if isinstance(pending_payload, dict):
            pending = RenderIntent(
                intent_id=int(pending_payload.get("intent_id", 0)),
                revision=int(pending_payload.get("revision", 0)),
                reason=str(pending_payload.get("reason", "live")),
                created_at=float(pending_payload.get("created_at", 0.0)),
                debounce_until=float(pending_payload.get("debounce_until", 0.0)),
                force=bool(pending_payload.get("force", False)),
                source_hash=str(pending_payload.get("source_hash", "")),
                config_hash=str(pending_payload.get("config_hash", "")),
                render_key=str(pending_payload.get("render_key", "")),
            )
        return cls(
            status=str(payload.get("status", RenderStatus.IDLE.value)),
            status_message=str(payload.get("status_message", "Idle")),
            current_intent_id=int(payload.get("current_intent_id", 0)),
            current_job_id=int(payload.get("current_job_id", 0)),
            authoritative_revision=int(payload.get("authoritative_revision", 0)),
            last_applied_intent_id=int(payload.get("last_applied_intent_id", 0)),
            last_completed_job_id=int(payload.get("last_completed_job_id", 0)),
            pending_count=int(payload.get("pending_count", 0)),
            cancel_supported=bool(payload.get("cancel_supported", True)),
            last_error_kind=str(payload.get("last_error_kind", "")),
            next_poll_at=float(payload.get("next_poll_at", 0.0)),
            last_seen_source_hash=str(payload.get("last_seen_source_hash", "")),
            last_seen_config_hash=str(payload.get("last_seen_config_hash", "")),
            active_intent_id=int(payload.get("active_intent_id", 0)),
            active_job_id=int(payload.get("active_job_id", 0)),
            active_revision=int(payload.get("active_revision", 0)),
            active_started_at=float(payload.get("active_started_at", 0.0)),
            active_running_published=bool(payload.get("active_running_published", False)),
            cancel_requested_intent_id=int(payload.get("cancel_requested_intent_id", 0)),
            pending=pending,
            last_error=str(payload.get("last_error", "")),
            last_rendered_key=str(payload.get("last_rendered_key", "")),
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

    def _set_status(self, status: RenderStatus, message: str) -> None:
        self.state.status = status.value
        self.state.status_message = message

    def _refresh_pending_count(self) -> None:
        count = 0
        if self.state.pending is not None:
            count += 1
        if self.state.active_job_id:
            count += 1
        self.state.pending_count = count

    def should_enqueue_live(self, source_hash_value: str, config_hash_value: str) -> bool:
        return (
            source_hash_value != self.state.last_seen_source_hash
            or config_hash_value != self.state.last_seen_config_hash
        )

    def enqueue_intent(
        self,
        *,
        reason: str,
        now: float,
        debounce_ms: int,
        force: bool,
        source_hash_value: str,
        config_hash_value: str,
        render_key: str,
    ) -> RenderIntent:
        if self.state.active_intent_id:
            self.request_cancel_active("Newer intent queued; previous render will be superseded.")
        self.state.current_intent_id += 1
        self.state.authoritative_revision += 1
        intent = RenderIntent(
            intent_id=self.state.current_intent_id,
            revision=self.state.authoritative_revision,
            reason=reason,
            created_at=now,
            debounce_until=now if force else now + debounce_ms / 1000.0,
            force=force,
            source_hash=source_hash_value,
            config_hash=config_hash_value,
            render_key=render_key,
        )
        self.state.pending = intent
        self.state.last_seen_source_hash = source_hash_value
        self.state.last_seen_config_hash = config_hash_value
        self._set_status(RenderStatus.QUEUED, "Render queued.")
        self._refresh_pending_count()
        return intent

    def current_ready_intent(self, now: float) -> RenderIntent | None:
        if self.state.pending is None:
            self._refresh_pending_count()
            if self.state.active_job_id:
                if not self.state.active_running_published:
                    self.state.active_running_published = True
                    self._set_status(RenderStatus.RUNNING, "Render in progress.")
                elif self.state.cancel_requested_intent_id == self.state.active_intent_id:
                    self._set_status(RenderStatus.CANCEL_REQUESTED, "Cancellation requested.")
                else:
                    self._set_status(RenderStatus.RUNNING, "Render in progress.")
            elif self.state.status not in {
                RenderStatus.SUCCESS.value,
                RenderStatus.FAILED.value,
                RenderStatus.PARSE_ERROR.value,
                RenderStatus.CANCELLED.value,
                RenderStatus.SUPERSEDED.value,
                RenderStatus.DISCARDED.value,
            }:
                self._set_status(RenderStatus.IDLE, "Idle")
            return None

        intent = self.state.pending
        if intent.force or now >= intent.debounce_until:
            self._set_status(RenderStatus.QUEUED, "Render intent ready for dispatch.")
            return intent
        self._set_status(RenderStatus.DEBOUNCING, "Debouncing live preview input.")
        self._refresh_pending_count()
        return None

    def request_cancel_active(self, message: str) -> bool:
        if not self.state.active_intent_id:
            return False
        self.state.cancel_requested_intent_id = self.state.active_intent_id
        self._set_status(RenderStatus.CANCEL_REQUESTED, message)
        return True

    def begin_job(self, intent: RenderIntent, *, owner_id: str, request, now: float) -> RenderJob:
        self.state.current_job_id += 1
        job = RenderJob(
            owner_id=owner_id,
            job_id=self.state.current_job_id,
            intent_id=intent.intent_id,
            revision=intent.revision,
            render_key=intent.render_key,
            request=request,
            created_at=now,
        )
        self.state.active_intent_id = intent.intent_id
        self.state.active_job_id = job.job_id
        self.state.active_revision = intent.revision
        self.state.active_started_at = now
        self.state.active_running_published = False
        self.state.pending = None
        self._set_status(RenderStatus.STARTING, "Starting render job.")
        self._refresh_pending_count()
        return job

    def mark_fast_success(self, intent: RenderIntent) -> None:
        self.state.last_applied_intent_id = intent.intent_id
        self.state.last_rendered_key = intent.render_key
        self.state.last_error = ""
        self.state.last_error_kind = ""
        self._set_status(RenderStatus.SUCCESS, "Render already up to date.")
        self.state.pending = None
        self._refresh_pending_count()

    def set_parse_error(self, error: str) -> None:
        self.state.last_error = error
        self.state.last_error_kind = "parse_error"
        self._set_status(RenderStatus.PARSE_ERROR, "Input validation failed.")

    def reconcile_completion(self, worker_result: WorkerResult) -> ReconcileDecision:
        self.state.last_completed_job_id = worker_result.job_id
        if self.state.active_job_id == worker_result.job_id:
            self.state.active_job_id = 0
            self.state.active_intent_id = 0
            self.state.active_revision = 0
            self.state.active_started_at = 0.0
            self.state.active_running_published = False
        self._refresh_pending_count()

        if worker_result.intent_id == self.state.cancel_requested_intent_id:
            self.state.cancel_requested_intent_id = 0
            self._set_status(RenderStatus.CANCELLED, "Render cancelled logically; newer intent takes priority.")
            return ReconcileDecision(apply_result=False, status=RenderStatus.CANCELLED.value, error_kind="cancelled")

        if worker_result.intent_id < self.state.current_intent_id:
            self._set_status(RenderStatus.SUPERSEDED, "Stale render result superseded by newer intent.")
            return ReconcileDecision(apply_result=False, status=RenderStatus.SUPERSEDED.value, error_kind="superseded")

        if worker_result.intent_id != self.state.current_intent_id:
            self._set_status(RenderStatus.DISCARDED, "Render result discarded; authoritative intent changed.")
            return ReconcileDecision(apply_result=False, status=RenderStatus.DISCARDED.value, error_kind="discarded")

        self.state.last_applied_intent_id = worker_result.intent_id
        if worker_result.result.ok and worker_result.result.output_bytes:
            self.state.last_error = ""
            self.state.last_error_kind = ""
            self.state.last_rendered_key = worker_result.render_key
            self._set_status(RenderStatus.SUCCESS, "Render completed successfully.")
            return ReconcileDecision(apply_result=True, status=RenderStatus.SUCCESS.value, error_kind="")

        self.state.last_error = worker_result.result.error or "Mermaid render failed."
        self.state.last_error_kind = "render_failed"
        self._set_status(RenderStatus.FAILED, "Render failed.")
        return ReconcileDecision(apply_result=True, status=RenderStatus.FAILED.value, error_kind="render_failed")
