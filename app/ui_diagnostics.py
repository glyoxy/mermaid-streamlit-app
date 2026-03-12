from __future__ import annotations

import streamlit as st


def render_diagnostics_panel(
    rows: dict[str, object],
    domain_mode: str,
    theme: str,
    node_count_estimate: int,
    char_count: int,
    render_stdout: str,
    render_stderr: str,
    last_render_status: str,
    render_lifecycle_status: str,
    render_queue_state: dict[str, object],
    diagram_hints: list[str],
    on_refresh_environment,
) -> None:
    st.divider()
    st.subheader("Diagnostics")
    if st.button("Refresh Environment Diagnostics"):
        on_refresh_environment()

    readiness = str(rows.get("environment_readiness", "unknown"))
    summary = str(rows.get("environment_summary", "")).strip()
    if readiness == "blocked":
        st.error(f"Environment status: BLOCKED. {summary}")
    elif readiness == "degraded":
        st.warning(f"Environment status: DEGRADED. {summary}")
    else:
        st.success(f"Environment status: READY. {summary}")

    diag_cols = st.columns(4)
    with diag_cols[0]:
        st.metric("Domain mode", domain_mode)
        st.metric("Diagram type", rows["diagram_type"])
        st.metric("Node", rows["node_version"] or "not found")
    with diag_cols[1]:
        st.metric("Theme", theme)
        st.metric("Mermaid CLI", rows["mermaid_cli_version"] or "not resolved")
        render_ms_label = f"{rows['render_ms']:.1f} ms" if rows["render_ms"] is not None else "-"
        st.metric("Render time", render_ms_label)
    with diag_cols[2]:
        st.metric("Node estimate", str(node_count_estimate))
        st.metric("Characters", str(char_count))
        st.metric("Cache hit", "yes" if rows["render_cache_hit"] else "no")
    with diag_cols[3]:
        st.metric("Render status", last_render_status)
        st.metric("Lifecycle status", render_lifecycle_status)
        st.metric("Ace backend", "ready" if rows.get("streamlit_ace_available") else "fallback")
    st.caption("Last error: none" if not rows.get("last_error") else "Last error: present")

    if rows.get("remediation"):
        with st.expander("Recommended Fixes", expanded=readiness == "blocked"):
            for item in rows["remediation"]:
                st.write(f"- {item}")

    if rows.get("checks"):
        with st.expander("Preflight Checks", expanded=False):
            for check in rows["checks"]:
                status = str(check.get("status", "unknown")).upper()
                detail = str(check.get("detail", ""))
                st.write(f"- `{status}` {check.get('name')}: {detail}")

    if rows["error_explanation"]:
        st.warning(rows["error_explanation"])
    if diagram_hints:
        with st.expander("Diagram Type Hints", expanded=False):
            for hint in diagram_hints:
                st.write(f"- {hint}")
    if rows["notes"]:
        with st.expander("Environment notes", expanded=False):
            for note in rows["notes"]:
                st.write(f"- {note}")
    with st.expander("Render Lifecycle", expanded=False):
        st.code(str(render_queue_state or {}), language="json")
    with st.expander("Render stdout/stderr", expanded=False):
        st.code(render_stdout or "(stdout empty)", language="text")
        st.code(render_stderr or "(stderr empty)", language="text")
