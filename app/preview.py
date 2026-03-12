from __future__ import annotations

import base64

import streamlit as st
import streamlit.components.v1 as components


def _build_interactive_viewer_html(data_url: str, initial_scale: float, fit_to_width: bool) -> str:
    fit_on_load = "true" if fit_to_width else "false"
    return f"""
    <div id="viewerRoot" style="height:740px; display:flex; flex-direction:column; border:1px solid #d9d9e3; border-radius:8px; background:#f7f7fb;">
      <div style="display:flex; align-items:center; gap:8px; padding:10px 12px; border-bottom:1px solid #e6e6ef; background:#ffffff;">
        <button id="zoomOut" style="padding:6px 12px;">-</button>
        <button id="zoomIn" style="padding:6px 12px;">+</button>
        <button id="centerView" style="padding:6px 12px;">Center</button>
        <button id="resetView" style="padding:6px 12px;">Reset</button>
        <button id="fitView" style="padding:6px 12px;">Fit</button>
        <button id="fullscreenView" style="padding:6px 12px;">Fullscreen</button>
        <span id="zoomLabel" style="margin-left:6px; font-family: sans-serif; color:#374151;"></span>
        <span style="margin-left:auto; font-family: sans-serif; color:#6b7280;">Wheel zoom, drag pan, Ctrl/Cmd +/-/0/C</span>
      </div>
      <div id="viewer" tabindex="0" style="position:relative; flex:1; overflow:hidden; cursor:grab; background:#f7f7fb; outline:none;">
        <img id="diagram" src="{data_url}" style="position:absolute; left:0; top:0; transform-origin:0 0; user-select:none; -webkit-user-drag:none;" />
      </div>
    </div>
    <script>
      (() => {{
        const viewer = document.getElementById('viewer');
        const diagram = document.getElementById('diagram');
        const zoomOut = document.getElementById('zoomOut');
        const zoomIn = document.getElementById('zoomIn');
        const centerView = document.getElementById('centerView');
        const resetView = document.getElementById('resetView');
        const fitView = document.getElementById('fitView');
        const fullscreenView = document.getElementById('fullscreenView');
        const viewerRoot = document.getElementById('viewerRoot');
        const zoomLabel = document.getElementById('zoomLabel');
        const minScale = 0.05;
        const maxScale = 12;
        const fitOnLoad = {fit_on_load};

        let scale = {initial_scale:.3f};
        let offsetX = 20;
        let offsetY = 20;
        let dragging = false;
        let dragStartX = 0;
        let dragStartY = 0;
        let baseOffsetX = 0;
        let baseOffsetY = 0;

        const clampScale = (value) => Math.max(minScale, Math.min(maxScale, value));
        const setCursor = () => {{
          viewer.style.cursor = dragging ? 'grabbing' : 'grab';
        }};

        const applyView = () => {{
          diagram.style.transform = `translate(${{offsetX}}px, ${{offsetY}}px) scale(${{scale}})`;
          zoomLabel.textContent = `${{Math.round(scale * 100)}}%`;
        }};

        const fitToViewport = () => {{
          const naturalWidth = diagram.naturalWidth || 1;
          const naturalHeight = diagram.naturalHeight || 1;
          const vw = Math.max(1, viewer.clientWidth - 24);
          const vh = Math.max(1, viewer.clientHeight - 24);
          const fitScale = Math.min(vw / naturalWidth, vh / naturalHeight);
          scale = clampScale(fitScale);
          offsetX = Math.max(8, (viewer.clientWidth - naturalWidth * scale) / 2);
          offsetY = Math.max(8, (viewer.clientHeight - naturalHeight * scale) / 2);
          applyView();
        }};

        const centerAtCurrentScale = () => {{
          const naturalWidth = diagram.naturalWidth || 1;
          const naturalHeight = diagram.naturalHeight || 1;
          offsetX = Math.max(8, (viewer.clientWidth - naturalWidth * scale) / 2);
          offsetY = Math.max(8, (viewer.clientHeight - naturalHeight * scale) / 2);
          applyView();
        }};

        const resetToInitial = () => {{
          scale = clampScale({initial_scale:.3f});
          centerAtCurrentScale();
        }};

        const zoomAroundPoint = (nextScale, px, py) => {{
          const clamped = clampScale(nextScale);
          const worldX = (px - offsetX) / scale;
          const worldY = (py - offsetY) / scale;
          scale = clamped;
          offsetX = px - worldX * scale;
          offsetY = py - worldY * scale;
          applyView();
        }};

        diagram.addEventListener('load', () => {{
          if (fitOnLoad) {{
            fitToViewport();
          }} else {{
            resetToInitial();
          }}
        }});

        zoomIn.addEventListener('click', () => {{
          zoomAroundPoint(scale * 1.2, viewer.clientWidth / 2, viewer.clientHeight / 2);
        }});
        zoomOut.addEventListener('click', () => {{
          zoomAroundPoint(scale / 1.2, viewer.clientWidth / 2, viewer.clientHeight / 2);
        }});
        centerView.addEventListener('click', centerAtCurrentScale);
        resetView.addEventListener('click', resetToInitial);
        fitView.addEventListener('click', fitToViewport);
        fullscreenView.addEventListener('click', () => {{
          if (document.fullscreenElement) {{
            document.exitFullscreen();
            return;
          }}
          if (viewerRoot && viewerRoot.requestFullscreen) {{
            viewerRoot.requestFullscreen().catch(() => {{}});
          }}
        }});

        viewer.addEventListener('wheel', (event) => {{
          event.preventDefault();
          const rect = viewer.getBoundingClientRect();
          const px = event.clientX - rect.left;
          const py = event.clientY - rect.top;
          const factor = event.deltaY < 0 ? 1.1 : 1 / 1.1;
          zoomAroundPoint(scale * factor, px, py);
        }}, {{ passive: false }});

        viewer.addEventListener('mousedown', (event) => {{
          viewer.focus();
          dragging = true;
          dragStartX = event.clientX;
          dragStartY = event.clientY;
          baseOffsetX = offsetX;
          baseOffsetY = offsetY;
          setCursor();
        }});

        window.addEventListener('mousemove', (event) => {{
          if (!dragging) return;
          offsetX = baseOffsetX + (event.clientX - dragStartX);
          offsetY = baseOffsetY + (event.clientY - dragStartY);
          applyView();
        }});

        window.addEventListener('mouseup', () => {{
          dragging = false;
          setCursor();
        }});

        viewer.addEventListener('dblclick', () => {{
          window.open(diagram.src, '_blank');
        }});

        document.addEventListener('keydown', (event) => {{
          const withModifier = event.ctrlKey || event.metaKey;
          if (!withModifier) return;

          const activeEl = document.activeElement;
          const activeTag = (activeEl?.tagName || '').toLowerCase();
          const isTypingField =
            activeTag === 'input' ||
            activeTag === 'textarea' ||
            activeTag === 'select' ||
            activeEl?.isContentEditable;
          if (isTypingField) return;

          const isPlus = event.key === '+' || event.key === '=' || event.code === 'Equal';
          const isMinus = event.key === '-' || event.key === '_' || event.code === 'Minus';
          const isReset = event.key === '0' || event.code === 'Digit0';
          const isCenter = event.key.toLowerCase() === 'c';

          if (isPlus) {{
            event.preventDefault();
            zoomAroundPoint(scale * 1.2, viewer.clientWidth / 2, viewer.clientHeight / 2);
            return;
          }}
          if (isMinus) {{
            event.preventDefault();
            zoomAroundPoint(scale / 1.2, viewer.clientWidth / 2, viewer.clientHeight / 2);
            return;
          }}
          if (isReset) {{
            event.preventDefault();
            resetToInitial();
            return;
          }}
          if (isCenter) {{
            event.preventDefault();
            centerAtCurrentScale();
          }}
        }});
      }})();
    </script>
    """


def render_preview(output_bytes: bytes, output_format: str, zoom_percent: int, fit_to_width: bool) -> None:
    mime = "image/svg+xml" if output_format == "svg" else "image/png"
    encoded = base64.b64encode(output_bytes).decode("ascii")
    data_url = f"data:{mime};base64,{encoded}"
    html = _build_interactive_viewer_html(data_url=data_url, initial_scale=zoom_percent / 100, fit_to_width=fit_to_width)
    components.html(html, height=760, scrolling=False)
    st.caption("Use +/- or mouse wheel to zoom. Ctrl/Cmd +/-/0/C shortcuts supported. Drag to pan.")
