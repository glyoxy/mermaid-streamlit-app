import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import app.theme_manager as theme_manager
from app.theme_manager import (
    list_theme_profiles,
    load_theme_profile,
    parse_theme_variables,
    save_theme_profile,
)


class ThemeManagerTests(unittest.TestCase):
    def test_parse_theme_variables(self) -> None:
        parsed, error = parse_theme_variables('{"primaryColor":"#123456"}')
        self.assertIsNone(error)
        self.assertEqual(parsed["primaryColor"], "#123456")

    def test_parse_invalid_theme_variables(self) -> None:
        _, error = parse_theme_variables("[]")
        self.assertIsNotNone(error)

    def test_save_and_load_profile(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            base = Path(tmpdir)
            save_theme_profile("corp", {"primaryColor": "#005f73"}, base_dir=base)
            names = list_theme_profiles(base_dir=base)
            self.assertIn("corp", names)
            loaded = load_theme_profile("corp", base_dir=base)
            self.assertEqual(loaded["primaryColor"], "#005f73")

    def test_theme_dir_fallback(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            base = Path(tmpdir)
            with patch.object(
                theme_manager,
                "THEME_PROFILE_DIR",
                theme_manager.DEFAULT_THEME_PROFILE_DIR,
            ), patch("app.theme_manager.resolve_data_dir", return_value=base):
                saved = theme_manager.save_theme_profile("ops", {"fontSize": "16px"})
                self.assertEqual(saved.parent, base / "themes")
                self.assertTrue(saved.exists())


if __name__ == "__main__":
    unittest.main()
