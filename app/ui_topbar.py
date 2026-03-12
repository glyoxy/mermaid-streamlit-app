from __future__ import annotations

import streamlit as st
try:
    from .state.keys import SessionKey as K
except ImportError:
    from state.keys import SessionKey as K


def render_topbar(
    domain_modes: list[str],
    template_ids: list[str],
    template_map: dict[str, object],
    guidance_lines: list[str],
    on_load_template,
    on_new_project,
    on_save_project,
) -> None:
    st.subheader("Domain Workbench")
    top_cols = st.columns([1.4, 1.6, 1.0, 1.0, 1.0], gap="small")
    with top_cols[0]:
        st.selectbox("Mode", domain_modes, key=K.DOMAIN_MODE)
    with top_cols[1]:
        st.selectbox(
            "Domain template",
            options=[""] + template_ids,
            key=K.SELECTED_TEMPLATE_ID,
            format_func=lambda template_id: (
                "Choose template..."
                if not template_id
                else f"{template_map[template_id].name} ({template_map[template_id].diagram_type})"
            ),
        )
    with top_cols[2]:
        st.button("Load Template", on_click=on_load_template, use_container_width=True)
    with top_cols[3]:
        st.button("New Project", on_click=on_new_project, use_container_width=True)
    with top_cols[4]:
        st.button("Save Project", on_click=on_save_project, use_container_width=True)

    with st.expander("Mode Guidance", expanded=False):
        for tip in guidance_lines:
            st.write(f"- {tip}")
