#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from __future__ import annotations

import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent
APP = BASE_DIR / "app.py"
URL = "http://127.0.0.1:8090"


def is_port_open(host: str = "127.0.0.1", port: int = 8090) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(0.5)
        return sock.connect_ex((host, port)) == 0


def wait_until_ready(timeout_seconds: float = 8.0) -> bool:
    deadline = time.time() + timeout_seconds
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(URL, timeout=1) as resp:
                if resp.status == 200:
                    return True
        except Exception:
            time.sleep(0.35)
    return False


def find_edge() -> str | None:
    candidates = [
        Path("C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe"),
        Path("C:/Program Files/Microsoft/Edge/Application/msedge.exe"),
    ]
    for candidate in candidates:
        if candidate.exists():
            return str(candidate)
    return None


def open_app_window() -> None:
    edge = find_edge()
    if edge:
        subprocess.Popen(
            [
                edge,
                f"--app={URL}",
                "--window-size=1500,920",
                "--disable-features=Translate",
            ],
            creationflags=subprocess.CREATE_NO_WINDOW if sys.platform.startswith("win") else 0,
        )
        return

    import webbrowser

    webbrowser.open(URL)


def main() -> int:
    if not is_port_open():
        subprocess.Popen(
            [sys.executable, str(APP)],
            cwd=str(BASE_DIR),
            creationflags=subprocess.CREATE_NO_WINDOW if sys.platform.startswith("win") else 0,
        )

    wait_until_ready()
    open_app_window()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
