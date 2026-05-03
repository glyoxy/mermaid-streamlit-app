from __future__ import annotations

import queue
import threading
import time
from typing import Callable

try:
    from ..renderer import RenderResult, render_diagram
except ImportError:
    from renderer import RenderResult, render_diagram

from .jobs import RenderJob, WorkerResult
from .registry import RenderRegistry


class RenderWorker:
    def __init__(
        self,
        registry: RenderRegistry,
        *,
        render_fn: Callable = render_diagram,
    ) -> None:
        self._registry = registry
        self._render_fn = render_fn
        self._jobs: queue.Queue[RenderJob | None] = queue.Queue()
        self._thread = threading.Thread(target=self._run_loop, name="render-worker", daemon=True)
        self._thread.start()

    def submit(self, job: RenderJob) -> None:
        self._registry.register_queued(job.owner_id)
        self._jobs.put(job)

    def stop(self) -> None:
        self._jobs.put(None)
        self._thread.join(timeout=1.0)

    @staticmethod
    def _failed_result(error: str) -> RenderResult:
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

    def _run_loop(self) -> None:
        while True:
            job = self._jobs.get()
            if job is None:
                return
            self._registry.mark_running(job)
            try:
                result = self._render_fn(job.request)
            except Exception as exc:
                result = self._failed_result(f"Render worker failure: {exc}")
            self._registry.complete(
                WorkerResult(
                    owner_id=job.owner_id,
                    job_id=job.job_id,
                    intent_id=job.intent_id,
                    revision=job.revision,
                    render_key=job.render_key,
                    result=result,
                    completed_at=time.time(),
                )
            )
