app/
  app.py                       # thin Streamlit composition + wiring only
  controller/
    app_controller.py          # orchestrates actions; no UI code
    actions.py                 # typed action names/payloads
  state/
    keys.py
    model.py
    session_adapter.py
  diagram/
    analyzer.py
    types.py
    handlers/
  render/
    service.py
    cli_adapter.py
    cache.py
    queue.py
  project/
    schema.py
    store.py
    migrations.py
  export/
    service.py
    bundle.py
    dialogs.py
  templates/
    registry.py
    catalog.json
  diagnostics/
    service.py
    explain.py
  ui/
    editor.py
    sidebar.py
    preview.py
    diagnostics.py