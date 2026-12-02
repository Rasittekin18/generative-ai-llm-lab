"""Desktop app launcher for ArchLens Studio (Windows / macOS / Linux)."""

from __future__ import annotations

import os
import socket
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
import webbrowser
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent
BACKEND_DIR = ROOT_DIR / "backend"
LOG_FILE = ROOT_DIR / "db" / "launcher.log"


def _ensure_streams() -> None:
    """Prevent uvicorn/logging crashes when launched via pythonw.exe (no console)."""
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    if sys.stdout is None:
        sys.stdout = open(LOG_FILE, "a", encoding="utf-8", buffering=1)
    if sys.stderr is None:
        sys.stderr = sys.stdout


def _find_free_port(preferred: int = 8000) -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        if s.connect_ex(("127.0.0.1", preferred)) != 0:
            return preferred
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def _find_app_browser() -> str | None:
    candidates = [
        os.path.expandvars(r"%ProgramFiles%\Google\Chrome\Application\chrome.exe"),
        os.path.expandvars(r"%ProgramFiles(x86)%\Google\Chrome\Application\chrome.exe"),
        os.path.expandvars(r"%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe"),
        os.path.expandvars(r"%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe"),
        os.path.expandvars(r"%ProgramFiles%\Microsoft\Edge\Application\msedge.exe"),
    ]
    for path in candidates:
        if path and os.path.isfile(path):
            return path
    return None


def _wait_for_health(url: str, timeout_s: float = 15.0) -> bool:
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=1.0) as resp:
                if resp.status == 200:
                    return True
        except Exception:
            time.sleep(0.25)
    return False


def main() -> None:
    _ensure_streams()
    sys.path.insert(0, str(BACKEND_DIR))

    import uvicorn
    from app.main import app

    port = _find_free_port(8000)
    config = uvicorn.Config(
        app,
        host="127.0.0.1",
        port=port,
        log_level="warning",
        access_log=False,
    )
    server = uvicorn.Server(config)
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()

    app_url = f"http://127.0.0.1:{port}"
    if not _wait_for_health(f"{app_url}/health"):
        server.should_exit = True
        sys.exit(1)

    browser = _find_app_browser()
    if browser:
        profile_dir = Path(tempfile.gettempdir()) / "ArchLensStudioProfile"
        profile_dir.mkdir(parents=True, exist_ok=True)
        proc = subprocess.Popen(
            [
                browser,
                f"--app={app_url}",
                f"--user-data-dir={profile_dir}",
                "--window-size=1440,900",
                "--no-first-run",
                "--no-default-browser-check",
            ]
        )
        proc.wait()
        server.should_exit = True
        thread.join(timeout=3.0)
    else:
        webbrowser.open(app_url)
        try:
            while thread.is_alive():
                time.sleep(1.0)
        except KeyboardInterrupt:
            server.should_exit = True


if __name__ == "__main__":
    main()
