"""Silent desktop-app launcher for RepairCoachAI (runs via pythonw.exe without terminal)."""

import ctypes
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import time
import webbrowser

PORT = 8501
URL = f"http://localhost:{PORT}"
PROJECT_DIR = Path(__file__).resolve().parent


def _is_port_open(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(0.5)
        return sock.connect_ex(("127.0.0.1", port)) == 0


def _find_browser_app_cmd() -> list[str] | None:
    candidates = [
        shutil.which("msedge"),
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        shutil.which("chrome"),
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    ]
    for path in candidates:
        if path and Path(path).exists():
            return [str(path), f"--app={URL}"]
    return None


def _show_error(message: str) -> None:
    ctypes.windll.user32.MessageBoxW(0, message, "RepairCoachAI Hatası", 0x10)


def main() -> None:
    if not _is_port_open(PORT):
        python_exe = Path(sys.executable)
        if python_exe.name.lower() == "pythonw.exe":
            streamlit_py = python_exe.with_name("python.exe")
        else:
            streamlit_py = python_exe

        creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)
        log_path = PROJECT_DIR / "data" / "streamlit.log"
        log_path.parent.mkdir(parents=True, exist_ok=True)
        log_file = open(log_path, "a", encoding="utf-8")

        subprocess.Popen(
            [
                str(streamlit_py),
                "-m",
                "streamlit",
                "run",
                str(PROJECT_DIR / "app.py"),
                "--server.port",
                str(PORT),
                "--server.headless",
                "true",
                "--browser.gatherUsageStats",
                "false",
            ],
            cwd=str(PROJECT_DIR),
            stdout=log_file,
            stderr=subprocess.STDOUT,
            creationflags=creationflags,
        )

        deadline = time.monotonic() + 25.0
        while time.monotonic() < deadline:
            if _is_port_open(PORT):
                break
            time.sleep(0.4)
        else:
            _show_error(
                f"RepairCoachAI başlatılamadı.\nDetay için log dosyasına bakın:\n{log_path}"
            )
            return

    app_cmd = _find_browser_app_cmd()
    if app_cmd:
        subprocess.Popen(app_cmd)
    else:
        webbrowser.open(URL)


if __name__ == "__main__":
    main()
