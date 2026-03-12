from __future__ import annotations

import streamlit as st
try:
    from .state.keys import SessionKey as K
except ImportError:
    from state.keys import SessionKey as K


def render_editor_workspace(
    domain_mode: str,
    diagram_source: str,
    diagram_type: str,
    diagram_snippets: dict[str, str],
    editor_backend: str,
    is_large_diagram: bool,
    render_status: str,
    validation_warnings: list[str],
    diagram_tips: list[str],
    render_editor_panel,
    render_snippet_panel,
    render_diagram_tips,
    on_generate_clinical,
    on_generate_ai,
    on_generate_governance,
) -> tuple[int, int]:
    header_cols = st.columns([1.1, 1.2, 1.0], gap="small")
    with header_cols[0]:
        st.caption(f"Detected type: `{diagram_type}`")
    with header_cols[1]:
        st.caption(f"Render status: `{render_status}`")
    with header_cols[2]:
        backend_caption = st.empty()

    # Render editor last in script order so callbacks from forms/snippets can
    # safely update source state before the editor widget key is instantiated.
    editor_slot = st.container()

    source_lines = diagram_source.count("\n") + 1
    source_chars = len(diagram_source)
    st.caption(f"Source stats: {source_lines} lines, {source_chars} characters.")

    if validation_warnings:
        with st.expander("Validation Warnings", expanded=False):
            for warning in validation_warnings:
                st.warning(warning)

    if domain_mode == "Clinical Pathway":
        with st.expander("Guided Clinical Pathway Builder", expanded=False):
            with st.form("clinical_builder_form"):
                st.text_input("Pathway title", key=K.CLINICAL_TITLE)
                st.text_input("Start point", key=K.CLINICAL_START_POINT)
                st.text_area("Assessments (one per line)", key=K.CLINICAL_ASSESSMENTS, height=100)
                st.text_area("Decision nodes (one per line)", key=K.CLINICAL_DECISIONS, height=90)
                st.text_area("Yes-branch outcomes (one per line)", key=K.CLINICAL_OUTCOMES, height=90)
                st.text_area("Referrals (one per line)", key=K.CLINICAL_REFERRALS, height=90)
                st.text_area("Treatments (one per line)", key=K.CLINICAL_TREATMENTS, height=90)
                st.text_area("Follow-up points (one per line)", key=K.CLINICAL_FOLLOWUPS, height=90)
                st.form_submit_button("Generate Clinical Diagram", on_click=on_generate_clinical)

    if domain_mode == "AI System":
        with st.expander("Guided AI Architecture Builder", expanded=False):
            with st.form("ai_builder_form"):
                st.text_input("Architecture title", key=K.AI_TITLE)
                st.text_area("Data sources (one per line)", key=K.AI_DATA_SOURCES, height=90)
                st.text_area("Storage layers (one per line)", key=K.AI_STORAGE_LAYERS, height=90)
                st.text_area("Embedding or transformation steps (one per line)", key=K.AI_EMBEDDING_STEPS, height=90)
                st.text_input("Orchestration layer", key=K.AI_ORCHESTRATION_LAYER)
                st.text_area("Interfaces (one per line)", key=K.AI_INTERFACES, height=90)
                st.text_area("Outputs (one per line)", key=K.AI_OUTPUTS, height=90)
                st.text_area("Feedback loops (one per line)", key=K.AI_FEEDBACK_LOOPS, height=90)
                st.form_submit_button("Generate AI Diagram", on_click=on_generate_ai)

    if domain_mode == "Governance / Risk":
        with st.expander("Guided Governance Flow Builder", expanded=False):
            with st.form("gov_builder_form"):
                st.text_input("Workflow title", key=K.GOV_TITLE)
                st.text_input("Issue trigger", key=K.GOV_ISSUE_TRIGGER)
                st.text_area("Triage steps (one per line)", key=K.GOV_TRIAGE_STEPS, height=90)
                st.text_input("Review body", key=K.GOV_REVIEW_BODY)
                st.text_area("Escalation thresholds (one per line)", key=K.GOV_ESCALATION_THRESHOLDS, height=90)
                st.text_area("Approvals (one per line)", key=K.GOV_APPROVALS, height=90)
                st.text_area("Final actions (one per line)", key=K.GOV_FINAL_ACTIONS, height=90)
                st.form_submit_button("Generate Governance Diagram", on_click=on_generate_governance)

    render_snippet_panel(diagram_snippets)
    render_diagram_tips(diagram_type, diagram_tips)
    with editor_slot:
        resolved_backend = render_editor_panel(editor_backend, is_large_diagram)
    backend_caption.caption(f"Editor backend: `{resolved_backend}`")
    return source_lines, source_chars
