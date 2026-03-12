from __future__ import annotations

from collections.abc import Mapping, MutableMapping
from datetime import datetime, timezone
import json

try:
    from .exporter import build_project_payload, normalize_project_payload
except ImportError:
    from exporter import build_project_payload, normalize_project_payload


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def build_session_project_payload(
    session: Mapping[str, object],
    theme_variables: dict[str, str],
) -> dict[str, object]:
    return build_project_payload(
        name=str(session.get("project_name", "untitled-diagram")),
        mermaid_source=str(session.get("diagram_input", "")),
        theme=str(session.get("theme", "default")),
        scale=float(session.get("render_scale", 3.0)),
        export_format=str(session.get("output_format", "svg")),
        domain_mode=str(session.get("domain_mode", "General Mermaid")),
        selected_template_id=str(session.get("selected_template_id", "")),
        notes=str(session.get("project_notes", "")),
        export_preset=str(session.get("export_preset", "Custom")),
        created=str(session.get("project_created", now_iso())),
        modified=str(session.get("project_modified", now_iso())),
        theme_variables=theme_variables,
        transparent_background=bool(session.get("transparent_background", False)),
    )


def apply_project_payload_to_session(
    session: MutableMapping[str, object],
    payload: dict[str, object],
    domain_modes: list[str],
    export_presets: list[str],
    loaded_path: str = "",
) -> None:
    normalized = normalize_project_payload(payload)
    loaded_mode = str(normalized["domain_mode"])
    loaded_export_preset = str(normalized["export_preset"])

    session["project_name"] = str(normalized["name"])
    session["diagram_input"] = str(normalized["mermaid_source"])
    session["domain_mode"] = loaded_mode if loaded_mode in domain_modes else domain_modes[0]
    session["selected_template_id"] = str(normalized["selected_template_id"])
    session["project_notes"] = str(normalized["notes"])
    session["export_preset"] = loaded_export_preset if loaded_export_preset in export_presets else export_presets[0]
    session["theme"] = str(normalized["theme"])
    session["render_scale"] = float(normalized["scale"])
    session["output_format"] = str(normalized["export_format"])
    session["project_created"] = str(normalized["created"])
    session["project_modified"] = str(normalized["modified"])
    session["transparent_background"] = bool(normalized["transparent_background"])
    session["theme_variables_text"] = json.dumps(normalized["theme_variables"], indent=2)
    session["history"] = [session["diagram_input"]]
    session["history_index"] = 0
    session["last_loaded_project_path"] = loaded_path
    session["render_notice"] = f"Loaded project: {session['project_name']}"


def reset_session_for_new_project(
    session: MutableMapping[str, object],
    default_diagram: str,
    default_domain_mode: str,
) -> None:
    session["project_name"] = "untitled-diagram"
    session["project_notes"] = ""
    session["domain_mode"] = default_domain_mode
    session["selected_template_id"] = ""
    session["export_preset"] = "Custom"
    session["diagram_input"] = default_diagram
    session["history"] = [default_diagram]
    session["history_index"] = 0
    session["rendered_output_bytes"] = None
    session["rendered_output_name"] = None
    session["rendered_key"] = None
    session["export_bundle_bytes"] = None
    session["export_bundle_name"] = None
    session["highres_png_bytes"] = None
    session["render_error"] = None
    session["project_created"] = now_iso()
    session["project_modified"] = now_iso()
    session["render_notice"] = "Started a new project."


def mermaid_markdown_export(source: str) -> bytes:
    return f"```mermaid\n{source.rstrip()}\n```\n".encode("utf-8")


def mermaid_source_export(source: str) -> bytes:
    return f"{source.rstrip()}\n".encode("utf-8")
