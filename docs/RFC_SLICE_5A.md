# RFC: Slice-5A Desktop Launch and Dependency Hardening

## Objective
Improve launch/render reliability in local desktop use by adding explicit preflight dependency checks, readiness classification, and actionable remediation messages without changing core render/export architecture.

## Scope
- Add startup/runtime preflight checks for Python runtime, Streamlit, Node, npx/mmdc, Mermaid CLI resolution, streamlit-ace, and desktop prerequisites.
- Classify environment as `ready`, `degraded`, or `blocked`.
- Surface status and remediation in app diagnostics and startup messaging.
- Harden desktop launcher failure paths with log-tail feedback.

## Non-goals
- No async render engine rewrite.
- No multi-document workflow changes.
- No Monaco/editor migration.
- No export architecture redesign.

## Design
- Extend `detect_environment` to return richer `EnvironmentStatus` with:
  - dependency checks
  - readiness classification
  - summary and remediation list
- Keep render backend compatible; add defensive fallback from broken `mmdc` probe to `npx`.
- Add runtime guidance by mapping render errors to actionable explanations.
- Desktop launcher runs preflight before booting Streamlit and writes diagnostics to `/tmp/mermaid_streamlit_desktop.log`.

## File-by-file Plan
- `app/renderer.py`
  - Extend environment model and detection logic.
  - Add readiness classifier and check metadata.
  - Improve command runner selection fallback.
- `app/diagnostics.py`
  - Include environment readiness/summary/remediation/checks in snapshots.
  - Expand error explanation coverage for dependency failures.
- `app/ui_diagnostics.py`
  - Display `ready/degraded/blocked` status prominently.
  - Show remediation and preflight check details.
- `app/app.py`
  - Show startup warning/error banners for degraded/blocked environments.
  - Show actionable render error guidance.
- `desktop_launcher.py`
  - Add desktop preflight and Python runtime probe.
  - Capture Streamlit stdout/stderr to log.
  - Include log-tail output in startup failure errors.
- `tests/test_renderer.py`
  - Add unit tests for blocked/degraded environment classification and runner fallback.
- `tests/test_diagnostics.py`
  - Add test coverage for new dependency-error explanation.
- `tests/test_desktop_launcher.py`
  - Add preflight behavior tests for blocked/ready paths.

## Validation
- Run full test suite.
- Confirm no behavior regressions when dependencies are present.
- Confirm missing dependency paths now return clear guidance.
