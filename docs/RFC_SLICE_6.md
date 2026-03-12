# RFC: Slice-6 Non-blocking and Cancellable Render Lifecycle

## Objective
Improve responsiveness by moving render execution off the synchronous Streamlit path, while keeping explicit lifecycle state and preserving render output fidelity.

## Scope
- Keep existing render queue + lifecycle model.
- Execute renders through a background worker path.
- Support safe supersession of stale intents.
- Add cancellation request semantics where practical (best-effort future cancel + stale result discard).

## Non-goals
- No render backend rewrite.
- No export redesign.
- No editor migration or multi-document model.

## Design
- `RenderLifecycleService` now:
  - submits render work to a background worker (`ThreadPoolExecutor` by default),
  - polls job completion on subsequent reruns,
  - applies results only if the intent is still active,
  - discards stale results as `superseded`.
- `RenderIntentQueue` now tracks:
  - active intent metadata,
  - cancel request markers,
  - superseded/completed intent ids.
- Cancellation semantics:
  - when a newer intent arrives during active render, the active intent is marked cancel-requested,
  - `future.cancel()` is attempted best-effort,
  - regardless of cancellation success, stale completion results are discarded safely.

## File-by-file Plan
- `app/render/queue.py`
  - Add status states for `cancel_requested` and `superseded`.
  - Track active intent and cancel/supersede metadata.
  - Add methods for cancel request, fast success, and stale-result discard checks.
- `app/render/service.py`
  - Add worker job model and submission/polling logic.
  - Return quickly while renders are in-flight (`should_request_rerun=True`).
  - Consume completed jobs safely and prevent stale overwrite.
- `tests/test_render_queue.py`
  - Update for new queue signatures/semantics.
  - Add cancel-request/superseded tests.
- `tests/test_render_service.py`
  - Add deterministic fake-future tests for async lifecycle:
    - debounce + async completion
    - parse error path
    - manual render
    - failure path
    - superseded stale result path

## Validation
- Full suite passed after changes.
