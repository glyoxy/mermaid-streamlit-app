# Mermaid Diagram Studio

Local-first Mermaid desktop studio built with Python + Streamlit + Mermaid CLI.

## Prerequisites

- Node.js and npm
- Python 3.10+

## Setup

```bash
cd /Users/jc/Developer/mermaid-streamlit-app
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Run

```bash
cd /Users/jc/Developer/mermaid-streamlit-app
source .venv/bin/activate
python desktop_launcher.py
```

Or double-click:

- [`/Users/jc/Developer/mermaid-streamlit-app/Mermaid Diagram Renderer.app`](/Users/jc/Developer/mermaid-streamlit-app/Mermaid Diagram Renderer.app)
- [`/Users/jc/Developer/mermaid-streamlit-app/run_gui.command`](/Users/jc/Developer/mermaid-streamlit-app/run_gui.command)

The app opens in a native desktop window and lets you:

- Switch domain modes (General, Clinical, Lab, AI, PKM, Governance, Timeline)
- Load JSON-backed domain templates for real-world workflows
- Generate diagrams from guided forms (Clinical, AI, Governance)
- Load presets and snippets for fast diagram authoring
- Import Mermaid/Markdown source files directly into the editor
- Use contextual syntax tips by detected diagram type
- Get pre-render validation warnings and domain quality hints
- Render with timeout + queue protection + cache
- Export SVG, PNG, PDF, and high-resolution PNG
- Build one-click export bundles with render outputs, source, and project metadata
- Save/load project files with autosave and recent projects
- Manage custom theme variable profiles locally
- Inspect diagnostics (Node, Mermaid CLI, render time, errors)
- Use resilient local storage fallback when home directory writes are blocked

## Dev Entry Point

```bash
cd /Users/jc/Developer/mermaid-streamlit-app
source .venv/bin/activate
streamlit run app/app.py
```

## Tests

```bash
cd /Users/jc/Developer/mermaid-streamlit-app
source .venv/bin/activate
python -m unittest discover -s tests -v
```

## Architecture Doc

- [`/Users/jc/Developer/mermaid-streamlit-app/docs/ARCHITECTURE.md`](/Users/jc/Developer/mermaid-streamlit-app/docs/ARCHITECTURE.md)
