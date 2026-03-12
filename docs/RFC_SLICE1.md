# RFC: Slice 1 Foundation Refactor

## 1. Title and Objective

- Title: `Slice 1 - Typed State, Controller Entrypoints, and Diagram Analyzer Skeleton`
- Objective:
  - Introduce stable architecture seams from `ARCHITECTURE_TARGET.md` without changing visible behavior.
  - Replace ad-hoc session key usage with canonical keys and adapter-based access.
  - Add controller entrypoints for render/project/export orchestration.
  - Add analyzer skeleton and handler registry to support future full Mermaid type intelligence.

## 2. Scope

- In scope:
  - `app/state/keys.py`
  - `app/state/model.py`
  - `app/state/session_adapter.py`
  - `app/controller/actions.py`
  - `app/controller/app_controller.py`
  - `app/diagram/types.py`
  - `app/diagram/analyzer.py`
  - `app/diagram/handlers/*` skeleton modules
  - Rewire `app/app.py` to use controller + adapter
  - UI key normalization in current UI modules
  - Tests for new state/controller/analyzer components

## 3. Non-goals

- Not in scope:
  - New end-user features
  - Monaco/editor replacement
  - Multi-diagram project UI
  - Render queue redesign beyond controller seam
  - Export behavior changes
  - Project schema migrations beyond compatibility preservation

## 4. Acceptance Criteria

- Functional:
  - Existing visible app behavior remains intact for render/load/save/export workflows.
  - Existing project JSON files remain loadable.
  - Existing renderer/exporter behavior remains unchanged.
- Architectural:
  - Canonical session keys exist and are reused.
  - Typed app state dataclasses exist using stdlib dataclasses.
  - Session adapter is present and used by app orchestration.
  - App controller provides render/project/export entrypoints.
  - Diagram analyzer skeleton with typed handler registry is present.
  - `app/app.py` is thinner (delegates analysis/render decision/project/export logic).
- Quality:
  - Unit tests pass, including new tests for adapter/controller/analyzer.

## 5. File-by-file Implementation Plan

- `app/state/keys.py`
  - Define canonical session keys for all current app state values.
- `app/state/model.py`
  - Add dataclass-based typed state structures (`AppState` + substate).
- `app/state/session_adapter.py`
  - Add `SessionAdapter` for `st.session_state` access and model mapping.
- `app/controller/actions.py`
  - Define lightweight typed action payload dataclasses.
- `app/controller/app_controller.py`
  - Add entrypoints:
    - `analyze_entrypoint`
    - `render_entrypoint`
    - `run_render`
    - `project_build_entrypoint`
    - `project_apply_entrypoint`
    - `project_new_entrypoint`
    - `export_bundle_entrypoint`
- `app/diagram/types.py`
  - Add `MermaidType` enum + `DiagramAnalysis`.
- `app/diagram/handlers/base.py`
  - Add base handler class and prefix-based helper.
- `app/diagram/handlers/*.py`
  - Add skeleton handlers for target Mermaid families.
- `app/diagram/analyzer.py`
  - Add registry-based analyzer and backward-compatible lint/tips bridge.
- `app/state_manager.py`
  - Replace raw key literals with canonical keys.
- `app/editor.py`, `app/ui_topbar.py`, `app/ui_editor.py`, `app/ui_sidebar.py`
  - Use canonical keys and avoid direct raw session key access.
- `app/app.py`
  - Delegate analysis/render/project/export decisions to controller + session adapter.
  - Preserve current UI composition and callbacks.
- `tests/test_session_adapter.py`
  - Add session-to-model and model-to-session tests.
- `tests/test_diagram_analyzer.py`
  - Add registry detection and compatibility tests.
- `tests/test_app_controller.py`
  - Add render-debounce and project payload entrypoint tests.

## 6. Proposed Order of Changes

1. Add state keys/model/adapter.
2. Add diagram types/handler skeleton/analyzer.
3. Add controller entrypoints.
4. Rewire app orchestration to adapter + controller.
5. Normalize UI/state-manager key usage.
6. Add tests.
7. Run compile + full suite and patch regressions.

## 7. Test Plan

- Static checks:
  - `python -m py_compile app.py app/*.py app/state/*.py app/controller/*.py app/diagram/*.py app/diagram/handlers/*.py tests/*.py`
- Unit tests:
  - `python -m unittest discover -s tests -v`
- Regression focus:
  - render decision/debounce path
  - project payload compatibility
  - analyzer type detection baseline
  - existing exporter/renderer tests unchanged

## 8. Rollback and Compatibility Strategy

- Keep old modules and behavior while introducing seams:
  - Existing `renderer.py`, `exporter.py`, `project_store.py` retained.
  - New controller delegates to existing logic, not replacements.
  - Analyzer bridges into existing validation/tips for compatibility.
- If regression appears:
  - Revert `app/app.py` wiring to pre-controller flow.
  - Keep new modules in place as dormant foundation.
- Project file compatibility:
  - Project loading continues via existing normalization logic.
  - No schema-breaking changes introduced in Slice 1.

## 9. Risks and Mitigations

- Risk: Adapter/controller wiring causes callback regressions.
  - Mitigation: Keep callback signatures stable; add focused controller tests.
- Risk: New analyzer misclassifies some diagrams.
  - Mitigation: Keep fallback to legacy warning/tips behavior.
- Risk: Session key drift during migration.
  - Mitigation: Canonical keys module and explicit adapter mapping tests.
- Risk: App composition still too dense.
  - Mitigation: Slice 1 only adds seams; Slice 2 can continue decomposition safely.

## 10. Implementation Status

- Implemented in this slice:
  - state model + keys + adapter
  - controller entrypoints for render/project/export
  - analyzer skeleton + handlers registry
  - app wiring update with behavior preservation
  - tests for new components

