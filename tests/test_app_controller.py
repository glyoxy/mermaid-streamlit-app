import unittest

from app.controller.app_controller import AppController


class AppControllerTests(unittest.TestCase):
    def test_render_entrypoint_debounce(self) -> None:
        controller = AppController()
        decision = controller.render_entrypoint(
            source="flowchart TD\nA-->B\n",
            output_format="svg",
            theme="default",
            scale=3.0,
            transparent_background=False,
            theme_variables={},
            timeout_seconds=30,
            live_preview=True,
            manual_render=False,
            debounce_ms=800,
            last_change_ts=10_000_000_000.0,  # future timestamp forces rerun path
            is_large_diagram=False,
            rendered_output_exists=False,
            rendered_key=None,
        )
        self.assertTrue(decision.should_rerun)
        self.assertFalse(decision.needs_fresh_render)

    def test_project_entrypoints(self) -> None:
        controller = AppController()
        session: dict[str, object] = {
            "project_name": "demo",
            "diagram_input": "flowchart TD\nA-->B\n",
            "theme": "default",
            "render_scale": 3.0,
            "output_format": "svg",
            "domain_mode": "General Mermaid",
            "selected_template_id": "",
            "project_notes": "",
            "export_preset": "Custom",
            "project_created": "2026-01-01T00:00:00+00:00",
            "project_modified": "2026-01-01T00:00:00+00:00",
            "transparent_background": False,
        }
        payload = controller.project_build_entrypoint(session, {})
        self.assertEqual(payload["name"], "demo")


if __name__ == "__main__":
    unittest.main()

