import unittest

from app.state.keys import SessionKey as K
from app.state.model import AppState
from app.state.session_adapter import SessionAdapter


class SessionAdapterTests(unittest.TestCase):
    def test_to_app_state(self) -> None:
        session = {
            K.DIAGRAM_INPUT: "flowchart TD\nA-->B\n",
            K.PROJECT_NAME: "demo",
            K.DOMAIN_MODE: "AI System",
            K.OUTPUT_FORMAT: "png",
            K.RENDER_SCALE: 4.0,
            K.RENDERED_KEY: "abc",
            K.HISTORY: ["x", "y"],
            K.HISTORY_INDEX: 1,
        }
        adapter = SessionAdapter(session)
        state = adapter.to_app_state()
        self.assertEqual(state.document.source, "flowchart TD\nA-->B\n")
        self.assertEqual(state.project.name, "demo")
        self.assertEqual(state.project.domain_mode, "AI System")
        self.assertEqual(state.project.output_format, "png")
        self.assertEqual(state.project.render_scale, 4.0)
        self.assertEqual(state.render.rendered_key, "abc")
        self.assertEqual(state.history.history_index, 1)

    def test_apply_app_state(self) -> None:
        session: dict[str, object] = {}
        adapter = SessionAdapter(session)
        state = AppState()
        state.document.source = "graph TD\nA-->B\n"
        state.project.name = "project-x"
        state.project.domain_mode = "Governance / Risk"
        state.render.rendered_key = "key-1"
        state.ui.preview_zoom = 230
        adapter.apply_app_state(state)
        self.assertEqual(session[K.DIAGRAM_INPUT], "graph TD\nA-->B\n")
        self.assertEqual(session[K.PROJECT_NAME], "project-x")
        self.assertEqual(session[K.DOMAIN_MODE], "Governance / Risk")
        self.assertEqual(session[K.RENDERED_KEY], "key-1")
        self.assertEqual(session[K.PREVIEW_ZOOM], 230)


if __name__ == "__main__":
    unittest.main()

