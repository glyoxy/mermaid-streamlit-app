import unittest

from app.render.jobs import WorkerResult
from app.render.queue import RenderIntentQueue, RenderStatus, render_config_hash, source_hash
from app.renderer import RenderResult


def _ok_result() -> RenderResult:
    return RenderResult(
        ok=True,
        output_bytes=b"<svg/>",
        output_name="diagram.svg",
        render_ms=5.0,
        cache_hit=False,
        stdout="",
        stderr="",
        error=None,
        command=["mmdc"],
    )


class RenderQueueTests(unittest.TestCase):
    def test_idle_to_queued_to_debouncing(self) -> None:
        queue = RenderIntentQueue.from_payload(None)
        source_sig = source_hash("flowchart TD\nA-->B\n")
        config_sig = render_config_hash("svg", "default", 3.0, False, {})
        queue.enqueue_intent(
            reason="live",
            now=10.0,
            debounce_ms=500,
            force=False,
            source_hash_value=source_sig,
            config_hash_value=config_sig,
            render_key="key-1",
        )
        self.assertEqual(queue.state.status, RenderStatus.QUEUED.value)
        self.assertIsNone(queue.current_ready_intent(10.2))
        self.assertEqual(queue.state.status, RenderStatus.DEBOUNCING.value)

    def test_manual_intent_bypasses_debounce(self) -> None:
        queue = RenderIntentQueue.from_payload(None)
        source_sig = source_hash("flowchart TD\nA-->B\n")
        config_sig = render_config_hash("svg", "default", 3.0, False, {})
        queue.enqueue_intent(
            reason="manual",
            now=20.0,
            debounce_ms=3000,
            force=True,
            source_hash_value=source_sig,
            config_hash_value=config_sig,
            render_key="key-manual",
        )
        intent = queue.current_ready_intent(20.0)
        self.assertIsNotNone(intent)
        self.assertEqual(intent.render_key, "key-manual")

    def test_cancel_requested_when_new_intent_arrives_while_active(self) -> None:
        queue = RenderIntentQueue.from_payload(None)
        source_sig = source_hash("graph TD\nA-->B\n")
        config_sig = render_config_hash("svg", "default", 3.0, False, {})
        first = queue.enqueue_intent(
            reason="manual",
            now=1.0,
            debounce_ms=0,
            force=True,
            source_hash_value=source_sig,
            config_hash_value=config_sig,
            render_key="k1",
        )
        ready = queue.current_ready_intent(1.0)
        queue.begin_job(ready, owner_id="owner", request=object(), now=1.0)
        queue.enqueue_intent(
            reason="manual",
            now=1.1,
            debounce_ms=0,
            force=True,
            source_hash_value=source_hash("graph TD\nA-->C\n"),
            config_hash_value=config_sig,
            render_key="k2",
        )
        self.assertEqual(queue.state.cancel_requested_intent_id, first.intent_id)
        self.assertEqual(queue.state.status, RenderStatus.QUEUED.value)

    def test_reconcile_superseded_completion(self) -> None:
        queue = RenderIntentQueue.from_payload(None)
        source_sig = source_hash("graph TD\nA-->B\n")
        config_sig = render_config_hash("svg", "default", 3.0, False, {})
        first = queue.enqueue_intent(
            reason="manual",
            now=1.0,
            debounce_ms=0,
            force=True,
            source_hash_value=source_sig,
            config_hash_value=config_sig,
            render_key="k1",
        )
        queue.begin_job(queue.current_ready_intent(1.0), owner_id="owner", request=object(), now=1.0)
        queue.enqueue_intent(
            reason="manual",
            now=1.1,
            debounce_ms=0,
            force=True,
            source_hash_value=source_hash("graph TD\nA-->D\n"),
            config_hash_value=config_sig,
            render_key="k2",
        )
        decision = queue.reconcile_completion(
            WorkerResult(
                owner_id="owner",
                job_id=1,
                intent_id=first.intent_id,
                revision=first.revision,
                render_key="k1",
                result=_ok_result(),
                completed_at=2.0,
            )
        )
        self.assertFalse(decision.apply_result)
        self.assertIn(decision.status, {RenderStatus.CANCELLED.value, RenderStatus.SUPERSEDED.value})


if __name__ == "__main__":
    unittest.main()
