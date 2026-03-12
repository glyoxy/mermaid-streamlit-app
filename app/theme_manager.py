from __future__ import annotations

import json
from pathlib import Path

try:
    from .storage import DEFAULT_DATA_DIR_NAME, resolve_data_dir
except ImportError:
    from storage import DEFAULT_DATA_DIR_NAME, resolve_data_dir

BUILTIN_THEMES = ["default", "neutral", "dark", "forest"]
DEFAULT_THEME_PROFILE_DIR = Path.home() / DEFAULT_DATA_DIR_NAME / "themes"
THEME_PROFILE_DIR = DEFAULT_THEME_PROFILE_DIR


def ensure_theme_dir(base_dir: Path | None = None) -> Path:
    if base_dir is not None:
        target = Path(base_dir)
    elif THEME_PROFILE_DIR != DEFAULT_THEME_PROFILE_DIR:
        target = THEME_PROFILE_DIR
    else:
        target = resolve_data_dir() / "themes"
    target.mkdir(parents=True, exist_ok=True)
    return target


def parse_theme_variables(raw_json: str) -> tuple[dict[str, str], str | None]:
    text = raw_json.strip()
    if not text:
        return {}, None
    try:
        parsed = json.loads(text)
    except json.JSONDecodeError as exc:
        return {}, f"Invalid theme variables JSON: {exc}"
    if not isinstance(parsed, dict):
        return {}, "Theme variables must be a JSON object."
    normalized: dict[str, str] = {}
    for key, value in parsed.items():
        normalized[str(key)] = str(value)
    return normalized, None


def list_theme_profiles(base_dir: Path | None = None) -> list[str]:
    folder = ensure_theme_dir(base_dir)
    return sorted(path.stem for path in folder.glob("*.json"))


def load_theme_profile(profile_name: str, base_dir: Path | None = None) -> dict[str, str]:
    folder = ensure_theme_dir(base_dir)
    path = folder / f"{profile_name}.json"
    if not path.exists():
        return {}
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        return {}
    return {str(key): str(value) for key, value in data.items()}


def save_theme_profile(
    profile_name: str,
    theme_variables: dict[str, str],
    base_dir: Path | None = None,
) -> Path:
    folder = ensure_theme_dir(base_dir)
    safe_name = profile_name.strip().replace(" ", "_") or "custom_theme"
    path = folder / f"{safe_name}.json"
    path.write_text(json.dumps(theme_variables, indent=2, sort_keys=True), encoding="utf-8")
    return path
