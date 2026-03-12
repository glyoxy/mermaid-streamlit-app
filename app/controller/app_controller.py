from __future__ import annotations

from dataclasses import dataclass
import time
from typing import Any

try:
    from ..diagram.analyzer import DiagramAnalyzer
    from ..diagram.types import DiagramAnalysis
    from ..exporter import (
        build_export_bundle_bytes,
        bundle_filename_base,
        export_bundle_targets,
    )
    from ..project_store import (
        apply_project_payload_to_session,
        build_session_project_payload,
        reset_session_for_new_project,
    )
    from ..renderer import RenderRequest, build_render_cache_key, render_diagram
    from ..state.keys import SessionKey as K
except ImportError:
    from diagram.analyzer import DiagramAnalyzer
    from diagram.types import DiagramAnalysis
    from exporter import (
        build_export_bundle_bytes,
        bundle_filename_base,
        export_bundle_targets,
    )
    from project_store import (
        apply_project_payload_to_session,
        build_session_project_payload,
        reset_session_for_new_project,
    )
    from renderer import RenderRequest, build_render_cache_key, render_diagram
    from state.keys import SessionKey as K


@dataclass(frozen=True)
class RenderDecision:
    should_render: bool
    should_rerun: bool
    rerun_after_seconds: float
    needs_fresh_render: bool
    render_key: str
    request: RenderRequest


@dataclass(frozen=True)
class BundleResult:
    ok: bool
    bundle_bytes: bytes | None
    bundle_name: str | None
    error: str | None


class AppController:
    def __init__(self) -> None:
        self.analyzer = DiagramAnalyzer()

    def analyze_entrypoint(self, source: str, domain_mode: str) -> DiagramAnalysis:
        return self.analyzer.analyze(source, domain_mode)

    def project_build_entrypoint(
        self,
        session: dict[str, Any],
        theme_variables: dict[str, str],
    ) -> dict[str, object]:
        return build_session_project_payload(session, theme_variables)

    def project_apply_entrypoint(
        self,
        session: dict[str, Any],
        payload: dict[str, object],
        domain_modes: list[str],
        export_presets: list[str],
        loaded_path: str = "",
    ) -> None:
        apply_project_payload_to_session(
            session,
            payload,
            domain_modes=domain_modes,
            export_presets=export_presets,
            loaded_path=loaded_path,
        )

    def project_new_entrypoint(
        self,
        session: dict[str, Any],
        default_diagram: str,
        default_domain_mode: str,
    ) -> None:
        reset_session_for_new_project(session, default_diagram, default_domain_mode)

    def render_entrypoint(
        self,
        *,
        source: str,
        output_format: str,
        theme: str,
        scale: float,
        transparent_background: bool,
        theme_variables: dict[str, str],
        timeout_seconds: int,
        live_preview: bool,
        manual_render: bool,
        debounce_ms: int,
        last_change_ts: float,
        is_large_diagram: bool,
        rendered_output_exists: bool,
        rendered_key: str | None,
    ) -> RenderDecision:
        request = RenderRequest(
            source=source,
            output_format=output_format,
            theme=theme,
            scale=scale,
            transparent_background=transparent_background,
            theme_variables=theme_variables,
            timeout_seconds=timeout_seconds,
        )
        render_key = build_render_cache_key(request)
        should_render = manual_render
        should_rerun = False
        rerun_after = 0.0

        if live_preview:
            effective_debounce = max(debounce_ms, 1400 if is_large_diagram else debounce_ms)
            elapsed_ms = (time.time() - float(last_change_ts)) * 1000
            if elapsed_ms < effective_debounce:
                should_rerun = True
                rerun_after = min((effective_debounce - elapsed_ms) / 1000, 0.4)
            else:
                should_render = True

        needs_fresh_render = should_render and (
            manual_render
            or not rendered_output_exists
            or rendered_key != render_key
        )

        return RenderDecision(
            should_render=should_render,
            should_rerun=should_rerun,
            rerun_after_seconds=rerun_after,
            needs_fresh_render=needs_fresh_render,
            render_key=render_key,
            request=request,
        )

    def run_render(self, request: RenderRequest):
        return render_diagram(request)

    def export_bundle_entrypoint(
        self,
        *,
        session: dict[str, Any],
        theme_variables: dict[str, str],
    ) -> BundleResult:
        payload = self.project_build_entrypoint(session, theme_variables)
        target_specs = export_bundle_targets(
            export_preset=str(session.get(K.EXPORT_PRESET, "Custom")),
            current_output_format=str(session.get(K.OUTPUT_FORMAT, "svg")),
            current_scale=float(session.get(K.RENDER_SCALE, 3.0)),
            transparent_background=bool(session.get(K.TRANSPARENT_BACKGROUND, False)),
        )

        rendered_assets: dict[str, bytes] = {}
        for spec in target_specs:
            output_format = str(spec["output_format"])
            scale = float(spec["scale"])
            transparent_background = bool(spec["transparent_background"])
            asset_name = str(spec["name"])

            use_current_output = (
                session.get(K.RENDERED_OUTPUT_BYTES) is not None
                and output_format == session.get(K.OUTPUT_FORMAT)
                and abs(scale - float(session.get(K.RENDER_SCALE, 3.0))) < 0.001
                and transparent_background == bool(session.get(K.TRANSPARENT_BACKGROUND, False))
            )
            if use_current_output:
                rendered_assets[asset_name] = session[K.RENDERED_OUTPUT_BYTES]
                continue

            request = RenderRequest(
                source=str(session.get(K.DIAGRAM_INPUT, "")),
                output_format=output_format,
                theme=str(session.get(K.THEME, "default")),
                scale=scale,
                transparent_background=transparent_background,
                theme_variables=theme_variables,
                timeout_seconds=60,
            )
            result = self.run_render(request)
            if not result.ok or not result.output_bytes:
                return BundleResult(
                    ok=False,
                    bundle_bytes=None,
                    bundle_name=None,
                    error=result.error or f"Failed to render bundle asset: {asset_name}",
                )
            rendered_assets[asset_name] = result.output_bytes

        bundle_bytes = build_export_bundle_bytes(
            project_payload=payload,
            rendered_assets=rendered_assets,
            export_preset=str(session.get(K.EXPORT_PRESET, "Custom")),
        )
        bundle_name = (
            f"{bundle_filename_base(str(session.get(K.PROJECT_NAME, 'diagram')), str(session.get(K.DOMAIN_MODE, 'General Mermaid')), str(session.get(K.EXPORT_PRESET, 'Custom')))}.zip"
        )
        return BundleResult(
            ok=True,
            bundle_bytes=bundle_bytes,
            bundle_name=bundle_name,
            error=None,
        )
