from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from collections import OrderedDict
from dataclasses import dataclass, field
from pathlib import Path

MERMAID_CLI_PACKAGE = "@mermaid-js/mermaid-cli"
MERMAID_CLI_VERSION = os.getenv("MERMAID_CLI_VERSION", "11.12.0")
_CACHE_LIMIT = 32
_RENDER_CACHE: OrderedDict[str, bytes] = OrderedDict()
_RENDER_LOCK = threading.Lock()


@dataclass(frozen=True)
class RenderRequest:
    source: str
    output_format: str
    theme: str
    scale: float
    transparent_background: bool = False
    theme_variables: dict[str, str] | None = None
    timeout_seconds: int = 30


@dataclass
class RenderResult:
    ok: bool
    output_bytes: bytes | None
    output_name: str | None
    render_ms: float
    cache_hit: bool
    stdout: str
    stderr: str
    error: str | None
    command: list[str]


@dataclass
class EnvironmentStatus:
    node_path: str | None
    npm_path: str | None
    npx_path: str | None
    mmdc_path: str | None
    node_version: str | None
    npm_version: str | None
    mermaid_cli_version: str | None
    python_path: str | None
    python_version: str | None
    streamlit_version: str | None
    streamlit_ace_available: bool
    pywebview_available: bool | None
    readiness: str
    summary: str
    remediation: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)
    checks: list[dict[str, str | None]] = field(default_factory=list)


def _find_binary(name: str, fallbacks: tuple[str, ...] = ()) -> str | None:
    found = shutil.which(name)
    if found:
        return found
    for fallback in fallbacks:
        if Path(fallback).exists():
            return fallback
    return None


def _run_version(command: list[str], timeout_seconds: int = 5) -> str | None:
    try:
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=timeout_seconds,
            check=False,
        )
    except Exception:
        return None
    output = (result.stdout or result.stderr or "").strip()
    return output.splitlines()[0].strip() if output else None


def _probe_module_version(module_name: str) -> str | None:
    try:
        module = __import__(module_name)
    except Exception:
        return None
    value = getattr(module, "__version__", None)
    return str(value) if value is not None else "installed"


def _build_check(
    *,
    name: str,
    status: str,
    detail: str,
    remediation: str | None = None,
) -> dict[str, str | None]:
    return {
        "name": name,
        "status": status,
        "detail": detail,
        "remediation": remediation,
    }


def _classify_readiness(checks: list[dict[str, str | None]]) -> tuple[str, str, list[str]]:
    remediation = [c["remediation"] for c in checks if c.get("remediation")]
    unique_remediation = list(dict.fromkeys(str(item) for item in remediation if item))
    statuses = {str(c["status"]) for c in checks}
    if "blocked" in statuses:
        return (
            "blocked",
            "Environment blocked. Install required dependencies before rendering.",
            unique_remediation,
        )
    if "degraded" in statuses:
        return (
            "degraded",
            "Environment degraded. Core rendering may work, but some capabilities are limited.",
            unique_remediation,
        )
    return (
        "ready",
        "Environment ready for local Mermaid rendering.",
        unique_remediation,
    )


def detect_environment(timeout_seconds: int = 6, *, desktop_mode: bool = False) -> EnvironmentStatus:
    node_path = _find_binary("node", ("/opt/homebrew/bin/node", "/usr/local/bin/node"))
    npm_path = _find_binary("npm", ("/opt/homebrew/bin/npm", "/usr/local/bin/npm"))
    npx_path = _find_binary("npx", ("/opt/homebrew/bin/npx", "/usr/local/bin/npx"))
    mmdc_path = _find_binary("mmdc")
    python_path = sys.executable if Path(sys.executable).exists() else None
    python_version = sys.version.split()[0]
    streamlit_version = _probe_module_version("streamlit")
    streamlit_ace_available = importlib.util.find_spec("streamlit_ace") is not None
    pywebview_available = None
    if desktop_mode:
        pywebview_available = importlib.util.find_spec("webview") is not None

    notes: list[str] = []
    checks: list[dict[str, str | None]] = []

    if python_path:
        checks.append(
            _build_check(
                name="python_runtime",
                status="ready",
                detail=f"Python available at {python_path}.",
            )
        )
    else:
        checks.append(
            _build_check(
                name="python_runtime",
                status="blocked",
                detail="Python runtime could not be resolved.",
                remediation="Recreate the virtual environment and launch with the project venv Python.",
            )
        )

    if streamlit_version:
        checks.append(
            _build_check(
                name="streamlit",
                status="ready",
                detail=f"Streamlit detected ({streamlit_version}).",
            )
        )
    else:
        checks.append(
            _build_check(
                name="streamlit",
                status="blocked",
                detail="Streamlit is not importable in this environment.",
                remediation="Install Python dependencies: pip install -r requirements.txt",
            )
        )

    if node_path:
        checks.append(
            _build_check(
                name="node",
                status="ready",
                detail=f"Node detected at {node_path}.",
            )
        )
    else:
        checks.append(
            _build_check(
                name="node",
                status="blocked",
                detail="Node.js is not detected on PATH.",
                remediation="Install Node.js LTS and ensure `node` is available in PATH.",
            )
        )

    if npx_path or mmdc_path:
        checks.append(
            _build_check(
                name="mermaid_runner",
                status="ready",
                detail=f"Runner available via {'mmdc' if mmdc_path else 'npx'}.",
            )
        )
    else:
        checks.append(
            _build_check(
                name="mermaid_runner",
                status="blocked",
                detail="Neither npx nor mmdc is available.",
                remediation="Install npm/npx or globally install Mermaid CLI (`npm i -g @mermaid-js/mermaid-cli`).",
            )
        )

    node_version = _run_version([node_path, "--version"], timeout_seconds) if node_path else None
    npm_version = _run_version([npm_path, "--version"], timeout_seconds) if npm_path else None

    mermaid_cli_version = None
    mmdc_version = None
    npx_version = None
    if mmdc_path:
        mmdc_version = _run_version([mmdc_path, "--version"], timeout_seconds)
        mermaid_cli_version = mmdc_version
    elif npx_path:
        npx_version = _run_version(
            [npx_path, "-y", f"{MERMAID_CLI_PACKAGE}@{MERMAID_CLI_VERSION}", "--version"],
            timeout_seconds,
        )
        mermaid_cli_version = npx_version

    if mermaid_cli_version:
        checks.append(
            _build_check(
                name="mermaid_cli",
                status="ready",
                detail=f"Mermaid CLI resolved ({mermaid_cli_version}).",
            )
        )
    elif npx_path and node_path:
        checks.append(
            _build_check(
                name="mermaid_cli",
                status="degraded",
                detail="Mermaid CLI version probe failed via npx.",
                remediation=(
                    "If offline, run once while online to warm the npx cache: "
                    f"npx -y {MERMAID_CLI_PACKAGE}@{MERMAID_CLI_VERSION} --version"
                ),
            )
        )
    elif mmdc_path and not mmdc_version:
        checks.append(
            _build_check(
                name="mermaid_cli",
                status="degraded",
                detail="mmdc was found but version probe failed.",
                remediation="Reinstall Mermaid CLI (`npm i -g @mermaid-js/mermaid-cli`).",
            )
        )

    if streamlit_ace_available:
        checks.append(
            _build_check(
                name="streamlit_ace",
                status="ready",
                detail="streamlit-ace editor backend is available.",
            )
        )
    else:
        checks.append(
            _build_check(
                name="streamlit_ace",
                status="degraded",
                detail="streamlit-ace is unavailable; text_area fallback will be used.",
                remediation="Install optional ace backend: pip install streamlit-ace",
            )
        )

    if desktop_mode:
        if pywebview_available:
            checks.append(
                _build_check(
                    name="pywebview",
                    status="ready",
                    detail="pywebview is available for desktop mode.",
                )
            )
        else:
            checks.append(
                _build_check(
                    name="pywebview",
                    status="blocked",
                    detail="pywebview is unavailable for desktop mode.",
                    remediation="Install desktop dependency: pip install pywebview",
                )
            )

    readiness, summary, remediation = _classify_readiness(checks)
    for check in checks:
        if check["status"] != "ready":
            notes.append(f"{check['name']}: {check['detail']}")

    return EnvironmentStatus(
        node_path=node_path,
        npm_path=npm_path,
        npx_path=npx_path,
        mmdc_path=mmdc_path,
        node_version=node_version,
        npm_version=npm_version,
        mermaid_cli_version=mermaid_cli_version,
        python_path=python_path,
        python_version=python_version,
        streamlit_version=streamlit_version,
        streamlit_ace_available=streamlit_ace_available,
        pywebview_available=pywebview_available,
        readiness=readiness,
        summary=summary,
        remediation=remediation,
        notes=notes,
        checks=checks,
    )


def build_render_cache_key(request: RenderRequest) -> str:
    payload = json.dumps(
        {
            "source": request.source,
            "format": request.output_format,
            "theme": request.theme,
            "scale": request.scale,
            "transparent_background": request.transparent_background,
            "theme_variables": request.theme_variables or {},
        },
        sort_keys=True,
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _resolve_command_binaries() -> tuple[str | None, str | None]:
    npx_path = _find_binary("npx", ("/opt/homebrew/bin/npx", "/usr/local/bin/npx"))
    mmdc_path = _find_binary("mmdc")
    return npx_path, mmdc_path


def _build_mermaid_config_path(
    tmpdir: str,
    theme: str,
    theme_variables: dict[str, str] | None,
) -> str | None:
    if not theme_variables:
        return None
    config_path = Path(tmpdir) / "mermaid-config.json"
    config = {
        "theme": theme,
        "themeVariables": theme_variables,
    }
    config_path.write_text(json.dumps(config), encoding="utf-8")
    return str(config_path)


def _build_render_command(
    input_path: str,
    output_path: str,
    request: RenderRequest,
    config_path: str | None,
) -> list[str]:
    npx_path, mmdc_path = _resolve_command_binaries()
    mmdc_version = _run_version([mmdc_path, "--version"], timeout_seconds=3) if mmdc_path else None
    if mmdc_path and mmdc_version:
        command = [mmdc_path]
    elif npx_path:
        # Auto-installs pinned Mermaid CLI locally through npx cache when missing.
        command = [npx_path, "-y", f"{MERMAID_CLI_PACKAGE}@{MERMAID_CLI_VERSION}"]
    else:
        raise RuntimeError(
            "Could not find Mermaid CLI runner. Install Node.js/npm and ensure npx is on PATH."
        )

    command.extend(
        [
            "-i",
            input_path,
            "-o",
            output_path,
            "-t",
            request.theme,
            "-s",
            str(request.scale),
        ]
    )
    if request.transparent_background:
        command.extend(["-b", "transparent"])
    if config_path:
        command.extend(["-c", config_path])
    return command


def _cache_get(key: str) -> bytes | None:
    if key not in _RENDER_CACHE:
        return None
    _RENDER_CACHE.move_to_end(key)
    return _RENDER_CACHE[key]


def _cache_put(key: str, output_bytes: bytes) -> None:
    _RENDER_CACHE[key] = output_bytes
    _RENDER_CACHE.move_to_end(key)
    while len(_RENDER_CACHE) > _CACHE_LIMIT:
        _RENDER_CACHE.popitem(last=False)


def render_diagram(request: RenderRequest) -> RenderResult:
    cache_key = build_render_cache_key(request)
    cached = _cache_get(cache_key)
    output_name = f"diagram.{request.output_format}"
    if cached is not None:
        return RenderResult(
            ok=True,
            output_bytes=cached,
            output_name=output_name,
            render_ms=0.0,
            cache_hit=True,
            stdout="",
            stderr="",
            error=None,
            command=[],
        )

    if not _RENDER_LOCK.acquire(blocking=False):
        return RenderResult(
            ok=False,
            output_bytes=None,
            output_name=None,
            render_ms=0.0,
            cache_hit=False,
            stdout="",
            stderr="",
            error="Renderer is busy. Wait for the current render to finish.",
            command=[],
        )

    started = time.perf_counter()
    command: list[str] = []
    try:
        with tempfile.TemporaryDirectory() as tmpdir:
            input_path = Path(tmpdir) / "diagram.mmd"
            output_path = Path(tmpdir) / output_name
            input_path.write_text(request.source, encoding="utf-8")

            config_path = _build_mermaid_config_path(tmpdir, request.theme, request.theme_variables)
            command = _build_render_command(str(input_path), str(output_path), request, config_path)

            try:
                proc = subprocess.run(
                    command,
                    capture_output=True,
                    text=True,
                    timeout=request.timeout_seconds,
                    check=False,
                )
            except subprocess.TimeoutExpired as timeout_error:
                elapsed = (time.perf_counter() - started) * 1000
                return RenderResult(
                    ok=False,
                    output_bytes=None,
                    output_name=None,
                    render_ms=elapsed,
                    cache_hit=False,
                    stdout=timeout_error.stdout or "",
                    stderr=timeout_error.stderr or "",
                    error=f"Render timeout after {request.timeout_seconds}s.",
                    command=command,
                )

            elapsed = (time.perf_counter() - started) * 1000
            if proc.returncode != 0:
                err_text = (proc.stderr or proc.stdout or "").strip()
                return RenderResult(
                    ok=False,
                    output_bytes=None,
                    output_name=None,
                    render_ms=elapsed,
                    cache_hit=False,
                    stdout=proc.stdout or "",
                    stderr=proc.stderr or "",
                    error=err_text or "Mermaid render failed.",
                    command=command,
                )

            rendered_bytes = output_path.read_bytes()
            _cache_put(cache_key, rendered_bytes)
            return RenderResult(
                ok=True,
                output_bytes=rendered_bytes,
                output_name=output_name,
                render_ms=elapsed,
                cache_hit=False,
                stdout=proc.stdout or "",
                stderr=proc.stderr or "",
                error=None,
                command=command,
            )
    finally:
        _RENDER_LOCK.release()


def clear_render_cache() -> None:
    _RENDER_CACHE.clear()


def is_large_diagram(source: str) -> bool:
    return len(source) > 12_000 or source.count("\n") > 350
