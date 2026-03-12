import unittest
from unittest.mock import patch

from app.renderer import (
    RenderRequest,
    _build_render_command,
    build_render_cache_key,
    detect_environment,
    is_large_diagram,
)


class RendererTests(unittest.TestCase):
    def test_cache_key_stable(self) -> None:
        req1 = RenderRequest(source="graph TD\nA-->B", output_format="svg", theme="default", scale=2.0)
        req2 = RenderRequest(source="graph TD\nA-->B", output_format="svg", theme="default", scale=2.0)
        self.assertEqual(build_render_cache_key(req1), build_render_cache_key(req2))

    def test_cache_key_changes_when_inputs_change(self) -> None:
        req1 = RenderRequest(source="graph TD\nA-->B", output_format="svg", theme="default", scale=2.0)
        req2 = RenderRequest(source="graph TD\nA-->C", output_format="svg", theme="default", scale=2.0)
        self.assertNotEqual(build_render_cache_key(req1), build_render_cache_key(req2))

    def test_large_diagram_detection(self) -> None:
        self.assertFalse(is_large_diagram("graph TD\nA-->B"))
        large = "graph TD\n" + ("A-->B\n" * 400)
        self.assertTrue(is_large_diagram(large))

    def test_environment_detection_returns_dataclass(self) -> None:
        env = detect_environment(timeout_seconds=1)
        self.assertTrue(hasattr(env, "node_path"))
        self.assertTrue(hasattr(env, "mermaid_cli_version"))
        self.assertIn(env.readiness, {"ready", "degraded", "blocked"})

    @patch("app.renderer._run_version")
    @patch("app.renderer._find_binary")
    @patch("app.renderer.importlib.util.find_spec")
    @patch("app.renderer._probe_module_version")
    def test_environment_detection_blocked_without_node_and_runner(
        self,
        mock_probe_module_version,
        mock_find_spec,
        mock_find_binary,
        mock_run_version,
    ) -> None:
        mock_probe_module_version.return_value = "1.0"
        mock_find_spec.return_value = object()
        mock_find_binary.return_value = None
        mock_run_version.return_value = None
        env = detect_environment(timeout_seconds=1)
        self.assertEqual(env.readiness, "blocked")
        self.assertTrue(any("Node.js LTS" in item for item in env.remediation))

    @patch("app.renderer._run_version")
    @patch("app.renderer._find_binary")
    @patch("app.renderer.importlib.util.find_spec")
    @patch("app.renderer._probe_module_version")
    def test_environment_detection_degraded_when_ace_missing(
        self,
        mock_probe_module_version,
        mock_find_spec,
        mock_find_binary,
        mock_run_version,
    ) -> None:
        mock_probe_module_version.return_value = "1.50.0"

        def find_binary_side_effect(name, fallbacks=()):
            mapping = {
                "node": "/usr/local/bin/node",
                "npm": "/usr/local/bin/npm",
                "npx": "/usr/local/bin/npx",
                "mmdc": None,
            }
            return mapping.get(name)

        mock_find_binary.side_effect = find_binary_side_effect

        def run_version_side_effect(command, timeout_seconds=5):
            if command[0] == "/usr/local/bin/node":
                return "v20.12.0"
            if command[0] == "/usr/local/bin/npm":
                return "10.8.0"
            if command[0] == "/usr/local/bin/npx":
                return "11.12.0"
            return None

        mock_run_version.side_effect = run_version_side_effect

        def find_spec_side_effect(name):
            if name == "streamlit_ace":
                return None
            return object()

        mock_find_spec.side_effect = find_spec_side_effect

        env = detect_environment(timeout_seconds=1)
        self.assertEqual(env.readiness, "degraded")
        self.assertIn("streamlit-ace", " ".join(env.notes).lower())

    @patch("app.renderer._run_version")
    @patch("app.renderer._resolve_command_binaries")
    def test_build_render_command_falls_back_to_npx_when_mmdc_probe_fails(
        self,
        mock_resolve_binaries,
        mock_run_version,
    ) -> None:
        mock_resolve_binaries.return_value = ("/usr/local/bin/npx", "/usr/local/bin/mmdc")
        mock_run_version.return_value = None
        request = RenderRequest(source="graph TD\nA-->B", output_format="svg", theme="default", scale=2.0)
        command = _build_render_command("in.mmd", "out.svg", request, None)
        self.assertEqual(command[0], "/usr/local/bin/npx")


if __name__ == "__main__":
    unittest.main()
