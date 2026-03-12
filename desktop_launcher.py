import atexit
import socket
import subprocess
import threading
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path

try:
    import webview
    WEBVIEW_IMPORT_ERROR = None
except Exception as exc:  # pragma: no cover - exercised in desktop preflight tests via monkeypatch
    webview = None
    WEBVIEW_IMPORT_ERROR = exc

try:
    from app.renderer import detect_environment
except Exception:
    detect_environment = None  # type: ignore[assignment]


APP_DIR = Path(__file__).resolve().parent
PYTHON_BIN = APP_DIR / ".venv" / "bin" / "python"
STREAMLIT_APP = APP_DIR / "app" / "app.py"
WINDOW_TITLE = "Mermaid Diagram Studio"
WINDOW_SIZE = (1440, 980)
LAUNCH_LOG = Path("/tmp/mermaid_streamlit_desktop.log")

streamlit_process: subprocess.Popen[str] | None = None
streamlit_log_handle = None
main_window = None


@dataclass(frozen=True)
class DesktopPreflight:
    readiness: str
    summary: str
    remediation: list[str]


def _find_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def _cleanup_process() -> None:
    global streamlit_process
    global streamlit_log_handle
    if streamlit_process is None or streamlit_process.poll() is not None:
        if streamlit_log_handle is not None:
            streamlit_log_handle.close()
            streamlit_log_handle = None
        return

    streamlit_process.terminate()
    try:
        streamlit_process.wait(timeout=5)
    except subprocess.TimeoutExpired:
        streamlit_process.kill()
        streamlit_process.wait(timeout=5)
    if streamlit_log_handle is not None:
        streamlit_log_handle.close()
        streamlit_log_handle = None


def _tail_launch_log(max_lines: int = 40) -> str:
    if not LAUNCH_LOG.exists():
        return "(launch log not found)"
    lines = LAUNCH_LOG.read_text(encoding="utf-8", errors="replace").splitlines()
    return "\n".join(lines[-max_lines:]) if lines else "(launch log empty)"


def _probe_python_runtime() -> tuple[bool, str]:
    try:
        result = subprocess.run(
            [str(PYTHON_BIN), "-c", "import streamlit; import app; print('ok')"],
            capture_output=True,
            text=True,
            timeout=8,
            check=False,
            cwd=APP_DIR,
        )
    except Exception as exc:
        return False, f"Python probe failed: {exc}"
    if result.returncode != 0:
        output = (result.stderr or result.stdout or "").strip()
        return False, output or "Python runtime probe returned non-zero exit status."
    return True, "Python runtime probe succeeded."


def _run_desktop_preflight() -> DesktopPreflight:
    remediation: list[str] = []
    checks: list[str] = []
    blocked = False

    if not PYTHON_BIN.exists():
        blocked = True
        checks.append(f"Missing venv Python: {PYTHON_BIN}")
        remediation.append("Create/repair virtualenv: python3 -m venv .venv && pip install -r requirements.txt")
    else:
        checks.append(f"Python executable found: {PYTHON_BIN}")

    if not STREAMLIT_APP.exists():
        blocked = True
        checks.append(f"Missing Streamlit entrypoint: {STREAMLIT_APP}")
        remediation.append("Ensure the project files are intact and launch from the repository root.")
    else:
        checks.append(f"Streamlit entrypoint found: {STREAMLIT_APP}")

    runtime_ok, runtime_note = _probe_python_runtime() if PYTHON_BIN.exists() else (False, "")
    if runtime_ok:
        checks.append(runtime_note)
    else:
        blocked = True
        checks.append(runtime_note)
        remediation.append("Activate venv and reinstall dependencies: pip install -r requirements.txt")

    if webview is None:
        blocked = True
        checks.append(f"pywebview import failed: {WEBVIEW_IMPORT_ERROR}")
        remediation.append("Install desktop dependency: pip install pywebview")
    else:
        checks.append("pywebview import succeeded.")

    if detect_environment is not None:
        env = detect_environment(timeout_seconds=4, desktop_mode=True)
        checks.append(f"Environment status: {env.readiness} ({env.summary})")
        remediation.extend(env.remediation)
        if env.readiness == "blocked":
            blocked = True

    readiness = "blocked" if blocked else "ready"
    summary = "Desktop preflight blocked." if blocked else "Desktop preflight ready."
    LAUNCH_LOG.parent.mkdir(parents=True, exist_ok=True)
    with LAUNCH_LOG.open("a", encoding="utf-8") as handle:
        handle.write(f"\n[{time.strftime('%Y-%m-%d %H:%M:%S')}] Desktop preflight: {readiness}\n")
        for line in checks:
            handle.write(f"- {line}\n")
    unique_remediation = list(dict.fromkeys(item for item in remediation if item))
    return DesktopPreflight(readiness=readiness, summary=summary, remediation=unique_remediation)


def _start_streamlit(port: int) -> subprocess.Popen[str]:
    global streamlit_log_handle
    LAUNCH_LOG.parent.mkdir(parents=True, exist_ok=True)
    streamlit_log_handle = LAUNCH_LOG.open("a", encoding="utf-8")
    streamlit_log_handle.write(f"\n[{time.strftime('%Y-%m-%d %H:%M:%S')}] Starting Streamlit on port {port}\n")
    streamlit_log_handle.flush()
    cmd = [
        str(PYTHON_BIN),
        "-m",
        "streamlit",
        "run",
        str(STREAMLIT_APP),
        "--server.headless",
        "true",
        "--server.address",
        "127.0.0.1",
        "--server.port",
        str(port),
        "--browser.gatherUsageStats",
        "false",
    ]
    return subprocess.Popen(
        cmd,
        cwd=APP_DIR,
        stdout=streamlit_log_handle,
        stderr=streamlit_log_handle,
        text=True,
    )


def _wait_for_server(url: str, timeout_seconds: float = 30.0) -> None:
    deadline = time.time() + timeout_seconds
    while time.time() < deadline:
        if streamlit_process is not None and streamlit_process.poll() is not None:
            raise RuntimeError(
                "Streamlit exited before the desktop window could open.\n"
                f"Log tail:\n{_tail_launch_log()}"
            )
        try:
            with urllib.request.urlopen(url, timeout=1.5) as response:
                if response.status == 200:
                    return
        except (urllib.error.URLError, TimeoutError):
            time.sleep(0.25)
    raise RuntimeError(
        "Timed out waiting for the local Streamlit server.\n"
        f"Log tail:\n{_tail_launch_log()}"
    )


def _watch_streamlit() -> None:
    global main_window
    while streamlit_process is not None and streamlit_process.poll() is None:
        time.sleep(0.5)

    if main_window is not None:
        try:
            main_window.destroy()
        except Exception:
            pass


def main() -> None:
    global main_window
    global streamlit_process

    preflight = _run_desktop_preflight()
    if preflight.readiness == "blocked":
        remediation_lines = "\n".join(f"- {line}" for line in preflight.remediation)
        raise RuntimeError(
            f"{preflight.summary}\n"
            f"Please address the following:\n{remediation_lines}\n"
            f"See launch log: {LAUNCH_LOG}"
        )

    port = _find_free_port()
    url = f"http://127.0.0.1:{port}"
    streamlit_process = _start_streamlit(port)
    atexit.register(_cleanup_process)

    _wait_for_server(url)

    main_window = webview.create_window(
        WINDOW_TITLE,
        url,
        width=WINDOW_SIZE[0],
        height=WINDOW_SIZE[1],
        resizable=True,
    )
    main_window.events.closed += lambda: _cleanup_process()

    watcher = threading.Thread(target=_watch_streamlit, daemon=True)
    watcher.start()

    webview.start()


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        LAUNCH_LOG.parent.mkdir(parents=True, exist_ok=True)
        with LAUNCH_LOG.open("a", encoding="utf-8") as handle:
            handle.write(f"\n[{time.strftime('%Y-%m-%d %H:%M:%S')}] Desktop launch failed: {exc}\n")
        print(f"Desktop launch failed: {exc}")
        raise
