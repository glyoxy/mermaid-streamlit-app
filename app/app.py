from __future__ import annotations

import json
import os
import signal
import sys
import threading
import time
from pathlib import Path

import streamlit as st

APP_DIR = Path(__file__).resolve().parent
ROOT_DIR = APP_DIR.parent
for path in (str(ROOT_DIR), str(APP_DIR)):
    if path not in sys.path:
        sys.path.insert(0, path)

try:
    from app.controller.app_controller import AppController
    from app.editor_backend import detect_ace_available
    from app.diagnostics import build_snapshot, explain_error, snapshot_to_rows
    from app.editor import render_diagram_tips, render_editor_panel, render_snippet_panel
    from app.exporter import (
        SOURCE_EXTENSIONS,
        autosave_project,
        choose_open_project_path,
        choose_open_source_path,
        choose_save_project_path,
        export_mime,
        load_source_from_path,
        load_project_from_path,
        load_recent_projects,
        open_in_preview,
        project_from_json,
        project_hash,
        project_to_json,
        safe_filename_base,
        save_project_to_path,
    )
    from app.presets import DEFAULT_DIAGRAM, PRESET_DIAGRAMS, extract_mermaid_code
    from app.preview import render_preview
    from app.renderer import RenderRequest, detect_environment, is_large_diagram, render_diagram
    from app.state_manager import (
        apply_preset,
        bump_editor_revision,
        init_state,
        push_history_snapshot,
        redo,
        undo,
    )
    from app.project_store import mermaid_markdown_export, mermaid_source_export
    from app.render.service import RenderLifecycleInput, RenderLifecycleService
    from app.state.keys import SessionKey as K
    from app.state.session_adapter import SessionAdapter
    from app.template_registry import (
        DEFAULT_DOMAIN_MODE,
        DOMAIN_MODES,
        get_template_by_id,
        load_template_catalog,
        mode_guidance,
        templates_for_mode,
    )
    from app.theme_manager import (
        BUILTIN_THEMES,
        list_theme_profiles,
        load_theme_profile,
        parse_theme_variables,
        save_theme_profile,
    )
    from app.validation import estimate_node_count
    from app.generator_ai import build_ai_system_diagram
    from app.generator_clinical import build_clinical_pathway
    from app.generator_governance import build_governance_flow
    from app.ui_diagnostics import render_diagnostics_panel
    from app.ui_editor import render_editor_workspace
    from app.ui_preview import render_preview_section
    from app.ui_sidebar import render_sidebar_controls
    from app.ui_topbar import render_topbar
except ModuleNotFoundError:
    from controller.app_controller import AppController
    from editor_backend import detect_ace_available
    from diagnostics import build_snapshot, explain_error, snapshot_to_rows
    from editor import render_diagram_tips, render_editor_panel, render_snippet_panel
    from exporter import (
        SOURCE_EXTENSIONS,
        autosave_project,
        choose_open_project_path,
        choose_open_source_path,
        choose_save_project_path,
        export_mime,
        load_source_from_path,
        load_project_from_path,
        load_recent_projects,
        open_in_preview,
        project_from_json,
        project_hash,
        project_to_json,
        safe_filename_base,
        save_project_to_path,
    )
    from presets import DEFAULT_DIAGRAM, PRESET_DIAGRAMS, extract_mermaid_code
    from preview import render_preview
    from renderer import RenderRequest, detect_environment, is_large_diagram, render_diagram
    from state_manager import apply_preset, bump_editor_revision, init_state, push_history_snapshot, redo, undo
    from project_store import mermaid_markdown_export, mermaid_source_export
    from render.service import RenderLifecycleInput, RenderLifecycleService
    from state.keys import SessionKey as K
    from state.session_adapter import SessionAdapter
    from template_registry import (
        DEFAULT_DOMAIN_MODE,
        DOMAIN_MODES,
        get_template_by_id,
        load_template_catalog,
        mode_guidance,
        templates_for_mode,
    )
    from theme_manager import (
        BUILTIN_THEMES,
        list_theme_profiles,
        load_theme_profile,
        parse_theme_variables,
        save_theme_profile,
    )
    from validation import estimate_node_count
    from generator_ai import build_ai_system_diagram
    from generator_clinical import build_clinical_pathway
    from generator_governance import build_governance_flow
    from ui_diagnostics import render_diagnostics_panel
    from ui_editor import render_editor_workspace
    from ui_preview import render_preview_section
    from ui_sidebar import render_sidebar_controls
    from ui_topbar import render_topbar

APP_TITLE = "Mermaid Diagram Studio"
EXPORT_PRESETS = ["Custom", "Presentation", "Document", "Poster", "Handout", "High-res archive"]
CONTROLLER = AppController()
RENDER_SERVICE = RenderLifecycleService()


def _adapter() -> SessionAdapter:
    return SessionAdapter(st.session_state)


def _set_zoom(value: int) -> None:
    session = _adapter()
    session.set(K.PREVIEW_ZOOM, value)
    session.set(K.FIT_TO_WIDTH, False)


def _set_fit_to_width() -> None:
    _adapter().set(K.FIT_TO_WIDTH, True)


def _disable_fit_to_width() -> None:
    _adapter().set(K.FIT_TO_WIDTH, False)


def _close_app() -> None:
    _adapter().set(K.CLOSE_REQUESTED, True)
    threading.Timer(0.5, lambda: os.kill(os.getpid(), signal.SIGTERM)).start()


def _load_uploaded_code() -> None:
    session = _adapter()
    uploaded = session.get(K.UPLOAD_FILE)
    if uploaded is None:
        return
    suffix = Path(uploaded.name).suffix.lower()
    if suffix and suffix not in SOURCE_EXTENSIONS:
        session.set(
            K.RENDER_ERROR,
            f"Unsupported upload type: {suffix}. Use .mmd, .txt, .md, .markdown, or .mermaid."
        )
        return
    decoded = uploaded.getvalue().decode("utf-8", errors="replace")
    session.set(K.DIAGRAM_INPUT, extract_mermaid_code(decoded))
    bump_editor_revision()
    push_history_snapshot()
    session.set(K.RENDER_ERROR, None)


def _open_native_source() -> None:
    session = _adapter()
    source_path = choose_open_source_path()
    if not source_path:
        return
    try:
        decoded = load_source_from_path(source_path)
    except Exception as exc:
        session.set(K.RENDER_ERROR, f"Source open failed: {exc}")
        return
    session.set(K.DIAGRAM_INPUT, extract_mermaid_code(decoded))
    bump_editor_revision()
    push_history_snapshot()
    session.set(K.RENDER_ERROR, None)
    session.set(K.RENDER_NOTICE, f"Loaded source: {Path(source_path).name}")


def _split_multiline_items(raw: str) -> list[str]:
    normalized = raw.replace(",", "\n")
    return [line.strip() for line in normalized.splitlines() if line.strip()]


def _apply_selected_domain_template() -> None:
    session = _adapter()
    template_id = str(session.get(K.SELECTED_TEMPLATE_ID, ""))
    if not template_id:
        return
    template = get_template_by_id(template_id)
    if template is None:
        session.set(K.RENDER_ERROR, "Selected template not found in registry.")
        return
    session.set(K.DIAGRAM_INPUT, template.source)
    session.set(K.PROJECT_NAME, safe_filename_base(template.name).replace("_", "-"))
    session.set(K.DOMAIN_MODE, template.domain_mode)
    session.set(K.SELECTED_TEMPLATE_ID, template.template_id)
    bump_editor_revision()
    push_history_snapshot()
    session.set(K.RENDER_NOTICE, f"Loaded template: {template.name}")


def _generate_clinical_from_form() -> None:
    session = _adapter()
    source = build_clinical_pathway(
        title=str(session.get(K.CLINICAL_TITLE, "")),
        start_point=str(session.get(K.CLINICAL_START_POINT, "")),
        assessments=_split_multiline_items(str(session.get(K.CLINICAL_ASSESSMENTS, ""))),
        decision_nodes=_split_multiline_items(str(session.get(K.CLINICAL_DECISIONS, ""))),
        branch_outcomes=_split_multiline_items(str(session.get(K.CLINICAL_OUTCOMES, ""))),
        referrals=_split_multiline_items(str(session.get(K.CLINICAL_REFERRALS, ""))),
        treatments=_split_multiline_items(str(session.get(K.CLINICAL_TREATMENTS, ""))),
        follow_up_points=_split_multiline_items(str(session.get(K.CLINICAL_FOLLOWUPS, ""))),
    )
    session.set(K.DIAGRAM_INPUT, source)
    session.set(K.DOMAIN_MODE, "Clinical Pathway")
    session.set(K.SELECTED_TEMPLATE_ID, "")
    session.set(K.PROJECT_NAME, safe_filename_base(str(session.get(K.CLINICAL_TITLE, "clinical-pathway"))))
    bump_editor_revision()
    push_history_snapshot()
    session.set(K.RENDER_NOTICE, "Generated clinical pathway from guided form.")


def _generate_ai_from_form() -> None:
    session = _adapter()
    source = build_ai_system_diagram(
        title=str(session.get(K.AI_TITLE, "")),
        data_sources=_split_multiline_items(str(session.get(K.AI_DATA_SOURCES, ""))),
        storage_layers=_split_multiline_items(str(session.get(K.AI_STORAGE_LAYERS, ""))),
        embedding_steps=_split_multiline_items(str(session.get(K.AI_EMBEDDING_STEPS, ""))),
        orchestration_layer=str(session.get(K.AI_ORCHESTRATION_LAYER, "")),
        interfaces=_split_multiline_items(str(session.get(K.AI_INTERFACES, ""))),
        outputs=_split_multiline_items(str(session.get(K.AI_OUTPUTS, ""))),
        feedback_loops=_split_multiline_items(str(session.get(K.AI_FEEDBACK_LOOPS, ""))),
    )
    session.set(K.DIAGRAM_INPUT, source)
    session.set(K.DOMAIN_MODE, "AI System")
    session.set(K.SELECTED_TEMPLATE_ID, "")
    session.set(K.PROJECT_NAME, safe_filename_base(str(session.get(K.AI_TITLE, "ai-system"))))
    bump_editor_revision()
    push_history_snapshot()
    session.set(K.RENDER_NOTICE, "Generated AI system diagram from guided form.")


def _generate_governance_from_form() -> None:
    session = _adapter()
    source = build_governance_flow(
        title=str(session.get(K.GOV_TITLE, "")),
        issue_trigger=str(session.get(K.GOV_ISSUE_TRIGGER, "")),
        triage_steps=_split_multiline_items(str(session.get(K.GOV_TRIAGE_STEPS, ""))),
        review_body=str(session.get(K.GOV_REVIEW_BODY, "")),
        escalation_thresholds=_split_multiline_items(str(session.get(K.GOV_ESCALATION_THRESHOLDS, ""))),
        approvals=_split_multiline_items(str(session.get(K.GOV_APPROVALS, ""))),
        final_actions=_split_multiline_items(str(session.get(K.GOV_FINAL_ACTIONS, ""))),
    )
    session.set(K.DIAGRAM_INPUT, source)
    session.set(K.DOMAIN_MODE, "Governance / Risk")
    session.set(K.SELECTED_TEMPLATE_ID, "")
    session.set(K.PROJECT_NAME, safe_filename_base(str(session.get(K.GOV_TITLE, "governance-workflow"))))
    bump_editor_revision()
    push_history_snapshot()
    session.set(K.RENDER_NOTICE, "Generated governance flow from guided form.")


def _apply_export_preset() -> None:
    session = _adapter()
    preset = str(session.get(K.EXPORT_PRESET, "Custom"))
    if preset == "Presentation":
        session.set(K.OUTPUT_FORMAT, "svg")
        session.set(K.RENDER_SCALE, 3.0)
        session.set(K.TRANSPARENT_BACKGROUND, True)
    elif preset == "Document":
        session.set(K.OUTPUT_FORMAT, "pdf")
        session.set(K.RENDER_SCALE, 3.0)
        session.set(K.TRANSPARENT_BACKGROUND, False)
    elif preset == "Poster":
        session.set(K.OUTPUT_FORMAT, "png")
        session.set(K.RENDER_SCALE, 6.0)
        session.set(K.TRANSPARENT_BACKGROUND, False)
    elif preset == "Handout":
        session.set(K.OUTPUT_FORMAT, "pdf")
        session.set(K.RENDER_SCALE, 2.0)
        session.set(K.TRANSPARENT_BACKGROUND, False)
    elif preset == "High-res archive":
        session.set(K.OUTPUT_FORMAT, "png")
        session.set(K.RENDER_SCALE, 8.0)
        session.set(K.TRANSPARENT_BACKGROUND, False)


def _apply_selected_preset() -> None:
    session = _adapter()
    preset_name = str(session.get(K.PRESET_NAME, "Flowchart"))
    session.set(K.DOMAIN_MODE, DEFAULT_DOMAIN_MODE)
    session.set(K.SELECTED_TEMPLATE_ID, "")
    apply_preset(PRESET_DIAGRAMS[preset_name], preset_name)


def _current_project_payload() -> dict[str, object]:
    session = _adapter()
    theme_variables, _ = parse_theme_variables(str(session.get(K.THEME_VARIABLES_TEXT, "{}")))
    return CONTROLLER.project_build_entrypoint(session.raw, theme_variables)


def _apply_project_payload(payload: dict[str, object], loaded_path: str = "") -> None:
    CONTROLLER.project_apply_entrypoint(
        _adapter().raw,
        payload,
        domain_modes=DOMAIN_MODES,
        export_presets=EXPORT_PRESETS,
        loaded_path=loaded_path,
    )
    bump_editor_revision()


def _load_project_from_uploader() -> None:
    session = _adapter()
    uploaded = session.get(K.PROJECT_UPLOAD)
    if uploaded is None:
        return
    try:
        payload = project_from_json(uploaded.getvalue().decode("utf-8", errors="replace"))
    except Exception as exc:
        session.set(K.RENDER_ERROR, f"Project load failed: {exc}")
        return
    _apply_project_payload(payload)


def _open_native_project() -> None:
    session = _adapter()
    project_path = choose_open_project_path()
    if not project_path:
        return
    try:
        payload = load_project_from_path(project_path)
    except Exception as exc:
        session.set(K.RENDER_ERROR, f"Native open failed: {exc}")
        return
    _apply_project_payload(payload, loaded_path=project_path)


def _open_recent_project() -> None:
    session = _adapter()
    project_path = str(session.get(K.RECENT_PROJECT_SELECTED, ""))
    if not project_path:
        return
    try:
        payload = load_project_from_path(project_path)
    except Exception as exc:
        session.set(K.RENDER_ERROR, f"Recent project load failed: {exc}")
        return
    _apply_project_payload(payload, loaded_path=project_path)


def _new_project() -> None:
    CONTROLLER.project_new_entrypoint(_adapter().raw, DEFAULT_DIAGRAM, DEFAULT_DOMAIN_MODE)
    bump_editor_revision()


def _generate_export_bundle() -> None:
    session = _adapter()
    theme_vars, parse_error = parse_theme_variables(str(session.get(K.THEME_VARIABLES_TEXT, "{}")))
    if parse_error:
        session.set(K.RENDER_ERROR, parse_error)
        return

    bundle_result = CONTROLLER.export_bundle_entrypoint(session=session.raw, theme_variables=theme_vars)
    if not bundle_result.ok:
        session.set(K.RENDER_ERROR, bundle_result.error)
        return
    session.set(K.EXPORT_BUNDLE_BYTES, bundle_result.bundle_bytes)
    session.set(K.EXPORT_BUNDLE_NAME, bundle_result.bundle_name)
    session.set(K.RENDER_NOTICE, f"Built export bundle: {bundle_result.bundle_name}")


def _save_native_project() -> None:
    session = _adapter()
    default_name = f"{safe_filename_base(str(session.get(K.PROJECT_NAME, 'diagram')))}.merproj.json"
    path = choose_save_project_path(default_name=default_name)
    if not path:
        return
    payload = _current_project_payload()
    save_project_to_path(path, payload)
    session.set(K.LAST_LOADED_PROJECT_PATH, path)
    session.set(K.RENDER_NOTICE, f"Saved project: {path}")


def _save_theme_profile() -> None:
    session = _adapter()
    profile_name = str(session.get(K.THEME_PROFILE_NAME, "")).strip() or "custom_theme"
    theme_vars, parse_error = parse_theme_variables(str(session.get(K.THEME_VARIABLES_TEXT, "{}")))
    if parse_error:
        session.set(K.RENDER_ERROR, parse_error)
        return
    path = save_theme_profile(profile_name, theme_vars)
    session.set(K.RENDER_NOTICE, f"Saved theme profile: {path.stem}")


def _load_selected_theme_profile() -> None:
    session = _adapter()
    profile_name = str(session.get(K.THEME_PROFILE_SELECTED, ""))
    if not profile_name or profile_name == "(none)":
        return
    vars_payload = load_theme_profile(profile_name)
    session.set(K.THEME_VARIABLES_TEXT, json.dumps(vars_payload, indent=2))
    session.set(K.RENDER_NOTICE, f"Loaded theme profile: {profile_name}")


def _open_current_render_in_preview() -> None:
    session = _adapter()
    output_bytes = session.get(K.RENDERED_OUTPUT_BYTES)
    if not output_bytes:
        return
    fmt = str(session.get(K.OUTPUT_FORMAT, "svg"))
    opened = open_in_preview(output_bytes, fmt, str(session.get(K.PROJECT_NAME, "diagram")))
    session.set(K.LAST_PREVIEW_OPENED_KEY, session.get(K.RENDERED_KEY))
    session.set(K.RENDER_NOTICE, f"Opened in Preview: {opened.name}")


def _generate_high_res_png() -> None:
    session = _adapter()
    theme_vars, parse_error = parse_theme_variables(str(session.get(K.THEME_VARIABLES_TEXT, "{}")))
    if parse_error:
        session.set(K.RENDER_ERROR, parse_error)
        return
    request = RenderRequest(
        source=str(session.get(K.DIAGRAM_INPUT, "")),
        output_format="png",
        theme=str(session.get(K.THEME, "default")),
        scale=max(float(session.get(K.RENDER_SCALE, 3.0)), 6.0),
        transparent_background=bool(session.get(K.TRANSPARENT_BACKGROUND, False)),
        theme_variables=theme_vars,
        timeout_seconds=45,
    )
    result = render_diagram(request)
    if not result.ok or not result.output_bytes:
        session.set(K.RENDER_ERROR, result.error)
        return
    session.set(K.HIGHRES_PNG_BYTES, result.output_bytes)
    session.set(K.RENDER_NOTICE, "High-resolution PNG generated.")


def _autosave_current_project() -> None:
    session = _adapter()
    payload = _current_project_payload()
    payload_hash = project_hash(payload)
    last_hash = str(session.get(K.LAST_AUTOSAVE_HASH, ""))
    last_ts = float(session.get(K.LAST_AUTOSAVE_TS, 0.0))
    now = time.time()
    if payload_hash != last_hash and now - last_ts > 2.0:
        autosave_project(payload)
        session.set(K.LAST_AUTOSAVE_HASH, payload_hash)
        session.set(K.LAST_AUTOSAVE_TS, now)


def main() -> None:
    st.set_page_config(page_title=APP_TITLE, layout="wide")
    init_state(DEFAULT_DIAGRAM)
    session = _adapter()
    if session.get(K.ENVIRONMENT_STATUS) is None:
        session.set(K.ENVIRONMENT_STATUS, detect_environment())
    if session.get(K.HIGHRES_PNG_BYTES) is None:
        session.set(K.HIGHRES_PNG_BYTES, None)
    if session.get(K.LAST_AUTOSAVE_TS) is None:
        session.set(K.LAST_AUTOSAVE_TS, 0.0)
    session.set(K.ACE_AVAILABLE, detect_ace_available())

    st.title(APP_TITLE)
    st.caption("Local-first Mermaid editor with diagnostics, project files, and publication-ready export.")
    if bool(session.get(K.CLOSE_REQUESTED, False)):
        st.warning("App shutdown requested. This window will close shortly.")
    environment_status = session.get(K.ENVIRONMENT_STATUS)
    if environment_status and getattr(environment_status, "readiness", None) == "blocked":
        st.error(
            "Environment prerequisites are blocked. Rendering may fail until dependencies are installed."
        )
    elif environment_status and getattr(environment_status, "readiness", None) == "degraded":
        st.warning(
            "Environment is degraded. The app is usable, but some capabilities may be limited."
        )
    render_notice = session.get(K.RENDER_NOTICE)
    if render_notice:
        st.info(str(render_notice))
        session.set(K.RENDER_NOTICE, None)

    template_catalog = load_template_catalog()
    domain_mode = str(session.get(K.DOMAIN_MODE, DEFAULT_DOMAIN_MODE))
    mode_templates = templates_for_mode(domain_mode, template_catalog)
    template_ids = [template.template_id for template in mode_templates]
    selected_template_id = str(session.get(K.SELECTED_TEMPLATE_ID, ""))
    if selected_template_id not in {"", *template_ids}:
        session.set(K.SELECTED_TEMPLATE_ID, "")
    template_map = {template.template_id: template for template in mode_templates}
    render_topbar(
        domain_modes=DOMAIN_MODES,
        template_ids=template_ids,
        template_map=template_map,
        guidance_lines=mode_guidance(domain_mode),
        on_load_template=_apply_selected_domain_template,
        on_new_project=_new_project,
        on_save_project=_save_native_project,
    )

    diagram_source = str(session.get(K.DIAGRAM_INPUT, ""))
    analysis = CONTROLLER.analyze_entrypoint(diagram_source, domain_mode)
    diagram_type = analysis.mermaid_type.value
    session.set(K.DIAGRAM_TYPE, diagram_type)
    validation_warnings = analysis.warnings
    session.set(K.IS_LARGE_DIAGRAM, is_large_diagram(diagram_source))
    recent_projects = load_recent_projects()
    profile_names = list_theme_profiles()

    left, right = st.columns([1.3, 1.0], gap="large")

    with right:
        manual_render = render_sidebar_controls(
            recent_projects=recent_projects,
            profile_names=profile_names,
            export_presets=EXPORT_PRESETS,
            builtin_themes=BUILTIN_THEMES,
            editor_backend_options=["text_area", "ace"],
            ace_available=bool(session.get(K.ACE_AVAILABLE, False)),
            render_status=str(session.get(K.RENDER_STATUS, "idle")),
            history_index=int(session.get(K.HISTORY_INDEX, 0)),
            history_length=len(list(session.get(K.HISTORY, []))),
            is_large_diagram=bool(session.get(K.IS_LARGE_DIAGRAM, False)),
            current_project_json=project_to_json(_current_project_payload()),
            project_filename=f"{safe_filename_base(str(session.get(K.PROJECT_NAME, 'diagram')))}.merproj.json",
            preset_options=list(PRESET_DIAGRAMS.keys()),
            undo_callback=undo,
            redo_callback=redo,
            on_load_uploaded_code=_load_uploaded_code,
            on_open_native_source=_open_native_source,
            on_load_project_from_uploader=_load_project_from_uploader,
            on_open_native_project=_open_native_project,
            on_open_recent_project=_open_recent_project,
            on_save_native_project=_save_native_project,
            on_apply_selected_preset=_apply_selected_preset,
            on_apply_export_preset=_apply_export_preset,
            on_set_fit_to_width=_set_fit_to_width,
            on_set_zoom=_set_zoom,
            on_disable_fit_to_width=_disable_fit_to_width,
            on_load_selected_theme_profile=_load_selected_theme_profile,
            on_save_theme_profile=_save_theme_profile,
            on_close_app=_close_app,
        )

    with left:
        source_lines, source_chars = render_editor_workspace(
            domain_mode=domain_mode,
            diagram_source=diagram_source,
            diagram_type=diagram_type,
            diagram_snippets=analysis.snippets,
            editor_backend=str(session.get(K.EDITOR_BACKEND, "text_area")),
            is_large_diagram=bool(session.get(K.IS_LARGE_DIAGRAM, False)),
            render_status=str(session.get(K.RENDER_STATUS, "idle")),
            validation_warnings=validation_warnings,
            diagram_tips=analysis.tips,
            render_editor_panel=render_editor_panel,
            render_snippet_panel=render_snippet_panel,
            render_diagram_tips=render_diagram_tips,
            on_generate_clinical=_generate_clinical_from_form,
            on_generate_ai=_generate_ai_from_form,
            on_generate_governance=_generate_governance_from_form,
        )

    theme_variables, parse_error = parse_theme_variables(str(session.get(K.THEME_VARIABLES_TEXT, "{}")))
    if parse_error:
        st.error(parse_error)
        theme_variables = {}

    lifecycle = RENDER_SERVICE.execute(
        session.raw,
        RenderLifecycleInput(
            source=diagram_source,
            output_format=str(session.get(K.OUTPUT_FORMAT, "svg")),
            theme=str(session.get(K.THEME, "default")),
            scale=float(session.get(K.RENDER_SCALE, 3.0)),
            transparent_background=bool(session.get(K.TRANSPARENT_BACKGROUND, False)),
            theme_variables=theme_variables,
            timeout_seconds=45 if bool(session.get(K.IS_LARGE_DIAGRAM, False)) else 30,
            live_preview=bool(session.get(K.LIVE_PREVIEW, True)),
            manual_render=manual_render,
            debounce_ms=int(session.get(K.DEBOUNCE_MS, 600)),
            parse_error=parse_error,
            has_existing_output=session.get(K.RENDERED_OUTPUT_BYTES) is not None,
            rendered_key=session.get(K.RENDERED_KEY),
        ),
    )
    render_result = lifecycle.render_result
    if lifecycle.should_request_rerun:
        st.rerun()
    if render_result and render_result.ok and render_result.output_bytes:
        _autosave_current_project()

    render_error = session.get(K.RENDER_ERROR)
    if render_error:
        st.error(f"Render failed: {render_error}")
        guidance = explain_error(str(render_error))
        if guidance:
            st.warning(guidance)

    has_current_output = (
        session.get(K.RENDERED_OUTPUT_BYTES) is not None
        and session.get(K.RENDERED_KEY) == lifecycle.render_key
    )
    render_preview_section(
        has_current_output=has_current_output,
        output_bytes=session.get(K.RENDERED_OUTPUT_BYTES),
        output_format=str(session.get(K.OUTPUT_FORMAT, "svg")),
        preview_zoom=int(session.get(K.PREVIEW_ZOOM, 100)),
        fit_to_width=bool(session.get(K.FIT_TO_WIDTH, False)),
        project_name=str(session.get(K.PROJECT_NAME, "diagram")),
        highres_png_bytes=session.get(K.HIGHRES_PNG_BYTES),
        export_bundle_bytes=session.get(K.EXPORT_BUNDLE_BYTES),
        export_bundle_name=session.get(K.EXPORT_BUNDLE_NAME),
        current_project_json=project_to_json(_current_project_payload()),
        source_mmd_bytes=mermaid_source_export(diagram_source),
        source_md_bytes=mermaid_markdown_export(diagram_source),
        render_preview=render_preview,
        export_mime=export_mime,
        safe_filename_base=safe_filename_base,
        on_open_preview=_open_current_render_in_preview,
        on_generate_highres=_generate_high_res_png,
        on_generate_bundle=_generate_export_bundle,
        auto_open_preview=bool(session.get(K.AUTO_OPEN_PREVIEW, False)),
        last_preview_opened_key=session.get(K.LAST_PREVIEW_OPENED_KEY),
        rendered_key=session.get(K.RENDERED_KEY),
    )

    snapshot = build_snapshot(
        diagram_type=diagram_type,
        environment=session.get(K.ENVIRONMENT_STATUS),
        render_result=render_result,
    )
    rows = snapshot_to_rows(snapshot)
    node_count_estimate = estimate_node_count(diagram_source)
    char_count = len(diagram_source)
    if render_error:
        last_render_status = "error"
    elif session.get(K.RENDERED_OUTPUT_BYTES):
        last_render_status = "ok"
    else:
        last_render_status = "not run"

    def _refresh_environment() -> None:
        _adapter().set(K.ENVIRONMENT_STATUS, detect_environment())

    render_diagnostics_panel(
        rows=rows,
        domain_mode=domain_mode,
        theme=str(session.get(K.THEME, "default")),
        node_count_estimate=node_count_estimate,
        char_count=char_count,
        render_stdout=str(session.get(K.RENDER_STDOUT, "")),
        render_stderr=str(session.get(K.RENDER_STDERR, "")),
        last_render_status=last_render_status,
        render_lifecycle_status=str(session.get(K.RENDER_STATUS, "idle")),
        render_queue_state=dict(session.get(K.RENDER_QUEUE_STATE, {})),
        diagram_hints=analysis.diagnostic_hints,
        on_refresh_environment=_refresh_environment,
    )


if __name__ == "__main__":
    main()
