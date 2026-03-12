# RFC: Slice 2 - Render Scheduling and Lifecycle Refactor

## Objective

Move render trigger policy, intent gating, and lifecycle status transitions out of UI orchestration into dedicated `render/*` modules, while preserving current visible behavior and keeping `renderer.py` internals intact.

## Scope

- Add `app/render/queue.py` for explicit render intents and status transitions.
- Add `app/render/service.py` as render lifecycle coordinator.
- Rewire `app/app.py` to delegate render scheduling to render service.
- Remove sleep-based debounce logic from UI orchestration.
- Keep export/preview behavior and renderer compatibility.

## Non-goals

- No new end-user features.
- No editor replacement.
- No export redesign.
- No multi-document UX.

## Design

- `RenderIntentQueue` manages:
  - statuses: `idle`, `pending`, `debouncing`, `ready`, `rendering`, `success`, `error`, `parse_error`
  - intent lifecycle: enqueue -> ready -> render -> completion
- `RenderLifecycleService`:
  - computes source/config signatures
  - enqueues manual/live intents
  - executes ready intent via existing `renderer.render_diagram`
  - updates render state keys
  - requests rerun during debouncing without `sleep`

## File-by-file Plan

- `app/render/queue.py`
  - add queue state dataclasses and status transitions
- `app/render/service.py`
  - add lifecycle input/output and render execution coordinator
- `app/state/keys.py`
  - add `RENDER_STATUS`, `RENDER_QUEUE_STATE`
- `app/state/model.py`, `app/state/session_adapter.py`, `app/state_manager.py`
  - include queue/lifecycle state
- `app/app.py`
  - remove inline debounce/render-decision logic
  - call render service and rerun only when queue requires poll
- tests:
  - add lifecycle and queue tests

