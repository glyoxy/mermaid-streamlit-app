import unittest
from pathlib import Path
from unittest.mock import patch

from app.state.keys import SessionKey as K
import app.state_manager as state_manager


class StateMutationConsolidationTests(unittest.TestCase):
    def test_apply_preset_preserves_behavior(self) -> None:
        session = {
            K.DIAGRAM_INPUT: "graph TD\nA-->B",
            K.PROJECT_NAME: "old-name",
            K.HISTORY: ["graph TD\nA-->B"],
            K.HISTORY_INDEX: 0,
            K.EDITOR_REVISION: 0,
            K.LAST_CHANGE_TS: 0.0,
            K.PROJECT_MODIFIED: "",
        }
        with patch.object(state_manager.st, "session_state", session):
            state_manager.apply_preset("flowchart TD\nX-->Y", "Flow Chart")

        self.assertEqual(session[K.DIAGRAM_INPUT], "flowchart TD\nX-->Y")
        self.assertEqual(session[K.PROJECT_NAME], "flow-chart")
        self.assertEqual(session[K.HISTORY][-1], "flowchart TD\nX-->Y")
        self.assertEqual(session[K.HISTORY_INDEX], 1)

    def test_append_snippet_preserves_behavior(self) -> None:
        source = "graph TD\nA-->B\n"
        session = {
            K.DIAGRAM_INPUT: source,
            K.HISTORY: [source],
            K.HISTORY_INDEX: 0,
            K.EDITOR_REVISION: 0,
            K.LAST_CHANGE_TS: 0.0,
            K.PROJECT_MODIFIED: "",
        }
        with patch.object(state_manager.st, "session_state", session):
            state_manager.append_snippet("B-->C")

        self.assertIn("B-->C", session[K.DIAGRAM_INPUT])
        self.assertEqual(session[K.HISTORY][-1], session[K.DIAGRAM_INPUT])
        self.assertEqual(session[K.HISTORY_INDEX], 1)

    def test_undo_redo_restores_diagram_input(self) -> None:
        session = {
            K.DIAGRAM_INPUT: "state C",
            K.HISTORY: ["state A", "state B", "state C"],
            K.HISTORY_INDEX: 2,
            K.EDITOR_REVISION: 0,
            K.LAST_CHANGE_TS: 0.0,
            K.PROJECT_MODIFIED: "",
        }
        with patch.object(state_manager.st, "session_state", session):
            state_manager.undo()
            self.assertEqual(session[K.DIAGRAM_INPUT], "state B")
            state_manager.redo()
            self.assertEqual(session[K.DIAGRAM_INPUT], "state C")

    def test_editor_migration_now_patterns_removed(self) -> None:
        source = Path("app/editor.py").read_text(encoding="utf-8")
        self.assertNotIn("st.session_state.get(K.EDITOR_REVISION", source)
        self.assertNotIn("st.session_state.get(K.DIAGRAM_INPUT", source)
        self.assertNotIn("st.session_state[K.DIAGRAM_INPUT] =", source)
        self.assertNotIn("st.session_state[K.ACE_AVAILABLE] =", source)
        self.assertNotIn("st.session_state.get(K.SNIPPET_NAME", source)
        self.assertNotIn("st.session_state[K.SNIPPET_NAME] =", source)

    def test_state_manager_migration_now_patterns_removed(self) -> None:
        source = Path("app/state_manager.py").read_text(encoding="utf-8")
        self.assertNotIn("st.session_state[K.DIAGRAM_INPUT] =", source)
        self.assertNotIn("st.session_state[K.PROJECT_NAME] =", source)


if __name__ == "__main__":
    unittest.main()
