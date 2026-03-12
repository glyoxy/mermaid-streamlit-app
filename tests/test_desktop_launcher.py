import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import desktop_launcher


class DesktopLauncherPreflightTests(unittest.TestCase):
    def test_preflight_blocked_when_python_missing(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            log_path = Path(tmpdir) / "desktop.log"
            with patch.object(desktop_launcher, "PYTHON_BIN", Path(tmpdir) / "missing_python"), patch.object(
                desktop_launcher, "STREAMLIT_APP", Path(__file__)
            ), patch.object(desktop_launcher, "LAUNCH_LOG", log_path), patch.object(
                desktop_launcher, "webview", object()
            ), patch.object(
                desktop_launcher,
                "detect_environment",
                return_value=SimpleNamespace(readiness="ready", summary="ok", remediation=[]),
            ):
                result = desktop_launcher._run_desktop_preflight()
        self.assertEqual(result.readiness, "blocked")

    def test_preflight_ready_when_all_core_checks_pass(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            log_path = Path(tmpdir) / "desktop.log"
            with patch.object(desktop_launcher, "PYTHON_BIN", Path(__file__)), patch.object(
                desktop_launcher, "STREAMLIT_APP", Path(__file__)
            ), patch.object(desktop_launcher, "LAUNCH_LOG", log_path), patch.object(
                desktop_launcher, "_probe_python_runtime", return_value=(True, "probe ok")
            ), patch.object(desktop_launcher, "webview", object()), patch.object(
                desktop_launcher,
                "detect_environment",
                return_value=SimpleNamespace(readiness="ready", summary="ok", remediation=[]),
            ):
                result = desktop_launcher._run_desktop_preflight()
        self.assertEqual(result.readiness, "ready")

    def test_preflight_blocked_when_environment_reports_blocked(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            log_path = Path(tmpdir) / "desktop.log"
            with patch.object(desktop_launcher, "PYTHON_BIN", Path(__file__)), patch.object(
                desktop_launcher, "STREAMLIT_APP", Path(__file__)
            ), patch.object(desktop_launcher, "LAUNCH_LOG", log_path), patch.object(
                desktop_launcher, "_probe_python_runtime", return_value=(True, "probe ok")
            ), patch.object(desktop_launcher, "webview", object()), patch.object(
                desktop_launcher,
                "detect_environment",
                return_value=SimpleNamespace(
                    readiness="blocked",
                    summary="blocked deps",
                    remediation=["Install Node.js"],
                ),
            ):
                result = desktop_launcher._run_desktop_preflight()
        self.assertEqual(result.readiness, "blocked")
        self.assertIn("Install Node.js", result.remediation)


if __name__ == "__main__":
    unittest.main()
