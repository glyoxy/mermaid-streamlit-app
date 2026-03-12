# Engineering Review and Refactor Plan

## 1. Architecture Strengths

- Clear separation between rendering (`renderer.py`), persistence (`exporter.py`), state (`state_manager.py`), preview (`preview.py`), and diagnostics (`diagnostics.py`).
- Local-first pipeline with no cloud dependency.
- Mermaid CLI invocation is pinned and guarded by timeout/queue lock/cache.
- Test suite already covers key utility modules and render command behavior.
- Desktop launcher (`pywebview`) keeps the tool usable as a local app window.

## 2. Architecture Weaknesses

- Main orchestration in `app/app.py` is still large and handles too many concerns.
- Domain templates and guided generation were previously hardcoded or absent.
- Project model previously lacked domain metadata (`domain_mode`, template choice, notes, export preset).
- Import-mode complexity (package vs script execution) increases maintenance risk.

## 3. UX Weaknesses

- Domain context was not first-class, forcing manual authoring even for common professional scenarios.
- No guided generation for clinical, AI, or governance flows.
- No structured domain template browsing/filtering.
- Validation feedback was mostly render-time only.

## 4. Performance Risks

- Large diagrams can still trigger expensive reruns if users keep live preview on.
- Main file-level rerender behavior remains Streamlit-driven and broad.
- Validation and template lookups were not previously centralized.

## 5. Reliability Risks

- Mixed import modes (script vs package) can fail if not handled consistently.
- File picker UX ambiguity between source uploads and project uploads can cause operator error.
- Without pre-render warnings, malformed diagrams can fail late and repeatedly.

## 6. Quick Wins

- Add domain mode selector and JSON-backed template registry.
- Add guided generation forms for high-frequency domains.
- Add domain-aware validation warnings before render.
- Extend project schema to preserve domain context.
- Improve snippets for clinical/lab/governance modeling blocks.

## 7. Strategic Improvements

- Split `app/app.py` into UI modules (`ui_topbar.py`, `ui_editor.py`, `ui_preview.py`, `ui_diagnostics.py`).
- Add `project_store.py` abstraction around project lifecycle and schema migration.
- Add richer diagnostics timeline (last N render attempts and errors).
- Add deterministic export preset packs and domain-specific style profiles.

## Proposed Refactor Structure

```text
app/
  app.py
  state_manager.py
  renderer.py
  diagnostics.py
  exporter.py
  storage.py
  template_registry.py
  generator_clinical.py
  generator_ai.py
  generator_governance.py
  validation.py
  templates.json
```

## First High-Impact Slice Implemented

- Domain mode selector and template registry (`template_registry.py` + `templates.json`).
- Guided generation helpers:
  - `generator_clinical.py`
  - `generator_ai.py`
  - `generator_governance.py`
- Validation helpers (`validation.py`) with domain-aware warnings.
- Project payload extension in `exporter.py`:
  - `domain_mode`
  - `selected_template_id`
  - `notes`
  - `export_preset`
- Streamlit UI integration:
  - top-level domain workbench controls
  - guided forms by mode
  - export presets
  - diagnostics enrichment (mode/theme/node estimate/status)

## Second Slice Implemented

- Added `project_store.py` to centralize session-to-project mapping, project application, reset behavior, and source exports.
- Split layout rendering out of `app/app.py` into:
  - `ui_topbar.py`
  - `ui_editor.py`
  - `ui_sidebar.py`
  - `ui_preview.py`
  - `ui_diagnostics.py`
- Added one-click export bundles using standard-library zip packaging:
  - rendered outputs per export preset
  - `.mmd` source
  - Mermaid Markdown wrapper
  - project JSON
  - bundle manifest
