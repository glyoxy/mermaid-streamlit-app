from __future__ import annotations

import hashlib
import io
import json
import os
import subprocess
import tempfile
import time
import zipfile
from datetime import datetime, timezone
from pathlib import Path

try:
    from .storage import DEFAULT_DATA_DIR_NAME, resolve_data_dir
except ImportError:
    from storage import DEFAULT_DATA_DIR_NAME, resolve_data_dir

DEFAULT_PROJECT_DIR = Path.home() / DEFAULT_DATA_DIR_NAME
PROJECT_DIR = DEFAULT_PROJECT_DIR
AUTOSAVE_DIR = PROJECT_DIR / "autosave"
RECENT_PROJECTS_FILE = PROJECT_DIR / "recent_projects.json"
SOURCE_EXTENSIONS = {".mmd", ".txt", ".md", ".markdown", ".mermaid"}
EXPORT_PRESET_TARGETS: dict[str, list[dict[str, object]]] = {
    "Custom": [],
    "Presentation": [
        {"output_format": "svg", "scale": 3.0, "transparent_background": True, "name": "presentation.svg"},
        {"output_format": "png", "scale": 3.0, "transparent_background": True, "name": "presentation.png"},
    ],
    "Document": [
        {"output_format": "pdf", "scale": 3.0, "transparent_background": False, "name": "document.pdf"},
        {"output_format": "svg", "scale": 3.0, "transparent_background": False, "name": "document.svg"},
    ],
    "Poster": [
        {"output_format": "png", "scale": 6.0, "transparent_background": False, "name": "poster.png"},
        {"output_format": "svg", "scale": 4.0, "transparent_background": False, "name": "poster.svg"},
    ],
    "Handout": [
        {"output_format": "pdf", "scale": 2.0, "transparent_background": False, "name": "handout.pdf"},
        {"output_format": "png", "scale": 2.0, "transparent_background": False, "name": "handout.png"},
    ],
    "High-res archive": [
        {"output_format": "svg", "scale": 4.0, "transparent_background": False, "name": "archive.svg"},
        {"output_format": "png", "scale": 8.0, "transparent_background": False, "name": "archive.png"},
        {"output_format": "pdf", "scale": 4.0, "transparent_background": False, "name": "archive.pdf"},
    ],
}


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _project_root(base_dir: Path | None = None) -> Path:
    if base_dir is not None:
        return Path(base_dir)

    env_dir = os.getenv("MERMAID_STUDIO_HOME")
    if env_dir:
        return Path(env_dir).expanduser()

    if PROJECT_DIR != DEFAULT_PROJECT_DIR:
        return PROJECT_DIR

    return resolve_data_dir()


def _autosave_dir(base_dir: Path | None = None) -> Path:
    if base_dir is not None:
        return Path(base_dir) / "autosave"
    if PROJECT_DIR != DEFAULT_PROJECT_DIR:
        return AUTOSAVE_DIR
    return _project_root() / "autosave"


def _recent_projects_file(base_dir: Path | None = None) -> Path:
    if base_dir is not None:
        return Path(base_dir) / "recent_projects.json"
    if PROJECT_DIR != DEFAULT_PROJECT_DIR:
        return RECENT_PROJECTS_FILE
    return _project_root() / "recent_projects.json"


def ensure_project_dirs(base_dir: Path | None = None) -> None:
    project_dir = _project_root(base_dir)
    autosave_dir = _autosave_dir(base_dir)
    project_dir.mkdir(parents=True, exist_ok=True)
    autosave_dir.mkdir(parents=True, exist_ok=True)


def safe_filename_base(raw_name: str) -> str:
    cleaned = "".join(ch if ch.isalnum() or ch in "._-" else "_" for ch in raw_name.strip())
    cleaned = cleaned.strip("._-")
    return cleaned or "diagram"


def export_mime(output_format: str) -> str:
    return {
        "svg": "image/svg+xml",
        "png": "image/png",
        "pdf": "application/pdf",
    }.get(output_format, "application/octet-stream")


def mermaid_source_text(source: str) -> str:
    return f"{source.rstrip()}\n"


def mermaid_markdown_text(source: str) -> str:
    return f"```mermaid\n{source.rstrip()}\n```\n"


def bundle_filename_base(project_name: str, domain_mode: str, export_preset: str) -> str:
    mode_slug = safe_filename_base(domain_mode.lower().replace(" / ", "-").replace(" ", "-"))
    preset_slug = safe_filename_base(export_preset.lower().replace(" ", "-"))
    project_slug = safe_filename_base(project_name)
    return f"{project_slug}-{mode_slug}-{preset_slug}-bundle"


def export_bundle_targets(
    export_preset: str,
    current_output_format: str,
    current_scale: float,
    transparent_background: bool,
) -> list[dict[str, object]]:
    if export_preset == "Custom":
        return [
            {
                "output_format": current_output_format,
                "scale": float(current_scale),
                "transparent_background": bool(transparent_background),
                "name": f"custom.{current_output_format}",
            }
        ]
    return [dict(item) for item in EXPORT_PRESET_TARGETS.get(export_preset, EXPORT_PRESET_TARGETS["Custom"])]


def build_export_bundle_bytes(
    project_payload: dict[str, object],
    rendered_assets: dict[str, bytes],
    export_preset: str,
) -> bytes:
    project_name = str(project_payload.get("name", "diagram"))
    domain_mode = str(project_payload.get("domain_mode", "general"))
    bundle_base = bundle_filename_base(project_name, domain_mode, export_preset)
    manifest = {
        "bundle_name": bundle_base,
        "export_preset": export_preset,
        "domain_mode": domain_mode,
        "files": sorted(rendered_assets.keys()),
    }
    notes = (
        f"Export preset: {export_preset}\n"
        f"Domain mode: {domain_mode}\n"
        "Bundle contents include rendered outputs, Mermaid source, Markdown wrapper, and project JSON.\n"
    )

    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED) as bundle:
        for filename, content in rendered_assets.items():
            bundle.writestr(filename, content)
        bundle.writestr("source/diagram.mmd", mermaid_source_text(str(project_payload.get("mermaid_source", ""))))
        bundle.writestr("source/diagram.md", mermaid_markdown_text(str(project_payload.get("mermaid_source", ""))))
        bundle.writestr("project/project.merproj.json", project_to_json(project_payload))
        bundle.writestr("bundle-manifest.json", json.dumps(manifest, indent=2, sort_keys=True))
        bundle.writestr("README.txt", notes)
    return buffer.getvalue()


def open_in_preview(output_bytes: bytes, output_format: str, filename_base: str) -> Path:
    preview_dir = Path(tempfile.gettempdir()) / "mermaid-streamlit-preview"
    preview_dir.mkdir(parents=True, exist_ok=True)
    preview_path = preview_dir / f"{safe_filename_base(filename_base)}-{int(time.time())}.{output_format}"
    preview_path.write_bytes(output_bytes)
    subprocess.Popen(["open", "-a", "Preview", str(preview_path)])
    return preview_path


def build_project_payload(
    name: str,
    mermaid_source: str,
    theme: str,
    scale: float,
    export_format: str,
    domain_mode: str = "General Mermaid",
    selected_template_id: str = "",
    notes: str = "",
    export_preset: str = "Custom",
    created: str | None = None,
    modified: str | None = None,
    theme_variables: dict[str, str] | None = None,
    transparent_background: bool = False,
) -> dict[str, object]:
    return {
        "name": name,
        "mermaid_source": mermaid_source,
        "theme": theme,
        "scale": scale,
        "export_format": export_format,
        "domain_mode": domain_mode,
        "selected_template_id": selected_template_id,
        "notes": notes,
        "export_preset": export_preset,
        "created": created or now_iso(),
        "modified": modified or now_iso(),
        "theme_variables": theme_variables or {},
        "transparent_background": transparent_background,
    }


def normalize_project_payload(payload: dict[str, object]) -> dict[str, object]:
    return {
        "name": str(payload.get("name", "untitled-diagram")),
        "mermaid_source": str(payload.get("mermaid_source", "")),
        "theme": str(payload.get("theme", "default")),
        "scale": float(payload.get("scale", 3.0)),
        "export_format": str(payload.get("export_format", "svg")),
        "domain_mode": str(payload.get("domain_mode", "General Mermaid")),
        "selected_template_id": str(payload.get("selected_template_id", "")),
        "notes": str(payload.get("notes", "")),
        "export_preset": str(payload.get("export_preset", "Custom")),
        "created": str(payload.get("created", now_iso())),
        "modified": str(payload.get("modified", now_iso())),
        "theme_variables": dict(payload.get("theme_variables", {})),
        "transparent_background": bool(payload.get("transparent_background", False)),
    }


def project_to_json(payload: dict[str, object]) -> str:
    return json.dumps(payload, indent=2, sort_keys=True)


def project_from_json(data: str) -> dict[str, object]:
    parsed = json.loads(data)
    if not isinstance(parsed, dict):
        raise ValueError("Project file must contain a JSON object.")
    return normalize_project_payload(parsed)


def project_hash(payload: dict[str, object]) -> str:
    stable = json.dumps(payload, sort_keys=True)
    return hashlib.sha256(stable.encode("utf-8")).hexdigest()


def save_project_to_path(path: str | Path, payload: dict[str, object]) -> Path:
    ensure_project_dirs()
    target = Path(path)
    target.write_text(project_to_json(payload), encoding="utf-8")
    add_recent_project(str(target))
    return target


def load_project_from_path(path: str | Path) -> dict[str, object]:
    raw = Path(path).read_text(encoding="utf-8")
    payload = project_from_json(raw)
    add_recent_project(str(path))
    return payload


def autosave_project(payload: dict[str, object]) -> Path:
    ensure_project_dirs()
    autosave_path = _autosave_dir() / "last_project.merproj.json"
    autosave_path.write_text(project_to_json(payload), encoding="utf-8")
    return autosave_path


def load_recent_projects(limit: int = 10) -> list[str]:
    ensure_project_dirs()
    recent_file = _recent_projects_file()
    if not recent_file.exists():
        return []
    try:
        data = json.loads(recent_file.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return []
    if not isinstance(data, list):
        return []
    cleaned = [str(item) for item in data if isinstance(item, str)]
    existing = [item for item in cleaned if Path(item).exists()]
    return existing[:limit]


def add_recent_project(path: str, limit: int = 10) -> None:
    ensure_project_dirs()
    current = load_recent_projects(limit=limit * 2)
    updated = [path] + [item for item in current if item != path]
    _recent_projects_file().write_text(json.dumps(updated[:limit], indent=2), encoding="utf-8")


def choose_open_project_path() -> str | None:
    try:
        import tkinter as tk
        from tkinter import filedialog
    except Exception:
        return None
    root = tk.Tk()
    root.withdraw()
    root.attributes("-topmost", True)
    try:
        file_path = filedialog.askopenfilename(
            title="Open Mermaid Project",
            filetypes=[("Mermaid Project", "*.merproj.json"), ("JSON", "*.json"), ("All Files", "*.*")],
        )
    finally:
        root.destroy()
    return file_path or None


def choose_open_source_path() -> str | None:
    try:
        import tkinter as tk
        from tkinter import filedialog
    except Exception:
        return None
    root = tk.Tk()
    root.withdraw()
    root.attributes("-topmost", True)
    try:
        file_path = filedialog.askopenfilename(
            title="Open Mermaid Source",
            filetypes=[
                ("Markdown", "*.md"),
                ("Markdown", "*.markdown"),
                ("Mermaid", "*.mmd"),
                ("Mermaid", "*.mermaid"),
                ("Text", "*.txt"),
                ("All Files", "*.*"),
            ],
        )
    finally:
        root.destroy()
    return file_path or None


def is_supported_source_path(path: str | Path) -> bool:
    return Path(path).suffix.lower() in SOURCE_EXTENSIONS


def load_source_from_path(path: str | Path) -> str:
    target = Path(path)
    if not is_supported_source_path(target):
        raise ValueError(
            f"Unsupported source file type: {target.suffix or '(none)'}; "
            "use .mmd, .txt, .md, .markdown, or .mermaid."
        )
    return target.read_text(encoding="utf-8", errors="replace")


def choose_save_project_path(default_name: str = "diagram.merproj.json") -> str | None:
    try:
        import tkinter as tk
        from tkinter import filedialog
    except Exception:
        return None
    root = tk.Tk()
    root.withdraw()
    root.attributes("-topmost", True)
    try:
        file_path = filedialog.asksaveasfilename(
            title="Save Mermaid Project",
            defaultextension=".merproj.json",
            initialfile=default_name,
            filetypes=[("Mermaid Project", "*.merproj.json"), ("JSON", "*.json"), ("All Files", "*.*")],
        )
    finally:
        root.destroy()
    return file_path or None
