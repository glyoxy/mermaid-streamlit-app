from __future__ import annotations

import os
import tempfile
from pathlib import Path

DEFAULT_DATA_DIR_NAME = ".mermaid_studio"
_RESOLVED_DATA_DIR: Path | None = None


def _is_writable_directory(path: Path) -> bool:
    try:
        path.mkdir(parents=True, exist_ok=True)
        probe = path / ".write_probe"
        probe.write_text("ok", encoding="utf-8")
        probe.unlink(missing_ok=True)
        return True
    except OSError:
        return False


def resolve_data_dir(explicit_dir: Path | None = None) -> Path:
    if explicit_dir is not None:
        explicit_dir.mkdir(parents=True, exist_ok=True)
        return explicit_dir

    global _RESOLVED_DATA_DIR
    if _RESOLVED_DATA_DIR is not None and _is_writable_directory(_RESOLVED_DATA_DIR):
        return _RESOLVED_DATA_DIR

    candidates: list[Path] = []
    env_dir = os.getenv("MERMAID_STUDIO_HOME")
    if env_dir:
        candidates.append(Path(env_dir).expanduser())
    candidates.extend(
        [
            Path.home() / DEFAULT_DATA_DIR_NAME,
            Path.cwd() / DEFAULT_DATA_DIR_NAME,
            Path(tempfile.gettempdir()) / DEFAULT_DATA_DIR_NAME,
        ]
    )

    for candidate in candidates:
        if _is_writable_directory(candidate):
            _RESOLVED_DATA_DIR = candidate
            return candidate

    raise RuntimeError("Unable to find a writable local directory for Mermaid Studio data.")
