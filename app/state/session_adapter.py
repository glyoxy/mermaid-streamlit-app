from __future__ import annotations

from collections.abc import MutableMapping
from dataclasses import asdict
from typing import Any

from .keys import SessionKey as K
from .model import AppState


class SessionAdapter:
    def __init__(self, session: MutableMapping[str, Any]) -> None:
        self._session = session

    @property
    def raw(self) -> MutableMapping[str, Any]:
        return self._session

    def get(self, key: str, default: Any = None) -> Any:
        return self._session.get(key, default)

    def set(self, key: str, value: Any) -> None:
        self._session[key] = value

    def update(self, payload: dict[str, Any]) -> None:
        for key, value in payload.items():
            self._session[key] = value

    def to_app_state(self) -> AppState:
        state = AppState()
        state.document.source = str(self.get(K.DIAGRAM_INPUT, ""))
        state.document.diagram_type = str(self.get(K.DIAGRAM_TYPE, "unknown"))
        state.project.name = str(self.get(K.PROJECT_NAME, "untitled-diagram"))
        state.project.notes = str(self.get(K.PROJECT_NOTES, ""))
        state.project.domain_mode = str(self.get(K.DOMAIN_MODE, "General Mermaid"))
        state.project.selected_template_id = str(self.get(K.SELECTED_TEMPLATE_ID, ""))
        state.project.created = str(self.get(K.PROJECT_CREATED, ""))
        state.project.modified = str(self.get(K.PROJECT_MODIFIED, ""))
        state.project.output_format = str(self.get(K.OUTPUT_FORMAT, "svg"))
        state.project.export_preset = str(self.get(K.EXPORT_PRESET, "Custom"))
        state.project.theme = str(self.get(K.THEME, "default"))
        state.project.render_scale = float(self.get(K.RENDER_SCALE, 3.0))
        state.project.transparent_background = bool(self.get(K.TRANSPARENT_BACKGROUND, False))
        state.project.theme_variables_text = str(self.get(K.THEME_VARIABLES_TEXT, "{}"))
        state.project.last_loaded_project_path = str(self.get(K.LAST_LOADED_PROJECT_PATH, ""))

        state.render.rendered_output_bytes = self.get(K.RENDERED_OUTPUT_BYTES)
        state.render.rendered_output_name = self.get(K.RENDERED_OUTPUT_NAME)
        state.render.rendered_key = self.get(K.RENDERED_KEY)
        state.render.status = str(self.get(K.RENDER_STATUS, "idle"))
        state.render.queue_state = dict(self.get(K.RENDER_QUEUE_STATE, {}))
        state.render.error = self.get(K.RENDER_ERROR)
        state.render.stdout = str(self.get(K.RENDER_STDOUT, ""))
        state.render.stderr = str(self.get(K.RENDER_STDERR, ""))
        state.render.render_ms = self.get(K.RENDER_MS)
        state.render.cache_hit = bool(self.get(K.RENDER_CACHE_HIT, False))
        state.render.highres_png_bytes = self.get(K.HIGHRES_PNG_BYTES)
        state.render.export_bundle_bytes = self.get(K.EXPORT_BUNDLE_BYTES)
        state.render.export_bundle_name = self.get(K.EXPORT_BUNDLE_NAME)

        state.ui.preview_zoom = int(self.get(K.PREVIEW_ZOOM, 100))
        state.ui.fit_to_width = bool(self.get(K.FIT_TO_WIDTH, False))
        state.ui.editor_backend = str(self.get(K.EDITOR_BACKEND, "text_area"))
        state.ui.ace_available = bool(self.get(K.ACE_AVAILABLE, False))
        state.ui.editor_revision = int(self.get(K.EDITOR_REVISION, 0))
        state.ui.live_preview = bool(self.get(K.LIVE_PREVIEW, True))
        state.ui.debounce_ms = int(self.get(K.DEBOUNCE_MS, 600))
        state.ui.close_requested = bool(self.get(K.CLOSE_REQUESTED, False))
        state.ui.render_notice = self.get(K.RENDER_NOTICE)
        state.ui.auto_open_preview = bool(self.get(K.AUTO_OPEN_PREVIEW, False))
        state.ui.last_preview_opened_key = self.get(K.LAST_PREVIEW_OPENED_KEY)
        state.ui.is_large_diagram = bool(self.get(K.IS_LARGE_DIAGRAM, False))

        state.history.history = list(self.get(K.HISTORY, []))
        state.history.history_index = int(self.get(K.HISTORY_INDEX, 0))
        state.history.last_change_ts = float(self.get(K.LAST_CHANGE_TS, 0.0))
        state.history.last_autosave_hash = str(self.get(K.LAST_AUTOSAVE_HASH, ""))
        state.history.last_autosave_ts = float(self.get(K.LAST_AUTOSAVE_TS, 0.0))

        state.diagnostics.environment_status = self.get(K.ENVIRONMENT_STATUS)
        return state

    def apply_app_state(self, state: AppState) -> None:
        flat = asdict(state)
        self.update(
            {
                K.DIAGRAM_INPUT: flat["document"]["source"],
                K.DIAGRAM_TYPE: flat["document"]["diagram_type"],
                K.PROJECT_NAME: flat["project"]["name"],
                K.PROJECT_NOTES: flat["project"]["notes"],
                K.DOMAIN_MODE: flat["project"]["domain_mode"],
                K.SELECTED_TEMPLATE_ID: flat["project"]["selected_template_id"],
                K.PROJECT_CREATED: flat["project"]["created"],
                K.PROJECT_MODIFIED: flat["project"]["modified"],
                K.OUTPUT_FORMAT: flat["project"]["output_format"],
                K.EXPORT_PRESET: flat["project"]["export_preset"],
                K.THEME: flat["project"]["theme"],
                K.RENDER_SCALE: flat["project"]["render_scale"],
                K.TRANSPARENT_BACKGROUND: flat["project"]["transparent_background"],
                K.THEME_VARIABLES_TEXT: flat["project"]["theme_variables_text"],
                K.LAST_LOADED_PROJECT_PATH: flat["project"]["last_loaded_project_path"],
                K.RENDERED_OUTPUT_BYTES: flat["render"]["rendered_output_bytes"],
                K.RENDERED_OUTPUT_NAME: flat["render"]["rendered_output_name"],
                K.RENDERED_KEY: flat["render"]["rendered_key"],
                K.RENDER_STATUS: flat["render"]["status"],
                K.RENDER_QUEUE_STATE: flat["render"]["queue_state"],
                K.RENDER_ERROR: flat["render"]["error"],
                K.RENDER_STDOUT: flat["render"]["stdout"],
                K.RENDER_STDERR: flat["render"]["stderr"],
                K.RENDER_MS: flat["render"]["render_ms"],
                K.RENDER_CACHE_HIT: flat["render"]["cache_hit"],
                K.HIGHRES_PNG_BYTES: flat["render"]["highres_png_bytes"],
                K.EXPORT_BUNDLE_BYTES: flat["render"]["export_bundle_bytes"],
                K.EXPORT_BUNDLE_NAME: flat["render"]["export_bundle_name"],
                K.PREVIEW_ZOOM: flat["ui"]["preview_zoom"],
                K.FIT_TO_WIDTH: flat["ui"]["fit_to_width"],
                K.EDITOR_BACKEND: flat["ui"]["editor_backend"],
                K.ACE_AVAILABLE: flat["ui"]["ace_available"],
                K.EDITOR_REVISION: flat["ui"]["editor_revision"],
                K.LIVE_PREVIEW: flat["ui"]["live_preview"],
                K.DEBOUNCE_MS: flat["ui"]["debounce_ms"],
                K.CLOSE_REQUESTED: flat["ui"]["close_requested"],
                K.RENDER_NOTICE: flat["ui"]["render_notice"],
                K.AUTO_OPEN_PREVIEW: flat["ui"]["auto_open_preview"],
                K.LAST_PREVIEW_OPENED_KEY: flat["ui"]["last_preview_opened_key"],
                K.IS_LARGE_DIAGRAM: flat["ui"]["is_large_diagram"],
                K.HISTORY: flat["history"]["history"],
                K.HISTORY_INDEX: flat["history"]["history_index"],
                K.LAST_CHANGE_TS: flat["history"]["last_change_ts"],
                K.LAST_AUTOSAVE_HASH: flat["history"]["last_autosave_hash"],
                K.LAST_AUTOSAVE_TS: flat["history"]["last_autosave_ts"],
                K.ENVIRONMENT_STATUS: flat["diagnostics"]["environment_status"],
            }
        )
