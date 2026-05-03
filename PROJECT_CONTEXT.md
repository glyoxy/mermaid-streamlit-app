# PROJECT_CONTEXT.md

Persistent memory for the `mermaid-streamlit-app` project and its planned
SwiftUI companion app (MermaidPad). Updated: 2026-05-04.

---

## 1. Repository at a Glance

| Item | Value |
|---|---|
| Location | `/Users/jc/Developer/mermaid-streamlit-app` |
| Language | Python 3 (Streamlit app) + planned Swift (macOS app) |
| Runtime deps | streamlit ≥1.40 <2, pywebview ≥6.1 <7, streamlit-ace ≥0.1.1 <0.2 |
| External CLI dep | Mermaid CLI (`mmdc` or `npx -y @mermaid-js/mermaid-cli@11.12.0`) |
| Node on this machine | v22.22.0 at `/usr/bin/node`; npx v10.9.4 |
| mmdc on this machine | **not globally installed** — npx fallback is active |
| Test framework | `unittest` (stdlib); 18 test files, ~1 258 lines; no `conftest.py` |
| Build config | No `pyproject.toml`, `setup.cfg`, or `setup.py` |
| Data directory | `~/.mermaid_studio/` (resolved via `MERMAID_STUDIO_HOME` env var or fallback chain) |
| Project file format | `.merproj.json` (JSON, includes source + all settings) |
| Source file formats | `.mmd`, `.md`, `.markdown`, `.txt`, `.mermaid` |

---

## 2. Repository Structure

```
mermaid-streamlit-app/
├── app.py                          # Root shim — delegates to app/app.py via runpy
├── desktop_launcher.py             # pywebview desktop wrapper; spawns Streamlit subprocess
├── requirements.txt                # 3 deps, range-pinned, no lock file
├── launch_desktop.sh               # Shell launcher for desktop mode
├── run_gui.command                 # macOS double-click launcher
├── Mermaid Diagram Renderer.app/   # macOS .app bundle wrapping the shell launcher
│
├── app/
│   ├── app.py                      # Main Streamlit entrypoint — layout, callbacks, lifecycle
│   ├── state_manager.py            # init_state, undo/redo, history, bump_editor_revision
│   ├── renderer.py                 # render_diagram(), detect_environment(), 32-entry LRU cache
│   ├── diagnostics.py              # DiagnosticSnapshot, explain_error()
│   ├── exporter.py                 # Project I/O, export bundles, file dialogs (~367 lines)
│   ├── storage.py                  # Writable data-dir resolution (MERMAID_STUDIO_HOME)
│   ├── editor.py                   # Editor panel / snippet panel rendering
│   ├── editor_backend.py           # Ace editor detection
│   ├── preview.py                  # SVG/PNG/PDF preview widget
│   ├── presets.py                  # 8 built-in preset diagrams + tips_for_diagram()
│   ├── validation.py               # estimate_node_count(), run_validation() — domain-aware
│   ├── template_registry.py        # Domain template loading from templates.json
│   ├── theme_manager.py            # Theme profiles, parse_theme_variables()
│   ├── project_store.py            # Session ↔ project payload mapping
│   ├── generator_ai.py             # AI system diagram builder (form → Mermaid source)
│   ├── generator_clinical.py       # Clinical pathway builder
│   ├── generator_governance.py     # Governance flow builder
│   ├── templates.json              # Domain template catalog
│   │
│   ├── controller/
│   │   ├── app_controller.py       # AppController: analyze, project CRUD, render decision, export
│   │   └── actions.py              # Typed action dataclasses (RenderEntrypoint, etc.)
│   │
│   ├── diagram/
│   │   ├── analyzer.py             # DiagramAnalyzer — type detection + per-type analysis
│   │   ├── types.py                # DiagramAnalysis dataclass, MermaidType enum (22 types)
│   │   └── handlers/               # One handler module per diagram type (20 files + base)
│   │
│   ├── render/
│   │   ├── service.py              # RenderLifecycleService — orchestrates queue + worker
│   │   ├── queue.py                # RenderIntentQueue — debounce/intent/cancel state machine
│   │   ├── worker.py               # RenderWorker — daemon thread, submits to registry
│   │   ├── registry.py             # RenderRegistry — thread-safe completed job deque
│   │   └── jobs.py                 # RenderIntent, RenderJob, WorkerResult dataclasses
│   │
│   ├── state/
│   │   ├── keys.py                 # SessionKey — single source of truth for all session keys
│   │   ├── model.py                # AppState dataclass tree (document/project/render/ui/history)
│   │   └── session_adapter.py      # SessionAdapter — typed read/write over st.session_state
│   │
│   └── ui_*.py                     # ui_topbar, ui_sidebar, ui_editor, ui_preview, ui_diagnostics
│
├── tests/                          # 18 test files, unittest, no conftest.py
├── docs/                           # ARCHITECTURE.md, ENGINEERING_REVIEW.md, RFC_SLICE1–6.md
├── examples/                       # alzheimers_mermaid_pathway.md (reference clinical diagram)
└── ARCHITECTURE_TARGET.md          # Target folder structure for future refactor
```

---

## 3. Key Components

### 3.1 Entry Points

| Mode | Command | Path |
|---|---|---|
| Browser (dev) | `streamlit run app/app.py` | `app/app.py → main()` |
| Browser (via shim) | `python app.py` | `app.py → runpy → app/app.py` |
| Desktop (pywebview) | `python desktop_launcher.py` | Spawns Streamlit on a free port, wraps in pywebview window |

### 3.2 Render Pipeline

```
TextEditor input
  → RenderLifecycleService.execute()           [service.py, @st.cache_resource singleton]
      → RenderIntentQueue                       [debounce, cancellation state machine]
      → RenderWorker (daemon thread)            [submits Process job]
      → render_diagram(RenderRequest)           [renderer.py]
          → SHA-256 LRU cache (32 entries)
          → subprocess: mmdc -i … -o … -t … -s …
          → or:         npx -y @mermaid-js/mermaid-cli@11.12.0 -i … -o …
          → threading.Lock(blocking=False)       [hard serialisation gate]
      → RenderRegistry.complete(WorkerResult)
  → st.rerun() poll loop (200 ms interval)
  → session state updated → PreviewView
```

### 3.3 State Management

- **`SessionKey`** (`state/keys.py`): 60+ string constants — single source of truth for all session keys.
- **`SessionAdapter`** (`state/session_adapter.py`): typed `get`/`set` wrapper over `st.session_state`. Also provides `to_app_state()` / `apply_app_state()` for structured round-trips.
- **`AppState`** (`state/model.py`): dataclass tree with six sub-states: `DocumentState`, `ProjectState`, `RenderState`, `UIState`, `HistoryState`, `DiagnosticsState`.
- **`state_manager.py`**: `init_state()`, `undo()`, `redo()`, `push_history_snapshot()`, `bump_editor_revision()`. Undo/redo is a plain Python list with an index pointer.

### 3.4 Diagram Types (22)

`MermaidType` enum in `diagram/types.py` (mirrors planned SwiftUI `DiagramType`):

`flowchart`, `sequence`, `class`, `state`, `er`, `gantt`, `pie`, `journey`, `timeline`, `mindmap`, `quadrant`, `sankey`, `requirement`, `c4`, `kanban`, `packet`, `gitgraph`, `block`, `architecture`, `radar`, `xychart`, plus `unknown`.

### 3.5 Domain Modes

Six domain modes drive template filtering, guided generation, and domain-aware validation:

- `General Mermaid` (default)
- `Clinical Pathway` — generator: `generator_clinical.py`
- `AI System` — generator: `generator_ai.py`
- `Governance / Risk` — generator: `generator_governance.py`
- `Project Timeline`
- `Laboratory Workflow`

### 3.6 Validation Rules (`validation.py`)

Pre-render checks (language-agnostic, suitable for porting to Swift):

- Unknown diagram type (first line not recognised)
- Unbalanced brackets / braces / parentheses
- Malformed arrows (`->` without valid Mermaid syntax)
- Node count > 120 (performance warning)
- Label length > 80 chars (overflow warning)
- Source > 500 lines (large diagram warning)
- Domain-specific: Clinical (no patient/start node, no follow-up), Governance (no escalation/approval), AI System (no output/inference/feedback), Project Timeline (should be Gantt), Laboratory Workflow (no pre/analytical/post-analytical stages)

### 3.7 Export System

- **Formats:** SVG, PNG, PDF
- **Presets:** Custom, Presentation, Document, Poster, Handout, High-res archive
- **Bundle:** ZIP containing rendered assets + `.mmd` source + `.md` wrapper + `.merproj.json` + manifest
- **Autosave:** every 2 s if payload hash has changed, to `~/.mermaid_studio/autosave/`
- **Scale:** configurable 1×–8×; default 3×

### 3.8 Environment Detection (`renderer.py → detect_environment()`)

Probes: `python`, `streamlit`, `node`, `npx`/`mmdc`, `streamlit-ace`, `pywebview` (desktop only).
Readiness levels: `ready`, `degraded`, `blocked`.
Remediation strings are attached to each failed check and surfaced in `DiagnosticsView`.

### 3.9 Desktop Launcher (`desktop_launcher.py`)

- Runs a preflight check (venv Python, Streamlit importability, pywebview, environment status)
- Finds a free port via `socket.bind(("127.0.0.1", 0))`
- Spawns `streamlit run` as a `subprocess.Popen` with stdout/stderr redirected to `/tmp/mermaid_streamlit_desktop.log`
- Polls until HTTP 200 from `http://127.0.0.1:{port}`
- Opens pywebview window (1440×980, resizable)
- Daemon thread watches Streamlit process and destroys window if it exits

---

## 4. Identified Risks

### Risk 1 — Single-threaded render lock (HIGH)
`renderer.py` uses `threading.Lock(blocking=False)`. If the lock is held by the background render worker, **any** direct call to `render_diagram()` — including the high-res PNG generator and every export bundle asset — immediately returns "Renderer is busy" from the Streamlit main thread. No queuing, no retry. This affects `_generate_high_res_png()` and `export_bundle_entrypoint()` in `app_controller.py`.

### Risk 2 — `TimeoutExpired` stdout/stderr decoding (MEDIUM)
`subprocess.run(..., text=True)` with `timeout=` raises `subprocess.TimeoutExpired` whose `.stdout` and `.stderr` attributes are `bytes | None`, not `str`, even though the process was launched in text mode. The current code passes them directly into `RenderResult` without decoding, producing `None` or raw bytes in the diagnostics stderr display on timeout failures.

### Risk 3 — Dual-import fallback swallows real errors (MEDIUM)
Every module has:
```python
try:
    from .x import …
except ImportError:
    from x import …
```
A genuine missing-dependency `ImportError` (e.g. wrong package installed) is silently caught and retried with a flat import, masking the real problem. This makes dependency debugging harder.

### Risk 4 — No `conftest.py` or `pyproject.toml` (MEDIUM)
Running `pytest tests/` from a clean checkout fails unless the caller has already manipulated `sys.path`. There is no `pyproject.toml`, `setup.cfg`, or `conftest.py`. This blocks CI adoption without workarounds.

### Risk 5 — `RenderLifecycleService` shared across browser sessions (LOW–MEDIUM)
`@st.cache_resource` creates **one** `RenderLifecycleService` instance per process, shared across all browser tabs/users. In a multi-tab scenario the `RenderRegistry` and `RenderWorker` are shared; a long render in one tab stalls the queue for all tabs. For the current single-user desktop use case this is acceptable, but it is a latent risk if the app is ever served to multiple users.

### Risk 6 — Unpinned dependencies (LOW)
`requirements.txt` uses range pinning (`>=1.40,<2`) with no lock file. A minor Streamlit release could silently change widget behaviour (e.g. `st.session_state` mutation semantics changed between 1.x patch versions in 2024).

### Risk 7 — `mmdc` not globally installed on this machine (INFO)
`which mmdc` returns nothing. All rendering falls back to `npx -y @mermaid-js/mermaid-cli@11.12.0`, which downloads the package on first run and requires an internet connection the first time. The npx cache warms on subsequent runs.

---

## 5. Design Decisions So Far

### 5.1 Architecture layers (Python app)

The codebase has been refactored through six documented RFC slices from a monolithic `app.py` toward a layered architecture:

```
UI layer         app/app.py + ui_*.py          Streamlit widgets + callbacks
Controller       controller/app_controller.py  Thin façade, no UI code
Domain           diagram/, generator_*.py      Pure business logic, no Streamlit
Render pipeline  render/                        Intent queue + worker + registry
State            state/                         Keys, adapter, typed model
Storage          exporter.py, storage.py        Project I/O, file dialogs
```

Callbacks in `app/app.py` are private `_functions` that mutate session state, then passed as callables into UI modules. This keeps Streamlit concerns out of lower layers.

### 5.2 Render lifecycle design

The render pipeline uses an **intent queue** pattern rather than direct invocation:
- Each keypress enqueues a `RenderIntent` with a debounce deadline
- A single daemon thread (`RenderWorker`) processes one job at a time
- Completed results are deposited in `RenderRegistry` and polled by `RenderLifecycleService.execute()` on each Streamlit rerun
- Superseded/cancelled intents are reconciled without applying their results
- The service is cached via `@st.cache_resource` to survive reruns

### 5.3 Session state as the single source of truth

All mutable app state lives in `st.session_state`, keyed by `SessionKey` constants. `SessionAdapter` is the only sanctioned read/write interface. The `AppState` dataclass provides a structured mirror for non-Streamlit code (tests, controller logic).

### 5.4 Local-first, no cloud

No remote calls, no authentication, no sync. All data lives in `~/.mermaid_studio/` or a path provided via `MERMAID_STUDIO_HOME`. Export produces local files only.

### 5.5 Domain-driven templates and guided generation

Templates are JSON-backed (`templates.json`) and domain-filtered. Guided generators (`generator_clinical.py`, `generator_ai.py`, `generator_governance.py`) produce Mermaid source from structured form inputs — allowing non-technical users to create diagrams without writing syntax.

### 5.6 Dual-launch architecture

The app runs in two modes from a single codebase:
- **Browser mode**: `streamlit run app/app.py` — standard Streamlit in a browser tab
- **Desktop mode**: `python desktop_launcher.py` — pywebview wraps a locally-spawned Streamlit instance in a native macOS window

The `app.py` root shim uses `runpy.run_path()` to delegate to `app/app.py`, avoiding import issues when the working directory is the repo root.

---

## 6. Engineering Rules

### General

- Work in small, reviewable slices.
- Do not perform broad rewrites unless explicitly approved.
- Every change must leave the app runnable.
- Prefer boring, reliable code over clever abstractions.
- Explain why each file was modified.
- After each slice, provide test commands and expected results.

### Python Streamlit App

- Treat the current Python app as the reference implementation.
- Do not bypass `SessionAdapter` or `SessionKey` for session state.
- Do not place Streamlit UI logic inside domain, render, validation, or controller modules.
- Keep controller code thin; business logic belongs in domain/service modules.
- Do not directly call `render_diagram()` from new UI code unless the render lifecycle implications are understood.
- Preserve the intent queue/render worker model unless a specific refactor slice is approved.
- Any change to rendering must include a smoke test using a simple Mermaid diagram.
- Any change to validation must include tests for at least one valid and one invalid diagram.
- Do not weaken diagnostics or hide subprocess errors.

### SwiftUI MermaidPad App

- MermaidPad is the future native macOS UI.
- The Python app remains the reference implementation during early SwiftUI development.
- Build MermaidPad as local-first, macOS-only, and non-cloud for v1.
- Use SwiftUI for UI and Swift Concurrency for rendering workflows.
- Use `Foundation.Process` for `mmdc` / `npx` execution.
- Do not sandbox v1 unless subprocess execution has been proven to work.
- Use `WKWebView` for SVG preview.
- Keep file support simple initially: `.mmd`, `.md`, `.txt`.
- Do not implement `.merproj.json` support until the basic app is stable.
- Do not introduce iCloud, database storage, account login, or sync in v1.

### Python ↔ Swift Alignment

- MermaidPad should mirror the Python app's `MermaidType` enum (22 types).
- Swift validation should initially port the Python validation rules from `validation.py`.
- Swift rendering should initially mirror the Python renderer strategy:
  - prefer global `mmdc`
  - fallback to `npx -y @mermaid-js/mermaid-cli@11.12.0`
- Keep domain modes aligned across both apps:
  - General Mermaid
  - Clinical Pathway
  - AI System
  - Governance / Risk
  - Project Timeline
  - Laboratory Workflow
- Any divergence between Python and Swift behaviour must be explicitly documented in this file.

### Safe Change Protocol

**Before editing:**
- Read `PROJECT_CONTEXT.md`.
- Summarise the intended change.
- List files likely to be modified.
- State risks and rollback plan.

**During editing:**
- Make the smallest viable change.
- Avoid touching unrelated files.
- Preserve existing tests unless replacing them with better coverage.

**After editing:**
- Run relevant tests.
- Run a Mermaid render smoke test where applicable.
- Summarise files changed.
- Update `PROJECT_CONTEXT.md` if architecture, risks, or decisions changed.

### Do Not Touch Without Explicit Approval

- Replacing the render lifecycle architecture.
- Replacing the session state model.
- Changing the project file format (`.merproj.json`).
- Adding cloud sync.
- Adding authentication.
- Adding iOS/iPadOS targets.
- Enabling sandboxing in MermaidPad.
- Large-scale folder restructuring.
- Removing Python app functionality because MermaidPad exists.

---

## 7. Current Priorities

1. ~~Stabilise current Python app and document risks.~~ ✓
2. ~~Create MermaidPad macOS SwiftUI scaffold (Slice 1).~~ ✓ — `MermaidPad/` created 2026-05-03
3. ~~Add `EnvironmentProbe`, `RenderService` actor, `WKWebView` preview (Slice 2).~~ ✓ — completed 2026-05-03
4. ~~Add `EditorToolbar`, `ValidationBanner`, `SnippetPanel`, export, inspector, templates (Slice 3).~~ ✓ — completed 2026-05-04
5. **[NEXT]** Add `PreferencesView`, `AppCommands` menu wiring, keyboard shortcuts, render cache (Slice 4).
6. Add workspace/multi-diagram management UI, workspace sidebar (Slice 5).

### Slice 3 deliverables (completed 2026-05-04)

**Scope originally planned:** `DiagramValidator`, `ValidationBanner`, `EditorToolbar`, `SnippetPanel`, manual Render trigger wiring.  
**Scope as delivered:** all of the above plus `LintingService`, `LintPanel`, full export via `RenderService.export()`, `MetadataInspectorView`, `TemplateGalleryView`, `RendererDiagnosticsView`, workspace/multi-diagram model, and `DiagramMetadata` persistence.

Files created or modified:

| File | Purpose |
|---|---|
| `MermaidPad/Models/ValidationResult.swift` | `ValidationSeverity`, `ValidationIssue` (with `Rule` enum, 6 cases), `ValidationResult`; no SwiftUI dependency — pure value types |
| `MermaidPad/Models/LintIssue.swift` | `LintSeverity`, `LintIssue` — lightweight value types for semantic linting results |
| `MermaidPad/Models/DiagramMetadata.swift` | `DiagramMetadata: Codable` — title, description, tags, author, timestamps, relatedDiagramIDs; `tagText` binding helper |
| `MermaidPad/Models/DiagramTemplate.swift` | `DiagramTemplate: Identifiable` — built-in diagram starter definition |
| `MermaidPad/Models/MermaidWorkspace.swift` | `WorkspaceDiagram`, `MermaidWorkspace` — multi-diagram container; add/remove/replace helpers |
| `MermaidPad/Models/ExportFormat.swift` | `ExportFormat: CaseIterable` — SVG, PNG, PDF with `UTType` and file extension |
| `MermaidPad/Models/MermaidDocument.swift` | Extended with `metadata`, `notes`, `workspace`, `activeDiagramID`; `markUpdated()`; workspace CRUD methods; base64-JSON metadata persistence header; **fixed `init(configuration:)` delegating-init compile error** |
| `MermaidPad/Services/DiagramValidator.swift` | 6 heuristic rules: `checkUnknownType`, `checkUnbalancedDelimiters`, `checkMalformedArrows`, `checkNodeCount`, `checkLabelLength`, `checkSourceLength`; all internal (unit-testable) |
| `MermaidPad/Services/LintingService.swift` | `checkDiagramType`, `checkOrphanArrows`, `checkDuplicateNodeIDs`; results sorted errors-first |
| `MermaidPad/Services/RenderService.swift` | Added `export(source:to:format:theme:) async throws -> ExportResult`; PNG and PDF export via mmdc/npx |
| `MermaidPad/Services/TemplateService.swift` | 9 built-in templates: flowchart, sequence, class, ER, state, Gantt, timeline, journey, mindmap |
| `MermaidPad/Views/Shared/ValidationBanner.swift` | Dismissible error/warning banner showing `result.leadIssue`; resets on result change |
| `MermaidPad/Views/Shared/LintPanel.swift` | Collapsible issue list with row selection, line numbers, severity icons |
| `MermaidPad/Views/Editor/EditorToolbar.swift` | Diagram-type badge, Render (⌘R), Reset, Clear, Snippets popover, Templates button |
| `MermaidPad/Views/Editor/SnippetPanel.swift` | Two sections: full Templates (4 diagram starters) and Insert fragments (4 flow primitives) |
| `MermaidPad/Views/Editor/EditorView.swift` | Added `onNewFromTemplate`, `lintIssues`, `scheduleLint()` (300 ms debounce), `LintPanel` at bottom; `sourceBinding` calls `markUpdated()` |
| `MermaidPad/Views/Main/MainSplitView.swift` | Wired `renderRequestID` UUID toggle, `onRenderRequested`, `onNewFromTemplate`; `MetadataInspectorView` in `HSplitView`; `TemplateGalleryView` sheet |
| `MermaidPad/Views/Preview/PreviewView.swift` | Added `renderRequestID` parameter and `onChange` trigger; full export via `NSSavePanel` + `RenderService.export()`; export notice alert; `RendererDiagnosticsView` sheet; `LintPanel` in error panel |
| `MermaidPad/Views/Preview/RendererDiagnosticsView.swift` | Read-only environment check list with Refresh; calls `RenderService.invalidateEnvironmentCache()` |
| `MermaidPad/Views/Inspector/MetadataInspectorView.swift` | Collapsible Metadata and Notes sections; bindings to `DiagramMetadata` fields; notes `TextEditor` |
| `MermaidPad/Views/Templates/TemplateGalleryView.swift` | Searchable, filterable template gallery; `NavigationSplitView` list + detail; source preview |
| `MermaidPadTests/DiagramValidatorTests.swift` | 28 unit tests covering all 6 rules (boundary conditions, comment stripping, sequence skip), `ValidationResult` helpers, and `ValidationIssue` equality semantics |

**Test suite after Slice 3:** 99 tests, 0 failures.

**Render-trigger wiring (Slice 3 design, now implemented):**
```
EditorToolbar Render button (⌘R)
  → onRenderRequested() closure (EditorView → MainSplitView)
  → MainSplitView: renderRequestID = UUID()
  → PreviewView.onChange(of: renderRequestID)
  → scheduleRender(immediate: true)   // bypasses 400 ms debounce
```

**Two-tier issue reporting in the editor:**

| Tier | Source | Display | Purpose |
|---|---|---|---|
| Structural | `DiagramValidator` → `ValidationResult` | `ValidationBanner` (top of editor) | 6 rules from Python `validation.py`; shown immediately on source change |
| Semantic | `LintingService` → `[LintIssue]` | `LintPanel` (bottom of editor and error panel) | Orphan arrows, duplicate node IDs, missing diagram type; 300 ms debounce |

**Slice 3 known limitations (document for future slices):**

| Limitation | Impact | Suggested fix |
|---|---|---|
| `AppCommands.swift` Render/Export menu items still disabled | Keyboard shortcut ⌘R in menu bar does nothing (toolbar shortcut works) | Wire `AppCommands` to a shared action model or `FocusedValue` (Slice 4) |
| Workspace sidebar not implemented | Workspace/multi-diagram model is complete in `MermaidDocument` but no UI to switch diagrams | Add workspace panel to `SidebarView` (Slice 5) |
| No render cache | Identical diagrams re-render on every request | `NSCache<NSString, NSData>` keyed on SHA-256(source + format + theme) in `RenderService` (Slice 4) |
| Theme is always `"default"` | Diagrams may look washed out in dark mode | Observe `NSAppearance` and pass `"dark"` when appropriate (Slice 4 preferences) |
| PNG/PDF export delegates entirely to mmdc/npx | Export fails if renderer is not installed | Same mitigation as render — provide clear diagnostics via `RendererDiagnosticsView` |

---

### Slice 2 deliverables (completed 2026-05-03)

Files created or modified:

| File | Purpose |
|---|---|
| `MermaidPad/Extensions/Process+Async.swift` | `Process.runAsync()` — async/await bridge for Foundation.Process; captures stdout, stderr, exit code, timedOut flag; `TimeoutFlag` class for thread-safe timeout tracking |
| `MermaidPad/Services/EnvironmentProbe.swift` | `EnvironmentProbe` actor — probes for node, npx, mmdc; readiness levels: ready/degraded/blocked; caches result; `EnvironmentStatus` and `EnvironmentCheck` types |
| `MermaidPad/Services/RenderService.swift` | `RenderService` actor — render source → SVG via mmdc (preferred) or npx fallback; writes/reads temp files; `RenderResult` and `RenderError` types |
| `MermaidPad/Views/Preview/PreviewView.swift` | Full replacement — `WKWebView` via `SVGWebView: NSViewRepresentable`; debounced auto-render (400 ms); `PreviewState` enum (idle/rendering/success/failure); error panel with Retry |
| `MermaidPad/Views/Sidebar/SidebarView.swift` | Updated rendering section to show live status |
| `MermaidPad/Views/Editor/EditorView.swift` | Fixed pre-existing Slice 1 compile errors (`.accent` → `Color.accentColor`, `.textBackgroundColor` → `Color(.textBackgroundColor)`) |
| `project.yml` | Added `Extensions` and `Services` source paths |

**Render flow:**
```
user edits source
  → PreviewView.onChange (400 ms debounce via Task.sleep)
  → MainActor: capture source, set state = .rendering
  → await RenderService.shared.render(source:)    [actor hop]
      → EnvironmentProbe.status()                  [cached after first call]
      → write source to /tmp/mermaidpad_in_<uuid>.mmd
      → Process.runAsync(mmdc or npx, timeout: 30 s)
          → terminationHandler → read stdout/stderr → resume continuation
      → read /tmp/mermaidpad_out_<uuid>.svg
      → defer: delete both temp files
      → return RenderResult(svgString, renderer, duration)
  → MainActor: wrap SVG in HTML, set state = .success(html:renderer:seconds:)
  → SVGWebView.updateNSView → WKWebView.loadHTMLString(html)
```

**Slice 2 known limitations (document for future slices):**

| Limitation | Impact | Suggested fix |
|---|---|---|
| First-ever npx run downloads ~20 MB — can exceed 30 s timeout on a slow connection | Render fails until the npx cache is warm | Show a "Downloading Mermaid CLI…" status banner; increase first-run timeout |
| No process-level cancellation — a slow in-flight render blocks the actor until it finishes or times out | Slightly stale previews during rapid heavy edits | Add a `withTaskCancellationHandler` that calls `process.terminate()` |
| `invalidateEnvironmentCache()` is `async` — callers must wrap it in `Task {}` | Minor ergonomic overhead | Wire to a Retry button in `DiagnosticsView` (Slice 4) |
| No render cache — `NSCache` was in the design plan but not implemented | Identical diagrams re-render on every edit | Implement SHA-256 keyed `NSCache<NSString, NSData>` in `RenderService` (Slice 4) |
| SVG theme does not follow system appearance — Mermaid theme is always `"default"` | Diagrams may look washed out in dark mode | Observe `NSAppearance` and pass `"dark"` when appropriate (Slice 5 preferences) |

### Slice 1 deliverables (completed 2026-05-03)

Files created under `MermaidPad/`:

| File | Purpose |
|---|---|
| `project.yml` | xcodegen config — app + test targets, macOS 14, no sandbox |
| `MermaidPad/App/MermaidPadApp.swift` | `@main` `DocumentGroup` entry point |
| `MermaidPad/App/AppCommands.swift` | Menu bar skeleton (Render/Export disabled until Slice 2) |
| `MermaidPad/Models/MermaidDocument.swift` | `FileDocument` + custom UTType `com.mermaidpad.mermaid-source` |
| `MermaidPad/Models/DiagramType.swift` | 22-case enum mirroring Python `MermaidType`; `detect(from:)` |
| `MermaidPad/Views/Main/MainSplitView.swift` | `NavigationSplitView` wiring sidebar / editor / preview |
| `MermaidPad/Views/Sidebar/SidebarView.swift` | Live stats (type, lines, chars, large-diagram warning) |
| `MermaidPad/Views/Editor/EditorView.swift` | `TextEditor` + diagram-type badge toolbar |
| `MermaidPad/Views/Preview/PreviewView.swift` | Placeholder panel (WKWebView in Slice 2) |
| `MermaidPad/Resources/Info.plist` | UTType export declaration for `.mmd`/`.mermaid` |
| `MermaidPad/Resources/MermaidPad.entitlements` | `app-sandbox=false`, `user-selected.read-write=true` |
| `MermaidPad/Resources/Assets.xcassets/` | Stub asset catalogue + AppIcon slot |
| `MermaidPadTests/DiagramTypeTests.swift` | 30 tests: all 22 type detections + edge cases + enum integrity |
| `MermaidPadTests/MermaidDocumentTests.swift` | 15 tests: default doc, computed props, file roundtrip, UTType |

**Explicitly out of scope for now:**
- Cloud sync
- iCloud document storage
- Account login
- iOS / iPadOS
- Multi-user server deployment
- Plugin system
- Full `.merproj.json` compatibility in MermaidPad

---

## 8. Planned SwiftUI Companion App (MermaidPad)

### 6.1 Purpose

A native macOS SwiftUI app providing a clean, local-first interface for creating, editing, previewing, validating, and exporting Mermaid diagrams — without requiring a browser or Python runtime.

### 6.2 Key design decisions (approved in design session)

- **App name:** MermaidPad
- **Target:** macOS only (first version); SwiftUI
- **Document model:** `MermaidDocument` conforming to `FileDocument` — native open/save for `.mmd`, `.md`, `.txt`
- **Preview:** `WKWebView` for SVG (inline HTML wrapper), `NSImage` for PNG, `PDFView` for PDF
- **Rendering:** `Foundation.Process` calling `mmdc` (preferred) or `npx -y @mermaid-js/mermaid-cli@11.12.0` (fallback) — same strategy as the Python app
- **Async model:** Swift Concurrency (`async/await`, actor-isolated `RenderService`)
- **Cache:** `NSCache<NSString, NSData>` keyed on SHA-256 of (source + format + theme + scale)
- **No cloud sync** in v1
- **No sandbox** in v1 (subprocess launch requires `com.apple.security.app-sandbox` to be false until proper entitlements are worked out)

### 6.3 Folder structure (planned)

```
MermaidPad/
├── MermaidPad.xcodeproj/
└── MermaidPad/
    ├── App/          MermaidPadApp.swift, AppCommands.swift
    ├── Models/       MermaidDocument, DiagramType, RenderResult, EnvironmentStatus, ExportOptions
    ├── Services/     RenderService (actor), EnvironmentProbe, DiagramValidator, ExportService, RenderCache
    ├── Views/
    │   ├── Main/     MainSplitView, WelcomeView
    │   ├── Editor/   EditorView, EditorToolbar, SnippetPanel
    │   ├── Preview/  PreviewView, PreviewToolbar, ZoomControls
    │   ├── Diagnostics/ DiagnosticsView, EnvironmentRow
    │   ├── Export/   ExportSheet
    │   └── Shared/   StatusBar, ValidationBanner, BadgeView
    ├── Resources/    Assets.xcassets, MermaidPad.entitlements, Presets/presets.json
    └── Extensions/   Process+Async.swift, UTType+Mermaid.swift
```

### 6.4 Staged implementation plan

| Stage | Scope | Est. effort |
|---|---|---|
| 1 | Project skeleton, `MermaidDocument` FileDocument, `NavigationSplitView` shell, `TextEditor`, `DiagramType.detect()` | 3 days |
| 2 | `EnvironmentProbe`, `RenderService` actor, `Process+Async`, `WKWebView` preview, debounce | 4 days |
| 3 | `EditorToolbar`, `ValidationBanner` (port from Python `validation.py`), `SnippetPanel` | 3 days |
| 4 | `DiagnosticsView`, `ExportSheet`, `ExportService` + `NSSavePanel`, `WelcomeView` | 3 days |
| 5 | `PreferencesView`, `AppCommands` menu, `StatusBar`, keyboard shortcuts | 3 days |

### 6.5 DiagramType enum (Swift) — mirrors Python MermaidType exactly

22 cases: `unknown`, `flowchart`, `sequence`, `classDiagram`, `stateDiagram`, `er`, `gantt`, `pie`, `journey`, `timeline`, `mindmap`, `quadrant`, `sankey`, `requirement`, `c4`, `kanban`, `packet`, `gitgraph`, `block`, `architecture`, `radar`, `xychart`.

### 6.6 Validation rules to port

All rules from Python `validation.py` (`run_validation()`) will be ported to Swift `DiagramValidator`:
- Unknown type, unbalanced delimiters, malformed arrows, node count >120, label overflow >80 chars, source >500 lines
- Domain-aware rules for Clinical, Governance, AI System, Project Timeline, Laboratory Workflow modes

---

## 9. Assumptions

1. **Single-user, local-only** — no multi-user or network scenarios are in scope for either app in v1.
2. **macOS only** — no iOS, iPadOS, or Windows targets planned.
3. **Node.js is pre-installed** — both apps depend on Node/npx being available on the host machine. Neither installs Node automatically.
4. **mmdc may not be globally installed** — the npx fallback is the supported path and must always work offline after the npx cache is warm.
5. **Python venv is managed by the user** — the Python app does not self-install its virtualenv. `desktop_launcher.py` expects `.venv/bin/python` to exist.
6. **`.merproj.json` is the canonical project format** — the Swift app will read `.mmd`/`.md` source files only (v1); full `.merproj.json` project support is a future slice.
7. **No app sandbox in MermaidPad v1** — subprocess launch of `mmdc`/`npx` requires `com.apple.security.app-sandbox = false`. This is acceptable for a local developer tool; sandboxing with XPC or a helper tool is a future hardening step.
8. **The Python app is not modified** during SwiftUI development unless a shared data format or IPC boundary is established (not planned for v1).
9. **Australian English** is used in all documentation, comments, and UI copy.
10. **Small, working increments** — no feature is merged unless it builds cleanly, passes tests, and leaves the app in a working state.

---

## 10. Quick-Reference Commands

```bash
# Run the Python app (browser mode)
cd /Users/jc/Developer/mermaid-streamlit-app
source .venv/bin/activate
streamlit run app/app.py

# Run in desktop (pywebview) mode
python desktop_launcher.py

# Run the test suite
python -m pytest tests/ -v

# Environment smoke-check (no UI)
python - <<'EOF'
from app.renderer import detect_environment
env = detect_environment()
print(f"Readiness: {env.readiness} — {env.summary}")
for c in env.checks:
    print(f"  [{c['status']:8}] {c['name']}: {c['detail']}")
EOF

# Test mmdc / npx render directly
cat > /tmp/test.mmd <<'EOF'
graph TD
    A[Start] --> B{Render?}
    B -->|Yes| C[Show Preview]
    B -->|No| D[Show Error]
EOF

npx -y @mermaid-js/mermaid-cli@11.12.0 \
    -i /tmp/test.mmd -o /tmp/test.svg -t default -s 2 \
    && open /tmp/test.svg

# Build MermaidPad — Slice 1 scaffold (run from repo root)
cd /Users/jc/Developer/mermaid-streamlit-app/MermaidPad
xcodegen generate                          # generates MermaidPad.xcodeproj
xcodebuild build \
    -project MermaidPad.xcodeproj \
    -scheme MermaidPad \
    -destination 'platform=macOS,arch=arm64' \
    | xcpretty

# Run MermaidPad unit tests
xcodebuild test \
    -project MermaidPad.xcodeproj \
    -scheme MermaidPadTests \
    -destination 'platform=macOS,arch=arm64' \
    | xcpretty

# Open in Xcode (after xcodegen)
open MermaidPad.xcodeproj
```

---

## 11. Key Files to Read First

When starting a new work session, read these files in order for full context:

1. `PROJECT_CONTEXT.md` — this file
2. `docs/ARCHITECTURE.md` — current architecture diagram
3. `ARCHITECTURE_TARGET.md` — target folder structure for the next refactor slice
4. `app/app.py` — main orchestration; where all callbacks live
5. `app/renderer.py` — render subprocess logic and environment detection
6. `app/render/service.py` — intent queue lifecycle
7. `app/state/keys.py` — all session state keys
8. `docs/ENGINEERING_REVIEW.md` — known weaknesses and quick wins

---

*This file should be updated whenever a significant design decision is made, a risk is resolved, or a new component is added.*
