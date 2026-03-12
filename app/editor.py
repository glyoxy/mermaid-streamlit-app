from __future__ import annotations

import streamlit as st

try:
    from .editor_backend import detect_ace_available, filter_snippets, resolve_editor_backend
    from .presets import SNIPPETS
    from .state.keys import SessionKey as K
    from .state.session_adapter import SessionAdapter
    from .state_manager import append_snippet, push_history_snapshot
except ImportError:
    from editor_backend import detect_ace_available, filter_snippets, resolve_editor_backend
    from presets import SNIPPETS
    from state.keys import SessionKey as K
    from state.session_adapter import SessionAdapter
    from state_manager import append_snippet, push_history_snapshot


def _session() -> SessionAdapter:
    return SessionAdapter(st.session_state)


def _render_text_area_editor(height: int) -> None:
    st.text_area(
        "Mermaid source",
        key=K.DIAGRAM_INPUT,
        height=height,
        on_change=push_history_snapshot,
    )


def _render_ace_editor(height: int) -> None:
    try:
        from streamlit_ace import st_ace
    except Exception:
        st.warning("streamlit-ace is unavailable. Falling back to text area editor.")
        _render_text_area_editor(height)
        return

    session = _session()
    current_source = str(session.get(K.DIAGRAM_INPUT, ""))
    ace_widget_key = f"ace_editor_{int(session.get(K.EDITOR_REVISION, 0))}"
    ace_value = st_ace(
        value=current_source,
        language="text",
        theme="chrome",
        key=ace_widget_key,
        height=height,
        font_size=14,
        tab_size=2,
        wrap=True,
        auto_update=True,
        show_gutter=True,
        show_print_margin=False,
        keybinding="vscode",
    )
    if ace_value is not None and ace_value != current_source:
        session.set(K.DIAGRAM_INPUT, ace_value)
        push_history_snapshot()


def render_editor_panel(editor_backend: str, is_large_diagram: bool) -> str:
    ace_available = detect_ace_available()
    _session().set(K.ACE_AVAILABLE, ace_available)
    resolved = resolve_editor_backend(editor_backend, ace_available)
    if resolved.reason:
        st.caption(resolved.reason)

    editor_height = 560 if is_large_diagram else 500
    if resolved.resolved == "ace":
        _render_ace_editor(editor_height)
    else:
        _render_text_area_editor(editor_height)
    return resolved.resolved


def render_snippet_panel(extra_snippets: dict[str, str] | None = None) -> None:
    session = _session()
    library = dict(SNIPPETS)
    if extra_snippets:
        for name, snippet in extra_snippets.items():
            if name not in library:
                library[name] = snippet

    snippet_query = st.text_input("Filter snippets", key=K.SNIPPET_FILTER, placeholder="Type to filter...")
    filtered = filter_snippets(library, snippet_query)
    if not filtered:
        st.info("No snippets match this filter.")
        return

    options = list(filtered.keys())
    if session.get(K.SNIPPET_NAME) not in filtered:
        session.set(K.SNIPPET_NAME, options[0])
    snippet_name = st.selectbox("Snippet library", options, key=K.SNIPPET_NAME)

    row = st.columns([1.2, 1.0])
    with row[0]:
        st.button("Insert Snippet", on_click=append_snippet, args=[filtered[snippet_name]], use_container_width=True)
    with row[1]:
        st.code(filtered[snippet_name], language="text")


def render_diagram_tips(diagram_type: str, tips: list[str]) -> None:
    with st.expander(f"Syntax helper ({diagram_type})", expanded=False):
        for tip in tips:
            st.write(f"- {tip}")
