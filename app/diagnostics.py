from __future__ import annotations

from dataclasses import asdict, dataclass

try:
    from .renderer import EnvironmentStatus, RenderResult
except ImportError:
    from renderer import EnvironmentStatus, RenderResult


@dataclass
class DiagnosticSnapshot:
    diagram_type: str
    environment_readiness: str
    environment_summary: str
    node_version: str | None
    npm_version: str | None
    mermaid_cli_version: str | None
    streamlit_version: str | None
    streamlit_ace_available: bool
    render_ms: float | None
    render_cache_hit: bool
    last_error: str | None
    error_explanation: str | None
    remediation: list[str]
    checks: list[dict[str, str | None]]
    notes: list[str]


def explain_error(error_text: str | None) -> str | None:
    if not error_text:
        return None
    lower = error_text.lower()
    if "no such file or directory" in lower and "npx" in lower:
        return "npx is not available in PATH. Install Node.js/npm and relaunch the app."
    if "could not find mermaid cli runner" in lower:
        return "Mermaid CLI runner is unavailable. Install Node.js/npm and ensure npx or mmdc is on PATH."
    if "node.js is not detected" in lower:
        return "Node.js is missing. Install Node.js LTS and relaunch."
    if "renderer is busy" in lower:
        return "A previous render is still running. Wait and retry."
    if "render timeout" in lower or "timed out" in lower:
        return "Rendering timed out. Try manual render mode, reduce diagram size, or increase timeout."
    if "parse error" in lower or "lexical error" in lower:
        return "Mermaid syntax error. Check the diagnostics stderr output and verify diagram syntax."
    if "unexpected token" in lower:
        return "Mermaid parser hit invalid syntax near the reported token."
    return "Review stderr output below for exact Mermaid CLI failure details."


def build_snapshot(
    diagram_type: str,
    environment: EnvironmentStatus,
    render_result: RenderResult | None,
) -> DiagnosticSnapshot:
    last_error = render_result.error if render_result else None
    render_ms = render_result.render_ms if render_result else None
    render_cache_hit = render_result.cache_hit if render_result else False
    return DiagnosticSnapshot(
        diagram_type=diagram_type,
        environment_readiness=environment.readiness,
        environment_summary=environment.summary,
        node_version=environment.node_version,
        npm_version=environment.npm_version,
        mermaid_cli_version=environment.mermaid_cli_version,
        streamlit_version=environment.streamlit_version,
        streamlit_ace_available=environment.streamlit_ace_available,
        render_ms=render_ms,
        render_cache_hit=render_cache_hit,
        last_error=last_error,
        error_explanation=explain_error(last_error),
        remediation=environment.remediation,
        checks=environment.checks,
        notes=environment.notes,
    )


def snapshot_to_rows(snapshot: DiagnosticSnapshot) -> dict[str, object]:
    return asdict(snapshot)
