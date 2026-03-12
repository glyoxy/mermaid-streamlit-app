from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
import threading
import time
from typing import Any, Callable

try:
    from ..renderer import RenderRequest, RenderResult, build_render_cache_key, render_diagram
    from ..state.keys import SessionKey as K
    from .queue import RenderIntentQueue, RenderStatus, render_config_hash, source_hash
except ImportError:
    from renderer import RenderRequest, RenderResult, build_render_cache_key, render_diagram
    from state.keys import SessionKey as K
    from render.queue import RenderIntentQueue, RenderStatus, render_config_hash, source_hash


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


@dataclass
class _RenderWorkerJob:
    intent_id: int
    render_key: str
    future: Any


class RenderLifecycleService:
    def __init__(
        self,
        *,
        now_fn: Callable[[], float] | None = None,
        render_fn: Callable[[RenderRequest], RenderResult] | None = None,
        submit_render_fn: Callable[[RenderRequest], Any] | None = None,
    ) -> None:
        self._now_fn = now_fn or time.time
        self._render_fn = render_fn or render_diagram
        self._submit_render_fn = submit_render_fn
        self._executor = ThreadPoolExecutor(max_workers=1) if submit_render_fn is None else None
        self._lock = threading.Lock()
        self._active_job: _RenderWorkerJob | None = None

    def close(self) -> None:
        if self._executor is not None:
            self._executor.shutdown(wait=False, cancel_futures=True)

    def _load_queue(self, session: dict[str, object]) -> RenderIntentQueue:
        payload = session.get(K.RENDER_QUEUE_STATE)
        return RenderIntentQueue.from_payload(payload if isinstance(payload, dict) else None)

    @staticmethod
    def _store_queue(session: dict[str, object], queue: RenderIntentQueue) -> None:
        session[K.RENDER_QUEUE_STATE] = queue.payload()
        session[K.RENDER_STATUS] = queue.state.status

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

    def _submit_render(self, request: RenderRequest):
        if self._submit_render_fn is not None:
            return self._submit_render_fn(request)
        assert self._executor is not None
        return self._executor.submit(self._render_fn, request)

    def _current_job(self) -> _RenderWorkerJob | None:
        with self._lock:
            return self._active_job

    def _set_job(self, job: _RenderWorkerJob | None) -> None:
        with self._lock:
            self._active_job = job

    def _poll_interval_due(self, queue: RenderIntentQueue, now: float, *, interval: float = 0.2) -> bool:
        next_poll_at = float(queue.state.next_poll_at)
        if now >= next_poll_at:
            queue.state.next_poll_at = now + interval
            return True
        return False

    @staticmethod
    def _failed_worker_result(error: str) -> RenderResult:
        return RenderResult(
            ok=False,
            output_bytes=None,
            output_name=None,
            render_ms=0.0,
            cache_hit=False,
            stdout="",
            stderr="",
            error=error,
            command=[],
        )

    def _consume_completed_job(
        self,
        session: dict[str, object],
        queue: RenderIntentQueue,
        job: _RenderWorkerJob,
    ) -> RenderResult | None:
        try:
            result = job.future.result()
        except Exception as exc:
            result = self._failed_worker_result(f"Render worker failure: {exc}")
        finally:
            current = self._current_job()
            if current is not None and current.intent_id == job.intent_id:
                self._set_job(None)

        if queue.should_discard_result(job.intent_id):
            queue.mark_superseded(job.intent_id, "Superseded by newer render request.")
            return None

        if result.ok and result.output_bytes:
            session[K.RENDERED_OUTPUT_BYTES] = result.output_bytes
            session[K.RENDERED_OUTPUT_NAME] = result.output_name
            session[K.RENDERED_KEY] = job.render_key
            session[K.RENDER_ERROR] = None
            session[K.RENDER_MS] = result.render_ms
            session[K.RENDER_CACHE_HIT] = result.cache_hit
            session[K.RENDER_STDOUT] = result.stdout
            session[K.RENDER_STDERR] = result.stderr
            queue.complete_success(render_key=job.render_key, intent_id=job.intent_id)
        else:
            session[K.RENDERED_OUTPUT_BYTES] = None
            session[K.RENDERED_OUTPUT_NAME] = None
            session[K.RENDERED_KEY] = job.render_key
            session[K.RENDER_ERROR] = result.error
            session[K.RENDER_MS] = result.render_ms
            session[K.RENDER_CACHE_HIT] = result.cache_hit
            session[K.RENDER_STDOUT] = result.stdout
            session[K.RENDER_STDERR] = result.stderr
            queue.complete_error(result.error or "Mermaid render failed.", intent_id=job.intent_id)
        return result

    def execute(self, session: dict[str, object], data: RenderLifecycleInput) -> RenderLifecycleOutput:
        now = self._now_fn()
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
        active_job = self._current_job()

        if data.manual_render:
            queue.enqueue(
                reason="manual",
                now=now,
                debounce_ms=0,
                force=True,
                source_hash_value=source_hash_value,
                config_hash_value=config_hash_value,
            )
        elif data.live_preview and queue.should_enqueue_live(source_hash_value, config_hash_value):
            queue.enqueue(
                reason="live",
                now=now,
                debounce_ms=max(int(data.debounce_ms), 100),
                force=False,
                source_hash_value=source_hash_value,
                config_hash_value=config_hash_value,
            )

        if active_job is not None and queue.state.cancel_requested_intent_id == active_job.intent_id:
            try:
                active_job.future.cancel()
            except Exception:
                pass

        if data.parse_error:
            queue.request_cancel_active()
            queue.set_parse_error(data.parse_error)
            self._store_queue(session, queue)
            return RenderLifecycleOutput(
                render_result=None,
                render_key=render_key,
                status=queue.state.status,
                should_request_rerun=bool(active_job),
            )

        if active_job is not None and active_job.future.done():
            render_result = self._consume_completed_job(session, queue, active_job)
            active_job = self._current_job()

        if active_job is not None:
            if queue.state.cancel_requested_intent_id == active_job.intent_id:
                queue.state.status = RenderStatus.CANCEL_REQUESTED.value
            else:
                queue.state.status = RenderStatus.RENDERING.value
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
            queue.complete_fast_success(render_key=render_key, intent_id=intent.intent_id)
            self._store_queue(session, queue)
            return RenderLifecycleOutput(
                render_result=render_result,
                render_key=render_key,
                status=queue.state.status,
                should_request_rerun=False,
            )

        if not queue.begin_render(intent, render_key=render_key, now=now):
            self._store_queue(session, queue)
            return RenderLifecycleOutput(
                render_result=render_result,
                render_key=render_key,
                status=queue.state.status,
                should_request_rerun=False,
            )
        self._store_queue(session, queue)

        future = self._submit_render(request)
        self._set_job(_RenderWorkerJob(intent_id=intent.intent_id, render_key=render_key, future=future))
        return RenderLifecycleOutput(
            render_result=render_result,
            render_key=render_key,
            status=queue.state.status,
            should_request_rerun=True,
        )
