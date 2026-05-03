import unittest
from types import SimpleNamespace

from app.render.jobs import WorkerResult
from app.render.service import RenderLifecycleInput, RenderLifecycleService
from app.renderer import RenderResult
from app.state.keys import SessionKey as K


def _ok_result(fmt: str = "svg") -> RenderResult:
    payload = b"<svg/>" if fmt == "svg" else b"PNG"
    return RenderResult(
        ok=True,
        output_bytes=payload,
        output_name=f"diagram.{fmt}",
        render_ms=7.0,
        cache_hit=False,
        stdout="",
        stderr="",
        error=None,
        command=["mmdc"],
    )


def _fail_result() -> RenderResult:
    return RenderResult(
        ok=False,
        output_bytes=None,
        output_name=None,
        render_ms=12.0,
        cache_hit=False,
        stdout="",
        stderr="lexical error",
        error="lexical error",
        command=["mmdc"],
    )


def _base_input(**overrides) -> RenderLifecycleInput:
    payload = dict(
        source="flowchart TD\nA-->B\n",
        output_format="svg",
        theme="default",
        scale=3.0,
        transparent_background=False,
        theme_variables={},
        timeout_seconds=30,
        live_preview=True,
        manual_render=False,
        debounce_ms=500,
        parse_error=None,
        has_existing_output=False,
        rendered_key=None,
    )
    payload.update(overrides)
    return RenderLifecycleInput(**payload)


class FakeRegistry:
    def __init__(self) -> None:
        self.running_by_owner: dict[str, int] = {}
        self.pending_by_owner: dict[str, int] = {}
        self._completed: dict[str, list[WorkerResult]] = {}
        self.last_submitted = None

    def mark_submitted(self, job) -> None:
        self.running_by_owner[job.owner_id] = job.job_id
        self.pending_by_owner[job.owner_id] = 1
        self.last_submitted = job

    def mark_completed(self, result: WorkerResult) -> None:
        self.running_by_owner.pop(result.owner_id, None)
        self.pending_by_owner[result.owner_id] = 0
        self._completed.setdefault(result.owner_id, []).append(result)

    def pop_completed(self, owner_id: str) -> list[WorkerResult]:
        items = list(self._completed.get(owner_id, []))
        self._completed[owner_id] = []
        return items

    def snapshot(self, owner_id: str):
        return SimpleNamespace(
            running_job_id=self.running_by_owner.get(owner_id),
            pending_count=self.pending_by_owner.get(owner_id, 0),
        )


class FakeWorker:
    def __init__(self, registry: FakeRegistry) -> None:
        self.registry = registry
        self.jobs = []

    def submit(self, job) -> None:
        self.jobs.append(job)
        self.registry.mark_submitted(job)

    def complete_last(self, result: RenderResult) -> None:
        job = self.jobs[-1]
        self.registry.mark_completed(
            WorkerResult(
                owner_id=job.owner_id,
                job_id=job.job_id,
                intent_id=job.intent_id,
                revision=job.revision,
                render_key=job.render_key,
                result=result,
                completed_at=99.0,
            )
        )

    def stop(self) -> None:
        return


class RenderServiceTests(unittest.TestCase):
    def test_idle_to_starting_running_success_transition(self) -> None:
        now_values = [10.0, 10.1, 10.2]
        idx = {"i": 0}

        def now_fn():
            value = now_values[idx["i"]]
            idx["i"] = min(idx["i"] + 1, len(now_values) - 1)
            return value

        registry = FakeRegistry()
        worker = FakeWorker(registry)
        service = RenderLifecycleService(now_fn=now_fn, registry=registry, worker=worker)
        session: dict[str, object] = {K.RENDER_QUEUE_STATE: {}, K.RENDER_STATUS: "idle"}

        out1 = service.execute(session, _base_input(manual_render=True))
        self.assertEqual(out1.status, "starting")
        self.assertTrue(out1.should_request_rerun)

        out2 = service.execute(session, _base_input(live_preview=False))
        self.assertEqual(out2.status, "running")

        worker.complete_last(_ok_result("svg"))
        out3 = service.execute(session, _base_input(live_preview=False))
        self.assertEqual(out3.status, "success")
        self.assertEqual(session[K.RENDERED_OUTPUT_BYTES], b"<svg/>")

    def test_failure_path_updates_state(self) -> None:
        registry = FakeRegistry()
        worker = FakeWorker(registry)
        service = RenderLifecycleService(now_fn=lambda: 1.0, registry=registry, worker=worker)
        session: dict[str, object] = {K.RENDER_QUEUE_STATE: {}, K.RENDER_STATUS: "idle"}

        service.execute(session, _base_input(manual_render=True))
        worker.complete_last(_fail_result())
        out = service.execute(session, _base_input(live_preview=False))
        self.assertEqual(out.status, "failed")
        self.assertIn("lexical", str(session[K.RENDER_ERROR]))

    def test_superseded_result_is_discarded(self) -> None:
        registry = FakeRegistry()
        worker = FakeWorker(registry)
        service = RenderLifecycleService(now_fn=lambda: 1.0, registry=registry, worker=worker)
        session: dict[str, object] = {
            K.RENDER_QUEUE_STATE: {},
            K.RENDER_STATUS: "idle",
            K.RENDERED_OUTPUT_BYTES: b"KEEP",
            K.RENDERED_KEY: "keep-key",
        }

        service.execute(session, _base_input(source="flowchart TD\nA-->B\n", manual_render=True))
        out2 = service.execute(
            session,
            _base_input(
                source="flowchart TD\nA-->C\n",
                output_format="png",
                manual_render=True,
                has_existing_output=True,
                rendered_key="keep-key",
            ),
        )
        self.assertEqual(out2.status, "queued")

        worker.complete_last(_ok_result("svg"))
        out3 = service.execute(
            session,
            _base_input(source="flowchart TD\nA-->C\n", output_format="png", live_preview=False),
        )
        self.assertIn(out3.status, {"cancelled", "superseded", "starting"})
        self.assertEqual(session[K.RENDERED_OUTPUT_BYTES], b"KEEP")

    def test_manual_render_priority_bypasses_debounce(self) -> None:
        registry = FakeRegistry()
        worker = FakeWorker(registry)
        service = RenderLifecycleService(now_fn=lambda: 30.0, registry=registry, worker=worker)
        session: dict[str, object] = {K.RENDER_QUEUE_STATE: {}, K.RENDER_STATUS: "idle"}

        out = service.execute(
            session,
            _base_input(
                manual_render=True,
                debounce_ms=3000,
            ),
        )
        self.assertEqual(out.status, "starting")

    def test_parse_error_path(self) -> None:
        registry = FakeRegistry()
        worker = FakeWorker(registry)
        service = RenderLifecycleService(now_fn=lambda: 2.0, registry=registry, worker=worker)
        session: dict[str, object] = {K.RENDER_QUEUE_STATE: {}, K.RENDER_STATUS: "idle"}
        out = service.execute(session, _base_input(parse_error="bad theme json"))
        self.assertEqual(out.status, "parse_error")

    def test_orphaned_active_job_is_recovered(self) -> None:
        registry = FakeRegistry()
        worker = FakeWorker(registry)
        service = RenderLifecycleService(now_fn=lambda: 5.0, registry=registry, worker=worker)
        session: dict[str, object] = {
            K.RENDER_QUEUE_STATE: {
                "status": "starting",
                "active_job_id": 7,
                "active_intent_id": 7,
                "active_revision": 7,
                "active_started_at": 1.0,
                "current_intent_id": 7,
                "authoritative_revision": 7,
            },
            K.RENDER_STATUS: "starting",
        }
        out = service.execute(session, _base_input(live_preview=False, manual_render=False))
        self.assertEqual(out.status, "starting")
        self.assertEqual(len(worker.jobs), 1)

    def test_completed_results_are_scoped_to_session_owner(self) -> None:
        registry = FakeRegistry()
        worker = FakeWorker(registry)
        service = RenderLifecycleService(now_fn=lambda: 1.0, registry=registry, worker=worker)
        session_a: dict[str, object] = {
            K.RENDER_OWNER_ID: "owner-a",
            K.RENDER_QUEUE_STATE: {},
            K.RENDER_STATUS: "idle",
        }
        session_b: dict[str, object] = {
            K.RENDER_OWNER_ID: "owner-b",
            K.RENDER_QUEUE_STATE: {},
            K.RENDER_STATUS: "idle",
        }

        service.execute(session_a, _base_input(source="flowchart TD\nA-->B\n", manual_render=True))
        service.execute(session_b, _base_input(source="flowchart TD\nC-->D\n", manual_render=True))

        first_job = worker.jobs[0]
        registry.mark_completed(
            WorkerResult(
                owner_id=first_job.owner_id,
                job_id=first_job.job_id,
                intent_id=first_job.intent_id,
                revision=first_job.revision,
                render_key=first_job.render_key,
                result=_ok_result("svg"),
                completed_at=99.0,
            )
        )

        out_b = service.execute(session_b, _base_input(source="flowchart TD\nC-->D\n", live_preview=False))
        self.assertEqual(out_b.status, "running")
        self.assertIsNone(session_b.get(K.RENDERED_OUTPUT_BYTES))

        out_a = service.execute(session_a, _base_input(source="flowchart TD\nA-->B\n", live_preview=False))
        self.assertEqual(out_a.status, "success")
        self.assertEqual(session_a[K.RENDERED_OUTPUT_BYTES], b"<svg/>")


if __name__ == "__main__":
    unittest.main()
