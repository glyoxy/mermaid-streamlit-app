import unittest

from app.diagnostics import explain_error


class DiagnosticsTests(unittest.TestCase):
    def test_explain_npx_error(self) -> None:
        msg = explain_error("[Errno 2] No such file or directory: 'npx'")
        self.assertIn("npx", msg.lower())

    def test_explain_timeout_error(self) -> None:
        msg = explain_error("Render timeout after 30s.")
        self.assertIn("timed out", msg.lower())

    def test_explain_missing_runner(self) -> None:
        msg = explain_error("Could not find Mermaid CLI runner.")
        self.assertIn("mermaid cli runner", msg.lower())

    def test_explain_none(self) -> None:
        self.assertIsNone(explain_error(None))


if __name__ == "__main__":
    unittest.main()
