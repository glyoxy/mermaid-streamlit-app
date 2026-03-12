import unittest

from app.render.service import RenderLifecycleInput, RenderLifecycleService
from app.renderer import RenderResult
from app.state.keys import SessionKey as K


class FakeFuture:
    def __init__(self, *, result: RenderResult | None = None, done: bool = False, error: Exception | None = None) -> None:
        self._result = result
        self._done = done
        self._error = error
        self.cancel_calls = 0

    def done(self) -> bool:
        return self._done

    def result(self):
        if self._error is not None:
            raise self._error
        return self._result

    def cancel(self) -> bool:
        self.cancel_calls += 1
        if self._done:
            return False
        self._done = True
        return True

    def running(self) -> bool:
        return not self._done

    def set_result(self, result: RenderResult) -> None:
        self._result = result
        self._done = True


def _ok_svg_result(render_ms: float = 7.5) -> RenderResult:
    return RenderResult(
        ok=True,
        output_bytes=b"<svg/>",
        output_name="diagram.svg",
        render_ms=render_ms,
        cache_hit=False,
        stdout="",
        stderr="",
        error=None,
        command=["mmdc"],
    )


def _ok_png_result() -> RenderResult:
    return RenderResult(
        ok=True,
        output_bytes=b"PNG",
        output_name="diagram.png",
        render_ms=3.0,
        cache_hit=False,
        stdout="",
        stderr="",
        error=None,
        command=["mmdc"],
    )


def _err_result() -> RenderResult:
    return RenderResult(
        ok=False,
        output_bytes=None,
        output_name=None,
        render_ms=4.2,
        cache_hit=False,
        stdout="",
        stderr="parse error",
        error="parse error",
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


class RenderServiceTests(unittest.TestCase):
    def test_live_debounce_then_async_render_and_complete(self) -> None:
        now_values = [100.0, 100.1, 100.7, 100.8]
        now_index = {"i": 0}

        def now_fn() -> float:
            value = now_values[now_index["i"]]
            now_index["i"] = min(now_index["i"] + 1, len(now_values) - 1)
            return value

        futures: list[FakeFuture] = []

        def submit_render(_request):
            future = FakeFuture(result=_ok_svg_result(), done=False)
            futures.append(future)
            return future

        service = RenderLifecycleService(now_fn=now_fn, submit_render_fn=submit_render)
        session: dict[str, object] = {
            K.RENDER_QUEUE_STATE: {},
            K.RENDER_STATUS: "idle",
            K.RENDERED_OUTPUT_BYTES: None,
            K.RENDERED_KEY: None,
        }

        out1 = service.execute(session, _base_input())
        self.assertEqual(out1.status, "debouncing")
        self.assertTrue(out1.should_request_rerun)

        out2 = service.execute(session, _base_input())
        self.assertEqual(out2.status, "debouncing")
        self.assertFalse(out2.should_request_rerun)

        out3 = service.execute(session, _base_input())
        self.assertEqual(out3.status, "rendering")
        self.assertTrue(out3.should_request_rerun)
        self.assertIsNone(out3.render_result)

        futures[0].set_result(_ok_svg_result())
        out4 = service.execute(session, _base_input())
        self.assertEqual(out4.status, "success")
        self.assertIsNotNone(out4.render_result)
        self.assertEqual(session[K.RENDERED_OUTPUT_BYTES], b"<svg/>")

    def test_parse_error_sets_status_and_skips_submit(self) -> None:
        calls = {"submit": 0}

        def submit_render(_request):
            calls["submit"] += 1
            return FakeFuture(result=_ok_svg_result(), done=False)

        service = RenderLifecycleService(now_fn=lambda: 1.0, submit_render_fn=submit_render)
        session: dict[str, object] = {K.RENDER_QUEUE_STATE: {}, K.RENDER_STATUS: "idle"}
        out = service.execute(
            session,
            _base_input(parse_error="Invalid theme variables JSON"),
        )
        self.assertEqual(out.status, "parse_error")
        self.assertEqual(calls["submit"], 0)

    def test_manual_render_forces_execution(self) -> None:
        futures: list[FakeFuture] = []

        def submit_render(_request):
            future = FakeFuture(result=_ok_png_result(), done=False)
            futures.append(future)
            return future

        service = RenderLifecycleService(now_fn=lambda: 20.0, submit_render_fn=submit_render)
        session: dict[str, object] = {
            K.RENDER_QUEUE_STATE: {},
            K.RENDER_STATUS: "idle",
            K.RENDERED_OUTPUT_BYTES: b"OLD",
            K.RENDERED_KEY: "old-key",
        }

        out1 = service.execute(
            session,
            _base_input(
                output_format="png",
                manual_render=True,
                has_existing_output=True,
                rendered_key="old-key",
            ),
        )
        self.assertEqual(out1.status, "rendering")
        self.assertEqual(session[K.RENDERED_OUTPUT_BYTES], b"OLD")

        futures[0].set_result(_ok_png_result())
        out2 = service.execute(
            session,
            _base_input(
                output_format="png",
                live_preview=False,
                manual_render=False,
                has_existing_output=True,
                rendered_key="old-key",
            ),
        )
        self.assertEqual(out2.status, "success")
        self.assertEqual(session[K.RENDERED_OUTPUT_BYTES], b"PNG")

    def test_failed_render_result_updates_status(self) -> None:
        future = FakeFuture(result=_err_result(), done=False)

        service = RenderLifecycleService(
            now_fn=lambda: 9.0,
            submit_render_fn=lambda _request: future,
        )
        session: dict[str, object] = {
            K.RENDER_QUEUE_STATE: {},
            K.RENDER_STATUS: "idle",
            K.RENDERED_OUTPUT_BYTES: b"OLD",
            K.RENDERED_KEY: "old",
        }

        out1 = service.execute(session, _base_input(manual_render=True))
        self.assertEqual(out1.status, "rendering")

        future.set_result(_err_result())
        out2 = service.execute(session, _base_input(live_preview=False))
        self.assertEqual(out2.status, "error")
        self.assertEqual(session[K.RENDERED_OUTPUT_BYTES], None)
        self.assertIn("parse", str(session[K.RENDER_ERROR]))

    def test_superseded_old_result_does_not_overwrite_newer_render(self) -> None:
        now_values = [1.0, 1.05, 1.1, 1.2, 1.3]
        idx = {"i": 0}

        def now_fn() -> float:
            value = now_values[idx["i"]]
            idx["i"] = min(idx["i"] + 1, len(now_values) - 1)
            return value

        old_future = FakeFuture(result=_ok_svg_result(render_ms=8.0), done=False)
        new_future = FakeFuture(result=_ok_png_result(), done=False)
        submit_calls = {"count": 0}

        def submit_render(_request):
            submit_calls["count"] += 1
            return old_future if submit_calls["count"] == 1 else new_future

        service = RenderLifecycleService(now_fn=now_fn, submit_render_fn=submit_render)
        session: dict[str, object] = {
            K.RENDER_QUEUE_STATE: {},
            K.RENDER_STATUS: "idle",
            K.RENDERED_OUTPUT_BYTES: b"KEEP",
            K.RENDERED_KEY: "keep-key",
        }

        # Start old render.
        out1 = service.execute(session, _base_input(source="flowchart TD\nA-->B\n", manual_render=True))
        self.assertEqual(out1.status, "rendering")

        # Queue newer render while old one is running.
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
        self.assertIn(out2.status, {"cancel_requested", "rendering"})

        # Old render completes but should be superseded.
        old_future.set_result(_ok_svg_result(render_ms=9.1))
        out3 = service.execute(
            session,
            _base_input(
                source="flowchart TD\nA-->C\n",
                output_format="png",
                live_preview=False,
                manual_render=False,
            ),
        )
        self.assertIn(out3.status, {"rendering", "superseded"})
        self.assertEqual(session[K.RENDERED_OUTPUT_BYTES], b"KEEP")

        # New render completes and should now apply.
        new_future.set_result(_ok_png_result())
        out4 = service.execute(
            session,
            _base_input(
                source="flowchart TD\nA-->C\n",
                output_format="png",
                live_preview=False,
                manual_render=False,
            ),
        )
        self.assertEqual(out4.status, "success")
        self.assertEqual(session[K.RENDERED_OUTPUT_BYTES], b"PNG")


if __name__ == "__main__":
    unittest.main()
