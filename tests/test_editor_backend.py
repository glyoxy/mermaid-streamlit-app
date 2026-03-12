import unittest

from app.editor_backend import filter_snippets, resolve_editor_backend


class EditorBackendTests(unittest.TestCase):
    def test_resolve_backend_fallback(self) -> None:
        info = resolve_editor_backend("ace", ace_available=False)
        self.assertEqual(info.resolved, "text_area")
        self.assertIsNotNone(info.reason)

    def test_resolve_backend_accepts_text_area(self) -> None:
        info = resolve_editor_backend("text_area", ace_available=False)
        self.assertEqual(info.resolved, "text_area")
        self.assertIsNone(info.reason)

    def test_filter_snippets(self) -> None:
        snippets = {
            "Decision Node": "A{X}",
            "GitGraph Starter": "gitGraph",
            "Timeline Section Starter": "timeline",
        }
        filtered = filter_snippets(snippets, "time")
        self.assertIn("Timeline Section Starter", filtered)
        self.assertNotIn("Decision Node", filtered)


if __name__ == "__main__":
    unittest.main()

