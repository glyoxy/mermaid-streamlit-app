import unittest

from app.project_store import (
    apply_project_payload_to_session,
    build_session_project_payload,
    mermaid_markdown_export,
    mermaid_source_export,
    reset_session_for_new_project,
)


class ProjectStoreTests(unittest.TestCase):
    def test_build_session_project_payload(self) -> None:
        session = {
            "project_name": "demo",
            "diagram_input": "flowchart TD\nA-->B\n",
            "theme": "default",
            "render_scale": 3.0,
            "output_format": "svg",
            "domain_mode": "AI System",
            "selected_template_id": "ai_rag_architecture",
            "project_notes": "notes",
            "export_preset": "Presentation",
            "project_created": "2026-01-01T00:00:00+00:00",
            "project_modified": "2026-01-02T00:00:00+00:00",
            "transparent_background": True,
        }
        payload = build_session_project_payload(session, {"primaryColor": "#000000"})
        self.assertEqual(payload["domain_mode"], "AI System")
        self.assertEqual(payload["selected_template_id"], "ai_rag_architecture")
        self.assertTrue(payload["transparent_background"])

    def test_apply_and_reset_session(self) -> None:
        session: dict[str, object] = {}
        payload = {
            "name": "loaded",
            "mermaid_source": "flowchart TD\nA-->B\n",
            "theme": "default",
            "scale": 2.0,
            "export_format": "pdf",
            "domain_mode": "Governance / Risk",
            "selected_template_id": "gov_decision_tree",
            "notes": "loaded notes",
            "export_preset": "Document",
            "created": "2026-01-01T00:00:00+00:00",
            "modified": "2026-01-02T00:00:00+00:00",
            "theme_variables": {},
            "transparent_background": False,
        }
        apply_project_payload_to_session(
            session,
            payload,
            domain_modes=["General Mermaid", "Governance / Risk"],
            export_presets=["Custom", "Document"],
            loaded_path="/tmp/demo.merproj.json",
        )
        self.assertEqual(session["project_name"], "loaded")
        self.assertEqual(session["domain_mode"], "Governance / Risk")
        self.assertEqual(session["last_loaded_project_path"], "/tmp/demo.merproj.json")

        reset_session_for_new_project(session, "graph TD\nA-->B\n", "General Mermaid")
        self.assertEqual(session["project_name"], "untitled-diagram")
        self.assertEqual(session["domain_mode"], "General Mermaid")
        self.assertEqual(session["diagram_input"], "graph TD\nA-->B\n")

    def test_source_exports(self) -> None:
        source = "flowchart TD\nA-->B\n"
        self.assertIn("```mermaid", mermaid_markdown_export(source).decode("utf-8"))
        self.assertEqual(mermaid_source_export(source).decode("utf-8"), source)


if __name__ == "__main__":
    unittest.main()
