#!/bin/zsh
cd /Users/jc/Developer/mermaid-streamlit-app
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
source .venv/bin/activate
python desktop_launcher.py >> /tmp/mermaid_streamlit_desktop.log 2>&1
