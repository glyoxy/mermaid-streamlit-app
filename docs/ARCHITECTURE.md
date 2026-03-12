# Mermaid Diagram Studio Architecture

## Improved Project Structure

```text
mermaid-streamlit-app/
  app.py                          # compatibility entrypoint
  desktop_launcher.py             # pywebview desktop shell
  launch_desktop.sh
  app/
    __init__.py
    app.py                        # main Streamlit orchestrator
    diagnostics.py
    editor.py
    exporter.py
    generator_ai.py
    generator_clinical.py
    generator_governance.py
    presets.py
    preview.py
    project_store.py
    renderer.py
    storage.py
    state_manager.py
    template_registry.py
    theme_manager.py
    ui_diagnostics.py
    ui_editor.py
    ui_preview.py
    ui_sidebar.py
    ui_topbar.py
    validation.py
    templates.json
  tests/
    test_diagnostics.py
    test_exporter.py
    test_generators.py
    test_presets.py
    test_project_store.py
    test_renderer.py
    test_storage.py
    test_template_registry.py
    test_theme_manager.py
    test_validation.py
  docs/
    ARCHITECTURE.md
```

## Architecture Diagram

```mermaid
flowchart LR
    UI["Streamlit UI (app/app.py)"]
    UITop["ui_topbar.py"]
    UIEditor["ui_editor.py"]
    UISide["ui_sidebar.py"]
    UIPreview["ui_preview.py"]
    UIDiag["ui_diagnostics.py"]
    Editor["editor.py"]
    State["state_manager.py"]
    Presets["presets.py"]
    Theme["theme_manager.py"]
    Renderer["renderer.py"]
    Validation["validation.py"]
    Templates["template_registry.py + templates.json"]
    Generators["generator_clinical.py / generator_ai.py / generator_governance.py"]
    Preview["preview.py"]
    Exporter["exporter.py"]
    ProjectStore["project_store.py"]
    Diagnostics["diagnostics.py"]
    Storage["storage.py"]
    Desktop["desktop_launcher.py (pywebview)"]
    MermaidCLI["Mermaid CLI (local npx/mmdc)"]
    Files["Local Filesystem (projects/themes/autosave)"]

    Desktop --> UI
    UI --> Editor
    UI --> State
    UI --> UITop
    UI --> UIEditor
    UI --> UISide
    UI --> UIPreview
    UI --> UIDiag
    UI --> Presets
    UI --> Theme
    UI --> Renderer
    UI --> Validation
    UI --> Templates
    UI --> Generators
    UI --> Preview
    UI --> Exporter
    UI --> ProjectStore
    UI --> Diagnostics
    UI --> Storage
    Renderer --> MermaidCLI
    Theme --> Files
    Exporter --> Files
    Storage --> Files
    UI --> Files
```

## UX Layout Diagram

```mermaid
flowchart TB
    Top["Header: Title + Status Notices"]
    Body["Main Work Area"]
    Left["Left Panel\nCode Editor\nSnippet Library\nSyntax Helper"]
    Right["Right Panel\nProject Controls\nPresets\nRender Controls\nTheme Profiles"]
    Preview["Preview Section\nInteractive Pan/Zoom Viewer\nExport Actions"]
    Diag["Bottom Diagnostics\nEnvironment, Render Metrics, Error Explanations"]

    Top --> Body
    Body --> Left
    Body --> Right
    Body --> Preview
    Preview --> Diag
```

## Rendering Pipeline Notes

- `renderer.py` detects local Node/npm/npx/mmdc.
- Mermaid CLI is pinned with `MERMAID_CLI_VERSION` (default `11.12.0`).
- If `mmdc` is missing, `npx -y @mermaid-js/mermaid-cli@<version>` is used.
- Rendering includes timeout protection and queue lock protection.
- Render outputs are cached by deterministic hash key.

## Reliability and Diagnostics

- Structured render result contains:
  - `stdout`
  - `stderr`
  - `render_ms`
  - `cache_hit`
  - command metadata
- Diagnostics panel shows:
  - Node/npm/Mermaid CLI versions
  - diagram type
  - last error + human-readable explanation
  - cache hit + render timing

## Local-First Data Model

- Theme profiles: `~/.mermaid_studio/themes/*.json`
- Autosave: `~/.mermaid_studio/autosave/last_project.merproj.json`
- Recent projects: `~/.mermaid_studio/recent_projects.json`
- If the home folder is not writable, the app falls back to a local/temp writable folder.
- No cloud dependencies required.

## Implementation Roadmap

1. Stabilization
   - Add integration tests for render workflow and project open/save callbacks.
   - Add golden tests for markdown extraction and project schema migration.

2. Editor Professionalization
   - Replace `st.text_area` with embedded Monaco for Mermaid syntax highlighting.
   - Add symbol palette and diagram-type smart snippets.

3. Rendering Enhancements
   - Add optional local `mmdc` install command wrapper.
   - Add bounded worker thread for render queue metrics.
   - Add preflight syntax lint pass before CLI invocation.

4. Project System
   - Add explicit `New Project` and project metadata panel.
   - Add versioned project schema (`schema_version`) and migration functions.
   - Add per-project local settings file.

5. Desktop Experience
   - Add pywebview native menu actions:
     - Open Project
     - Save Project
     - Export
     - Recent Projects
   - Add window state persistence (size/position).

6. Publication Workflow
   - Add export presets:
     - slide
     - document
     - poster
   - Add one-click transparent PNG and print-ready PDF profiles.
