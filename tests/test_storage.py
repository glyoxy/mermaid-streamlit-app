import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import app.storage as storage


class StorageTests(unittest.TestCase):
    def test_resolve_data_dir_explicit(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            target = Path(tmpdir) / "studio"
            resolved = storage.resolve_data_dir(explicit_dir=target)
            self.assertEqual(resolved, target)
            self.assertTrue(target.exists())

    def test_resolve_data_dir_prefers_env(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            with patch.dict("os.environ", {"MERMAID_STUDIO_HOME": tmpdir}, clear=False):
                storage._RESOLVED_DATA_DIR = None
                resolved = storage.resolve_data_dir()
                self.assertEqual(resolved, Path(tmpdir))


if __name__ == "__main__":
    unittest.main()
