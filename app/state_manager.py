from __future__ import annotations

from datetime import datetime, timezone
import time
import uuid

import streamlit as st
try:
    from .state.keys import SessionKey as K
    from .state.session_adapter import SessionAdapter
except ImportError:
    from state.keys import SessionKey as K
    from state.session_adapter import SessionAdapter


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _session() -> SessionAdapter:
    return SessionAdapter(st.session_state)


def init_state(default_diagram: str) -> None:
    defaults = {
        K.DIAGRAM_INPUT: default_diagram,
        K.HISTORY: [default_diagram],
        K.HISTORY_INDEX: 0,
        K.LAST_CHANGE_TS: 0.0,
        K.RENDERED_OUTPUT_BYTES: None,
        K.RENDERED_OUTPUT_NAME: None,
        K.RENDERED_KEY: None,
        K.RENDER_STATUS: "idle",
        K.RENDER_QUEUE_STATE: {},
        K.EXPORT_BUNDLE_BYTES: None,
        K.EXPORT_BUNDLE_NAME: None,
        K.RENDER_ERROR: None,
        K.RENDER_STDOUT: "",
        K.RENDER_STDERR: "",
        K.RENDER_MS: None,
        K.RENDER_CACHE_HIT: False,
        K.RENDER_OWNER_ID: uuid.uuid4().hex,
        K.PREVIEW_ZOOM: 100,
        K.FIT_TO_WIDTH: False,
        K.PREVIEW_COLLAPSED: False,
        K.CLOSE_REQUESTED: False,
        K.RENDER_NOTICE: None,
        K.AUTO_OPEN_PREVIEW: False,
        K.LAST_PREVIEW_OPENED_KEY: None,
        K.LIVE_PREVIEW: True,
        K.DEBOUNCE_MS: 600,
        K.EDITOR_BACKEND: "text_area",
        K.EDITOR_REVISION: 0,
        K.ACE_AVAILABLE: False,
        K.SNIPPET_FILTER: "",
        K.PROJECT_NAME: "untitled-diagram",
        K.PROJECT_NOTES: "",
        K.PROJECT_CREATED: now_iso(),
        K.PROJECT_MODIFIED: now_iso(),
        K.DOMAIN_MODE: "General Mermaid",
        K.SELECTED_TEMPLATE_ID: "",
        K.OUTPUT_FORMAT: "svg",
        K.EXPORT_PRESET: "Custom",
        K.THEME: "default",
        K.RENDER_SCALE: 3.0,
        K.TRANSPARENT_BACKGROUND: False,
        K.THEME_VARIABLES_TEXT: "{}",
        K.THEME_PROFILE_NAME: "",
        K.LAST_AUTOSAVE_HASH: "",
        K.LAST_LOADED_PROJECT_PATH: "",
        K.CLINICAL_TITLE: "Clinical Assessment Pathway",
        K.CLINICAL_START_POINT: "Patient presents with concern",
        K.CLINICAL_ASSESSMENTS: "History and examination\nInitial laboratory tests",
        K.CLINICAL_DECISIONS: "Red flag findings?",
        K.CLINICAL_OUTCOMES: "Urgent specialist referral",
        K.CLINICAL_REFERRALS: "Memory clinic referral",
        K.CLINICAL_TREATMENTS: "Initiate agreed management plan",
        K.CLINICAL_FOLLOWUPS: "Schedule 3-month follow-up",
        K.AI_TITLE: "Clinical AI System Architecture",
        K.AI_DATA_SOURCES: "LIS feed\nEHR notes\nReference guidelines",
        K.AI_STORAGE_LAYERS: "Raw store\nFeature store\nVector store",
        K.AI_EMBEDDING_STEPS: "Chunking\nEmbedding\nIndex refresh",
        K.AI_ORCHESTRATION_LAYER: "RAG orchestration service",
        K.AI_INTERFACES: "Clinician portal\nLaboratory dashboard",
        K.AI_OUTPUTS: "Decision support summary\nException alerts",
        K.AI_FEEDBACK_LOOPS: "Human review feedback",
        K.GOV_TITLE: "Governance Escalation Workflow",
        K.GOV_ISSUE_TRIGGER: "Quality incident reported",
        K.GOV_TRIAGE_STEPS: "Log incident\nInitial risk triage",
        K.GOV_REVIEW_BODY: "Governance committee",
        K.GOV_ESCALATION_THRESHOLDS: "High patient safety risk?",
        K.GOV_APPROVALS: "Medical director approval",
        K.GOV_FINAL_ACTIONS: "CAPA initiated\nClose-out review",
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def _mark_changed() -> None:
    st.session_state[K.LAST_CHANGE_TS] = time.time()
    st.session_state[K.PROJECT_MODIFIED] = now_iso()


def bump_editor_revision() -> None:
    st.session_state[K.EDITOR_REVISION] = int(st.session_state.get(K.EDITOR_REVISION, 0)) + 1


def push_history_snapshot() -> None:
    text = st.session_state[K.DIAGRAM_INPUT]
    current = st.session_state[K.HISTORY][st.session_state[K.HISTORY_INDEX]]
    _mark_changed()
    if text == current:
        return
    st.session_state[K.HISTORY] = st.session_state[K.HISTORY][: st.session_state[K.HISTORY_INDEX] + 1]
    st.session_state[K.HISTORY].append(text)
    st.session_state[K.HISTORY_INDEX] += 1


def apply_preset(preset_text: str, preset_name: str) -> None:
    session = _session()
    session.set(K.DIAGRAM_INPUT, preset_text)
    session.set(K.PROJECT_NAME, preset_name.lower().replace(" ", "-"))
    bump_editor_revision()
    push_history_snapshot()


def append_snippet(snippet_text: str) -> None:
    session = _session()
    base = str(session.get(K.DIAGRAM_INPUT, "")).rstrip()
    if base:
        session.set(K.DIAGRAM_INPUT, f"{base}\n\n{snippet_text.rstrip()}\n")
    else:
        session.set(K.DIAGRAM_INPUT, f"{snippet_text.rstrip()}\n")
    bump_editor_revision()
    push_history_snapshot()


def undo() -> None:
    if st.session_state[K.HISTORY_INDEX] > 0:
        st.session_state[K.HISTORY_INDEX] -= 1
        _session().set(K.DIAGRAM_INPUT, st.session_state[K.HISTORY][st.session_state[K.HISTORY_INDEX]])
        bump_editor_revision()
        _mark_changed()


def redo() -> None:
    if st.session_state[K.HISTORY_INDEX] < len(st.session_state[K.HISTORY]) - 1:
        st.session_state[K.HISTORY_INDEX] += 1
        _session().set(K.DIAGRAM_INPUT, st.session_state[K.HISTORY][st.session_state[K.HISTORY_INDEX]])
        bump_editor_revision()
        _mark_changed()
