from __future__ import annotations

from collections import defaultdict, deque
from dataclasses import dataclass
import threading

from .jobs import RenderJob, WorkerResult


@dataclass(frozen=True)
class RegistrySnapshot:
    running_job_id: int | None
    pending_count: int


class RenderRegistry:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._running_by_owner: dict[str, int] = {}
        self._queued_by_owner: dict[str, int] = {}
        self._completed_by_owner: dict[str, deque[WorkerResult]] = defaultdict(deque)

    def register_queued(self, owner_id: str) -> None:
        with self._lock:
            self._queued_by_owner[owner_id] = self._queued_by_owner.get(owner_id, 0) + 1

    def mark_running(self, job: RenderJob) -> None:
        with self._lock:
            self._running_by_owner[job.owner_id] = job.job_id
            queued_count = max(0, self._queued_by_owner.get(job.owner_id, 0) - 1)
            if queued_count:
                self._queued_by_owner[job.owner_id] = queued_count
            else:
                self._queued_by_owner.pop(job.owner_id, None)

    def complete(self, result: WorkerResult) -> None:
        with self._lock:
            if self._running_by_owner.get(result.owner_id) == result.job_id:
                self._running_by_owner.pop(result.owner_id, None)
            self._completed_by_owner[result.owner_id].append(result)

    def pop_completed(self, owner_id: str) -> list[WorkerResult]:
        with self._lock:
            completed = self._completed_by_owner.get(owner_id)
            if completed is None:
                return []
            items = list(completed)
            completed.clear()
            if not completed:
                self._completed_by_owner.pop(owner_id, None)
            return items

    def snapshot(self, owner_id: str) -> RegistrySnapshot:
        with self._lock:
            running_job_id = self._running_by_owner.get(owner_id)
            pending_count = self._queued_by_owner.get(owner_id, 0) + (1 if running_job_id is not None else 0)
            return RegistrySnapshot(
                running_job_id=running_job_id,
                pending_count=pending_count,
            )
