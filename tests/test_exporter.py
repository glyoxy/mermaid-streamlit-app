import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import app.exporter as exporter


class ExporterTests(unittest.TestCase):
    def test_safe_filename_base(self) -> None:
        self.assertEqual(exporter.safe_filename_base(" clinical/workflow v1 "), "clinical_workflow_v1")
        self.assertEqual(exporter.safe_filename_base("..."), "diagram")

    def test_project_roundtrip_json(self) -> None:
        payload = exporter.build_project_payload(
            name="demo",
            mermaid_source="graph TD\nA-->B",
            theme="default",
            scale=2.5,
            export_format="svg",
            domain_mode="Clinical Pathway",
            selected_template_id="clinical_gp_assessment_algorithm",
            notes="Demo project",
            export_preset="Document",
            created="2026-01-01T00:00:00+00:00",
            modified="2026-01-01T00:00:00+00:00",
        )
        serialized = exporter.project_to_json(payload)
        loaded = exporter.project_from_json(serialized)
        self.assertEqual(loaded["name"], "demo")
        self.assertEqual(loaded["export_format"], "svg")
        self.assertEqual(loaded["scale"], 2.5)
        self.assertEqual(loaded["domain_mode"], "Clinical Pathway")
        self.assertEqual(loaded["selected_template_id"], "clinical_gp_assessment_algorithm")
        self.assertEqual(loaded["notes"], "Demo project")
        self.assertEqual(loaded["export_preset"], "Document")

    def test_recent_projects_and_autosave(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            base = Path(tmpdir)
            with patch.object(exporter, "PROJECT_DIR", base), patch.object(
                exporter, "AUTOSAVE_DIR", base / "autosave"
            ), patch.object(exporter, "RECENT_PROJECTS_FILE", base / "recent_projects.json"):
                payload = exporter.build_project_payload(
                    name="tmp",
                    mermaid_source="graph TD\nA-->B",
                    theme="default",
                    scale=3.0,
                    export_format="png",
                )
                saved = exporter.autosave_project(payload)
                self.assertTrue(saved.exists())
                target = base / "project.merproj.json"
                exporter.save_project_to_path(target, payload)
                recent = exporter.load_recent_projects()
                self.assertIn(str(target), recent)

    def test_resolve_data_dir_fallback(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            base = Path(tmpdir)
            with patch.object(exporter, "PROJECT_DIR", exporter.DEFAULT_PROJECT_DIR), patch.object(
                exporter, "AUTOSAVE_DIR", exporter.DEFAULT_PROJECT_DIR / "autosave"
            ), patch.object(
                exporter,
                "RECENT_PROJECTS_FILE",
                exporter.DEFAULT_PROJECT_DIR / "recent_projects.json",
            ), patch("app.exporter.resolve_data_dir", return_value=base):
                exporter.ensure_project_dirs()
                self.assertTrue((base / "autosave").exists())
                exporter.add_recent_project(str(base / "demo.merproj.json"))
                self.assertTrue((base / "recent_projects.json").exists())

    def test_source_path_support_and_load(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            base = Path(tmpdir)
            md_path = base / "diagram.md"
            md_path.write_text("```mermaid\\ngraph TD\\nA-->B\\n```", encoding="utf-8")
            self.assertTrue(exporter.is_supported_source_path(md_path))
            self.assertIn("graph TD", exporter.load_source_from_path(md_path))

            bad_path = base / "diagram.json"
            bad_path.write_text("{}", encoding="utf-8")
            self.assertFalse(exporter.is_supported_source_path(bad_path))
            with self.assertRaises(ValueError):
                exporter.load_source_from_path(bad_path)

    def test_export_bundle_targets_and_bundle(self) -> None:
        targets = exporter.export_bundle_targets("Document", "svg", 2.0, False)
        self.assertEqual([item["output_format"] for item in targets], ["pdf", "svg"])

        payload = exporter.build_project_payload(
            name="bundle-demo",
            mermaid_source="flowchart TD\nA-->B\n",
            theme="default",
            scale=3.0,
            export_format="svg",
            domain_mode="Clinical Pathway",
            export_preset="Document",
        )
        bundle = exporter.build_export_bundle_bytes(
            project_payload=payload,
            rendered_assets={"document.svg": b"<svg></svg>", "document.pdf": b"%PDF-demo"},
            export_preset="Document",
        )
        self.assertGreater(len(bundle), 50)
        self.assertIn("clinical-pathway", exporter.bundle_filename_base("bundle demo", "Clinical Pathway", "Document"))


if __name__ == "__main__":
    unittest.main()
