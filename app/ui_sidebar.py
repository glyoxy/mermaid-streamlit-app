from __future__ import annotations

import streamlit as st
try:
    from .state.keys import SessionKey as K
except ImportError:
    from state.keys import SessionKey as K


def render_sidebar_controls(
    recent_projects: list[str],
    profile_names: list[str],
    export_presets: list[str],
    builtin_themes: list[str],
    editor_backend_options: list[str],
    ace_available: bool,
    render_status: str,
    history_index: int,
    history_length: int,
    is_large_diagram: bool,
    current_project_json: str,
    project_filename: str,
    preset_options: list[str],
    undo_callback,
    redo_callback,
    on_load_uploaded_code,
    on_open_native_source,
    on_load_project_from_uploader,
    on_open_native_project,
    on_open_recent_project,
    on_save_native_project,
    on_apply_selected_preset,
    on_apply_export_preset,
    on_set_fit_to_width,
    on_set_zoom,
    on_disable_fit_to_width,
    on_load_selected_theme_profile,
    on_save_theme_profile,
    on_close_app,
) -> bool:
    st.subheader("Source Import")
    st.caption("Use this section for Mermaid/Markdown source files. Project files are loaded in the Project section.")
    st.file_uploader(
        "Upload Mermaid / Markdown source",
        key=K.UPLOAD_FILE,
        help=(
            "Choose any local file, then click Load Uploaded Code. "
            "Supported source types: .mmd, .txt, .md, .markdown, .mermaid."
        ),
    )
    source_import_cols = st.columns(2)
    with source_import_cols[0]:
        st.button("Load Uploaded Code", on_click=on_load_uploaded_code)
    with source_import_cols[1]:
        st.button("Open Source (native)", on_click=on_open_native_source)
    st.divider()

    st.subheader("Project")
    st.text_input("Project name", key=K.PROJECT_NAME)
    st.text_area("Project notes", key=K.PROJECT_NOTES, height=80)
    st.file_uploader(
        "Open project file (.merproj.json / .json only)",
        type=["json"],
        key=K.PROJECT_UPLOAD,
        help="Load a previously saved project.",
    )
    project_row_1 = st.columns(2)
    with project_row_1[0]:
        st.button("Load Uploaded Project", on_click=on_load_project_from_uploader)
    with project_row_1[1]:
        st.button("Open Project (native)", on_click=on_open_native_project)

    st.selectbox(
        "Recent projects",
        options=["(none)"] + recent_projects if recent_projects else ["(none)"],
        key=K.RECENT_PROJECT_SELECTED,
    )
    st.button("Open Recent", on_click=on_open_recent_project)
    st.button("Save Project (native)", on_click=on_save_native_project)
    st.download_button(
        label="Download Project (.merproj.json)",
        data=current_project_json,
        file_name=project_filename,
        mime="application/json",
    )
    st.divider()

    st.subheader("Templates and Rendering")
    st.selectbox("Editor backend", editor_backend_options, key=K.EDITOR_BACKEND)
    if not ace_available:
        st.caption("`ace` backend unavailable in this environment; `text_area` remains active.")

    st.selectbox("Preset", preset_options, key=K.PRESET_NAME)
    st.button("Load Preset", on_click=on_apply_selected_preset)

    history_cols = st.columns(2)
    with history_cols[0]:
        st.button("Undo", on_click=undo_callback)
    with history_cols[1]:
        st.button("Redo", on_click=redo_callback)
    st.caption(f"History: {history_index + 1}/{history_length}")
    st.caption(f"Lifecycle: `{render_status}`")

    st.selectbox("Output format", ["svg", "png", "pdf"], key=K.OUTPUT_FORMAT)
    st.selectbox("Export preset", export_presets, key=K.EXPORT_PRESET)
    st.button("Apply Export Preset", on_click=on_apply_export_preset)
    st.selectbox("Theme", builtin_themes, key=K.THEME)
    st.slider("Render scale", min_value=1.0, max_value=8.0, step=0.5, key=K.RENDER_SCALE)
    st.toggle("Transparent background", key=K.TRANSPARENT_BACKGROUND)
    st.slider(
        "Preview zoom (%)",
        min_value=50,
        max_value=400,
        step=10,
        key=K.PREVIEW_ZOOM,
        on_change=on_disable_fit_to_width,
    )
    zoom_cols = st.columns(3)
    with zoom_cols[0]:
        st.button("Fit", on_click=on_set_fit_to_width)
    with zoom_cols[1]:
        st.button("100%", on_click=on_set_zoom, args=[100])
    with zoom_cols[2]:
        st.button("200%", on_click=on_set_zoom, args=[200])

    if is_large_diagram:
        st.warning("Large diagram detected. Live preview is throttled for stability.")
    st.toggle("Live preview", key=K.LIVE_PREVIEW)
    st.toggle("Auto-open in Preview", key=K.AUTO_OPEN_PREVIEW)
    st.slider("Debounce (ms)", min_value=100, max_value=3000, step=100, key=K.DEBOUNCE_MS)

    st.text_area(
        "Theme variables JSON",
        key=K.THEME_VARIABLES_TEXT,
        height=120,
        help='Example: {"primaryColor":"#0f766e","fontFamily":"Arial"}',
    )
    st.selectbox(
        "Theme profile",
        options=["(none)"] + profile_names if profile_names else ["(none)"],
        key=K.THEME_PROFILE_SELECTED,
    )
    theme_cols = st.columns(2)
    with theme_cols[0]:
        st.button("Load Theme Profile", on_click=on_load_selected_theme_profile)
    with theme_cols[1]:
        st.button("Save Theme Profile", on_click=on_save_theme_profile)
    st.text_input("Theme profile name", key=K.THEME_PROFILE_NAME)

    action_cols = st.columns(2)
    with action_cols[0]:
        manual_render = st.button("Render Diagram", type="primary")
    with action_cols[1]:
        st.button("Close App", on_click=on_close_app)

    return manual_render
