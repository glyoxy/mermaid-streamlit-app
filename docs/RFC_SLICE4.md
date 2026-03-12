# RFC: Slice 4 - Low-Regret Editor Backend Upgrade (streamlit-ace + fallback)

## Objective

Upgrade Mermaid editing UX using `streamlit-ace` as an optional backend while preserving existing behavior via `st.text_area` fallback.

## Scope

- Add editor backend wrapper with backend resolution:
  - `text_area` (default/fallback)
  - `ace` (preferred when available)
- Add backend feature flag in app state:
  - `editor_backend = text_area | ace`
- Keep app-wide source consumption as plain text (`diagram_input`).
- Improve nearby UX:
  - clearer detected type visibility
  - clearer render lifecycle status visibility
  - improved snippet usability (filter + preview)
  - diagnostics surfacing lifecycle payload

## Non-goals

- No Monaco or heavy editor stacks.
- No render backend redesign.
- No multi-document UX.

## File Plan

- `app/editor_backend.py`
  - backend detection/resolution and snippet filter helpers
- `app/editor.py`
  - backend wrapper implementation and ace rendering path
- `app/ui_editor.py`
  - show type/status/backend and pass editor settings
- `app/ui_sidebar.py`
  - backend selector and lifecycle visibility
- `app/ui_diagnostics.py`
  - lifecycle diagnostics presentation
- `app/state/keys.py`, `app/state/model.py`, `app/state/session_adapter.py`, `app/state_manager.py`
  - editor backend/revision/availability state
- `app/app.py`
  - wire backend selector + status visibility
- `requirements.txt`
  - add `streamlit-ace`
- tests:
  - `tests/test_editor_backend.py`

