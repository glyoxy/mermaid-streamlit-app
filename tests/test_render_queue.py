import unittest

from app.render.queue import RenderIntentQueue, RenderStatus, render_config_hash, source_hash


class RenderQueueTests(unittest.TestCase):
    def test_enqueue_and_debounce_transition(self) -> None:
        queue = RenderIntentQueue.from_payload(None)
        source_sig = source_hash("flowchart TD\nA-->B\n")
        config_sig = render_config_hash("svg", "default", 3.0, False, {})
        queue.enqueue(
            reason="live",
            now=10.0,
            debounce_ms=500,
            force=False,
            source_hash_value=source_sig,
            config_hash_value=config_sig,
        )

        self.assertEqual(queue.state.status, RenderStatus.PENDING.value)
        self.assertIsNone(queue.current_ready_intent(10.2))
        self.assertEqual(queue.state.status, RenderStatus.DEBOUNCING.value)
        self.assertIsNotNone(queue.current_ready_intent(10.6))
        self.assertEqual(queue.state.status, RenderStatus.READY.value)

    def test_complete_success_and_error(self) -> None:
        queue = RenderIntentQueue.from_payload(None)
        source_sig = source_hash("graph TD\nA-->B\n")
        config_sig = render_config_hash("svg", "default", 3.0, False, {})
        intent = queue.enqueue(
            reason="manual",
            now=1.0,
            debounce_ms=0,
            force=True,
            source_hash_value=source_sig,
            config_hash_value=config_sig,
        )
        self.assertTrue(queue.begin_render(intent, render_key="key-1", now=1.0))
        self.assertEqual(queue.state.status, RenderStatus.RENDERING.value)
        queue.complete_success(render_key="key-1", intent_id=intent.intent_id)
        self.assertEqual(queue.state.status, RenderStatus.SUCCESS.value)
        self.assertIsNone(queue.state.pending)

        intent = queue.enqueue(
            reason="manual",
            now=2.0,
            debounce_ms=0,
            force=True,
            source_hash_value=source_sig,
            config_hash_value=config_sig,
        )
        self.assertTrue(queue.begin_render(intent, render_key="key-2", now=2.0))
        queue.complete_error("failed", intent_id=intent.intent_id)
        self.assertEqual(queue.state.status, RenderStatus.ERROR.value)
        self.assertEqual(queue.state.last_error, "failed")

    def test_enqueue_while_rendering_requests_cancel(self) -> None:
        queue = RenderIntentQueue.from_payload(None)
        source_sig = source_hash("graph TD\nA-->B\n")
        config_sig = render_config_hash("svg", "default", 3.0, False, {})
        current = queue.enqueue(
            reason="manual",
            now=5.0,
            debounce_ms=0,
            force=True,
            source_hash_value=source_sig,
            config_hash_value=config_sig,
        )
        self.assertTrue(queue.begin_render(current, render_key="key-a", now=5.0))

        newer = queue.enqueue(
            reason="live",
            now=5.1,
            debounce_ms=200,
            force=False,
            source_hash_value=source_hash("graph TD\nA-->C\n"),
            config_hash_value=config_sig,
        )
        self.assertEqual(queue.state.cancel_requested_intent_id, current.intent_id)
        self.assertEqual(queue.state.pending.intent_id, newer.intent_id)

    def test_superseded_result_is_marked(self) -> None:
        queue = RenderIntentQueue.from_payload(None)
        source_sig = source_hash("graph TD\nA-->B\n")
        config_sig = render_config_hash("svg", "default", 3.0, False, {})
        old_intent = queue.enqueue(
            reason="manual",
            now=3.0,
            debounce_ms=0,
            force=True,
            source_hash_value=source_sig,
            config_hash_value=config_sig,
        )
        self.assertTrue(queue.begin_render(old_intent, render_key="key-old", now=3.0))
        queue.request_cancel_active()
        queue.mark_superseded(old_intent.intent_id, "Superseded by newer render request.")
        self.assertEqual(queue.state.status, RenderStatus.SUPERSEDED.value)
        self.assertEqual(queue.state.last_superseded_intent_id, old_intent.intent_id)


if __name__ == "__main__":
    unittest.main()
