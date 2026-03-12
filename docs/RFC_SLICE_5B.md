# RFC: Slice-5B State Mutation Consolidation (Migration-Now Patch)

## Objective
Remove all remaining direct `st.session_state` mutations previously marked as “should be migrated now” and route them through canonical `SessionAdapter` usage while preserving current behavior.

## Scope
- Migrate targeted editor mutations and reads:
  - `EDITOR_REVISION` reads
  - `DIAGRAM_INPUT` reads/writes
  - `ACE_AVAILABLE` writes
  - `SNIPPET_NAME` reads/writes
- Migrate targeted state-manager mutations:
  - preset writes (`DIAGRAM_INPUT`, `PROJECT_NAME`)
  - snippet insertion writes (`DIAGRAM_INPUT`)
  - undo/redo source restoration writes (`DIAGRAM_INPUT`)

## Non-goals
- No history subsystem redesign.
- No render/export architecture changes.
- No editor backend redesign.
- No new dependencies.

## Design
- Add a local `_session()` helper in affected modules returning `SessionAdapter(st.session_state)`.
- Replace direct target key access with `SessionAdapter.get/set`.
- Keep existing history/index logic and callback timing unchanged.

## File-by-file Plan
- `app/editor.py`
  - Import `SessionAdapter`.
  - Add `_session()` helper.
  - Replace raw `st.session_state` target accesses with adapter `get/set`.
- `app/state_manager.py`
  - Import `SessionAdapter`.
  - Add `_session()` helper.
  - Replace targeted `DIAGRAM_INPUT` and `PROJECT_NAME` writes with adapter `set`.
  - Keep other raw accesses in place where currently accepted as temporary exceptions.
- `tests/test_state_mutation_consolidation.py`
  - Add behavior-preservation tests for preset/snippet/undo/redo flows.
  - Add source guard tests to ensure migration-now raw patterns are removed.

## Validation
- Run full test suite.
- Verify no new raw session mutations were introduced outside `state/*`.
