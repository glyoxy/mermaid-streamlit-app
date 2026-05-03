from __future__ import annotations

from dataclasses import dataclass
import time
from typing import Callable
import uuid

try:
    from ..renderer import RenderRequest, RenderResult, build_render_cache_key, render_diagram
    from ..state.keys import SessionKey as K
except ImportError:
    from renderer import RenderRequest, RenderResult, build_render_cache_key, render_diagram
    from state.keys import SessionKey as K

from .queue import RenderIntentQueue, RenderStatus, render_config_hash, source_hash
from .registry import RenderRegistry
from .worker import RenderWorker


@dataclass(frozen=True)
class RenderLifecycleInput:
    source: str
    output_format: str
    theme: str
    scale: float
    transparent_background: bool
    theme_variables: dict[str, str]
    timeout_seconds: int
    live_preview: bool
    manual_render: bool
    debounce_ms: int
    parse_error: str | None
    has_existing_output: bool
    rendered_key: str | None


@dataclass(frozen=True)
class RenderLifecycleOutput:
    render_result: RenderResult | None
    render_key: str
    status: str
    should_request_rerun: bool


class RenderLifecycleService:
    def __init__(
        self,
        *,
        now_fn: Callable[[], float] | None = None,
        render_fn: Callable[[RenderRequest], RenderResult] | None = None,
        registry: RenderRegistry | None = None,
        worker: RenderWorker | None = None,
    ) -> None:
        self._now_fn = now_fn or time.time
        self._render_fn = render_fn or render_diagram
        self._registry = registry or RenderRegistry()
        self._worker = worker or RenderWorker(self._registry, render_fn=self._render_fn)

    def close(self) -> None:
        self._worker.stop()

    def _load_queue(self, session: dict[str, object]) -> RenderIntentQueue:
        payload = session.get(K.RENDER_QUEUE_STATE)
        return RenderIntentQueue.from_payload(payload if isinstance(payload, dict) else None)

    @staticmethod
    def _store_queue(session: dict[str, object], queue: RenderIntentQueue) -> None:
        session[K.RENDER_QUEUE_STATE] = queue.payload()
        session[K.RENDER_STATUS] = queue.state.status

    @staticmethod
    def _owner_id(session: dict[str, object]) -> str:
        existing = session.get(K.RENDER_OWNER_ID)
        if isinstance(existing, str) and existing:
            return existing
        owner_id = uuid.uuid4().hex
        session[K.RENDER_OWNER_ID] = owner_id
        return owner_id

    @staticmethod
    def _build_request(data: RenderLifecycleInput) -> RenderRequest:
        return RenderRequest(
            source=data.source,
            output_format=data.output_format,
            theme=data.theme,
            scale=data.scale,
            transparent_background=data.transparent_background,
            theme_variables=data.theme_variables,
            timeout_seconds=data.timeout_seconds,
        )

    @staticmethod
    def _poll_interval_due(queue: RenderIntentQueue, now: float, *, interval: float = 0.2) -> bool:
        next_poll_at = float(queue.state.next_poll_at)
        if now >= next_poll_at:
            queue.state.next_poll_at = now + interval
            return True
        return False

    @staticmethod
    def _apply_render_result(session: dict[str, object], *, render_key: str, result: RenderResult) -> None:
        if result.ok and result.output_bytes:
            session[K.RENDERED_OUTPUT_BYTES] = result.output_bytes
            session[K.RENDERED_OUTPUT_NAME] = result.output_name
            session[K.RENDERED_KEY] = render_key
            session[K.RENDER_ERROR] = None
            session[K.RENDER_MS] = result.render_ms
            session[K.RENDER_CACHE_HIT] = result.cache_hit
            session[K.RENDER_STDOUT] = result.stdout
            session[K.RENDER_STDERR] = result.stderr
            return
        session[K.RENDERED_OUTPUT_BYTES] = None
        session[K.RENDERED_OUTPUT_NAME] = None
        session[K.RENDERED_KEY] = render_key
        session[K.RENDER_ERROR] = result.error
        session[K.RENDER_MS] = result.render_ms
        session[K.RENDER_CACHE_HIT] = result.cache_hit
        session[K.RENDER_STDOUT] = result.stdout
        session[K.RENDER_STDERR] = result.stderr

    def execute(self, session: dict[str, object], data: RenderLifecycleInput) -> RenderLifecycleOutput:
        now = self._now_fn()
        owner_id = self._owner_id(session)
        queue = self._load_queue(session)
        request = self._build_request(data)
        render_key = build_render_cache_key(request)
        source_hash_value = source_hash(data.source)
        config_hash_value = render_config_hash(
            output_format=data.output_format,
            theme=data.theme,
            scale=data.scale,
            transparent_background=data.transparent_background,
            theme_variables=data.theme_variables,
        )

        render_result: RenderResult | None = None

        completed = self._registry.pop_completed(owner_id)
        for worker_result in completed:
            decision = queue.reconcile_completion(worker_result)
            if decision.apply_result:
                self._apply_render_result(session, render_key=worker_result.render_key, result=worker_result.result)
                render_result = worker_result.result

        if data.manual_render:
            queue.enqueue_intent(
                reason="manual",
                now=now,
                debounce_ms=0,
                force=True,
                source_hash_value=source_hash_value,
                config_hash_value=config_hash_value,
                render_key=render_key,
            )
        elif data.live_preview and queue.should_enqueue_live(source_hash_value, config_hash_value):
            queue.enqueue_intent(
                reason="live",
                now=now,
                debounce_ms=max(int(data.debounce_ms), 100),
                force=False,
                source_hash_value=source_hash_value,
                config_hash_value=config_hash_value,
                render_key=render_key,
            )

        snapshot = self._registry.snapshot(owner_id)

        # Recover from orphaned in-session queue state (for example, when a
        # previous worker/service instance was replaced while a job was active).
        # Re-queueing keeps the UI responsive instead of staying on "starting".
        if queue.state.active_job_id and snapshot.pending_count == 0:
            queue.state.active_job_id = 0
            queue.state.active_intent_id = 0
            queue.state.active_revision = 0
            queue.state.active_started_at = 0.0
            queue.state.active_running_published = False
            queue.state.cancel_requested_intent_id = 0
            queue.enqueue_intent(
                reason="recovery",
                now=now,
                debounce_ms=0,
                force=True,
                source_hash_value=source_hash_value,
                config_hash_value=config_hash_value,
                render_key=render_key,
            )

        if data.parse_error:
            queue.request_cancel_active("Cancellation requested due to parse error.")
            queue.set_parse_error(data.parse_error)
            should_rerun = snapshot.pending_count > 0 and self._poll_interval_due(queue, now)
            self._store_queue(session, queue)
            return RenderLifecycleOutput(
                render_result=render_result,
                render_key=render_key,
                status=queue.state.status,
                should_request_rerun=should_rerun,
            )

        if queue.state.active_job_id or snapshot.pending_count > 0:
            queue.current_ready_intent(now)
            should_rerun = self._poll_interval_due(queue, now)
            self._store_queue(session, queue)
            return RenderLifecycleOutput(
                render_result=render_result,
                render_key=render_key,
                status=queue.state.status,
                should_request_rerun=should_rerun,
            )

        intent = queue.current_ready_intent(now)
        if intent is None:
            should_rerun = False
            if queue.state.status in {
                RenderStatus.DEBOUNCING.value,
                RenderStatus.CANCEL_REQUESTED.value,
                RenderStatus.STARTING.value,
                RenderStatus.RUNNING.value,
            }:
                should_rerun = self._poll_interval_due(queue, now)
            self._store_queue(session, queue)
            return RenderLifecycleOutput(
                render_result=render_result,
                render_key=render_key,
                status=queue.state.status,
                should_request_rerun=should_rerun,
            )

        if (
            not data.manual_render
            and data.has_existing_output
            and data.rendered_key == render_key
            and not intent.force
        ):
            queue.mark_fast_success(intent)
            self._store_queue(session, queue)
            return RenderLifecycleOutput(
                render_result=render_result,
                render_key=render_key,
                status=queue.state.status,
                should_request_rerun=False,
            )

        job = queue.begin_job(intent, owner_id=owner_id, request=request, now=now)
        self._worker.submit(job)
        self._store_queue(session, queue)
        return RenderLifecycleOutput(
            render_result=render_result,
            render_key=render_key,
            status=queue.state.status,
            should_request_rerun=True,
        )
