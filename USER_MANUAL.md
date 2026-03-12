# Mermaid Diagram Studio Manual

## Overview

Mermaid Diagram Studio is a local-first desktop app for editing and rendering Mermaid diagrams.

It supports:

- Mermaid code editing with undo/redo history
- Domain modes (General, Clinical, Laboratory, AI, PKM, Governance, Timeline)
- Domain template library and guided generation forms
- Source import from `.mmd`, `.mermaid`, `.txt`, `.md`, `.markdown`
- Presets and snippet library
- Live preview with debounce
- Interactive preview with pan, zoom, fit, center, reset, fullscreen
- SVG / PNG / PDF export plus high-resolution PNG
- one-click export bundles containing rendered outputs, source, and project JSON
- Save/open project files (`.merproj.json`)
- Autosave and recent projects
- Theme variables and reusable theme profiles
- Environment and render diagnostics

No cloud services are required.

## Location

Project folder:

`/Users/jc/Developer/mermaid-streamlit-app`

Key files:

- [`/Users/jc/Developer/mermaid-streamlit-app/app/app.py`](/Users/jc/Developer/mermaid-streamlit-app/app/app.py)
- [`/Users/jc/Developer/mermaid-streamlit-app/desktop_launcher.py`](/Users/jc/Developer/mermaid-streamlit-app/desktop_launcher.py)
- [`/Users/jc/Developer/mermaid-streamlit-app/run_gui.command`](/Users/jc/Developer/mermaid-streamlit-app/run_gui.command)

## Requirements

- Python 3.10+
- Node.js + npm (for Mermaid CLI)
- Local virtual environment at `.venv`

## Launch

Desktop window:

```bash
cd /Users/jc/Developer/mermaid-streamlit-app
source .venv/bin/activate
python desktop_launcher.py
```

Alternative:

- Double-click [`/Users/jc/Developer/mermaid-streamlit-app/run_gui.command`](/Users/jc/Developer/mermaid-streamlit-app/run_gui.command)

## Main Workflow

1. Enter Mermaid source in the left editor, or import from file.
2. Optionally load a preset or insert snippets.
3. Optionally choose a domain template or use guided generation forms.
4. Set output format, theme, scale, and preview options.
5. Render manually or use live preview.
6. Inspect the output in-app or open in macOS Preview.
7. Download output or save a project file.

## Editor and Templates

- `Mermaid source`: main editor.
- `Snippet library`: inserts reusable Mermaid fragments.
- `Syntax helper`: contextual tips based on detected diagram type.
- `Preset`: load starter diagrams for flowchart, sequence, class, state, gantt, pie, ER, journey.

## Importing Source Files

Use `Upload Mermaid / Markdown source` then click `Load Uploaded Code`.

You can also click `Open Source (native)` to use the desktop file dialog for `.md`, `.mmd`, `.mermaid`, `.txt`, and `.markdown`.

Note: `Open project file` is only for saved project JSON files (`.merproj.json` / `.json`), not Markdown source files.

For Markdown files, fenced Mermaid blocks are auto-extracted:

````md
```mermaid
flowchart TD
  A --> B
```
````

## Render Controls

- `Output format`: `svg`, `png`, or `pdf`
- `Theme`: built-in Mermaid theme
- `Render scale`: output resolution (especially for PNG/PDF)
- `Transparent background`: useful for overlays/slides
- `Live preview`: auto-render while editing
- `Debounce (ms)`: delay before auto-render

Large diagrams are detected and preview rendering is throttled automatically for stability.

## Preview Controls

In the rendered preview panel:

- `+` / `-` zoom buttons
- `Center`, `Reset`, `Fit`, `Fullscreen`
- Mouse wheel zoom
- Drag to pan
- Double-click to open output in a separate window/tab

Keyboard shortcuts:

- `Ctrl/Cmd +` zoom in
- `Ctrl/Cmd -` zoom out
- `Ctrl/Cmd 0` reset zoom
- `Ctrl/Cmd C` center diagram

## Export

After rendering, use:

- `Download SVG/PNG/PDF`
- `Generate High-Res PNG`
- `Build Export Bundle`
- `Open in Preview`
- `Download High-Res PNG` (after generation)
- `Download .mmd`
- `Download .md`

Filenames are derived from `Project name` and sanitized automatically.

## Project System

Project files store source and render settings:

- name
- mermaid source
- theme
- scale
- output format
- timestamps
- theme variables
- transparent background flag

Available actions:

- `Download Project (.merproj.json)`
- `Open project file` upload
- `Open Project (native)` / `Save Project (native)` file dialogs
- `Recent projects`
- automatic autosave

## Theme Profiles

Use `Theme variables JSON` for Mermaid themeVariables, then:

- `Save Theme Profile`
- `Load Theme Profile`

Example:

```json
{
  "primaryColor": "#0f766e",
  "fontFamily": "Helvetica"
}
```

## Diagnostics

The diagnostics panel shows:

- diagram type
- Node version
- Mermaid CLI version
- render time
- cache-hit status
- last error and explanation
- CLI stdout/stderr logs

Use this panel for troubleshooting syntax and environment issues.

## Local Data Storage

Studio data is stored locally under `.mermaid_studio`:

- autosave
- recent projects
- theme profiles

Default location is your home directory. If not writable, the app falls back to a writable local/temp directory.

## Close App

Use `Close App` to terminate the local Streamlit process and close desktop mode.
