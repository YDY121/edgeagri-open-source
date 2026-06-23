#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from __future__ import annotations

import os
import subprocess
from pathlib import Path

from PIL import Image


BASE_DIR = Path(__file__).resolve().parent
ASSET_DIR = BASE_DIR / "assets"
ICON_PATH = ASSET_DIR / "edgeagri.ico"
SOURCE_LOGO = BASE_DIR / "图标.jpg"
BAT_PATH = BASE_DIR / "EdgeAgri-Link 智慧农业云边协同总控平台.bat"
OLD_BAT_PATH = BASE_DIR / "EdgeAgri总控平台.bat"
SHORTCUT_NAME = "EdgeAgri-Link 智慧农业云边协同总控平台.lnk"
OLD_SHORTCUT_NAME = "EdgeAgri总控平台.lnk"


def write_icon(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not SOURCE_LOGO.exists():
        raise FileNotFoundError(f"missing logo: {SOURCE_LOGO}")

    image = Image.open(SOURCE_LOGO).convert("RGBA")
    # Windows shortcuts read ICO most reliably when several sizes are embedded.
    image.save(path, format="ICO", sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])


def ensure_bat_name() -> None:
    if OLD_BAT_PATH.exists() and not BAT_PATH.exists():
        OLD_BAT_PATH.rename(BAT_PATH)
    if not BAT_PATH.exists():
        BAT_PATH.write_text(
            '@echo off\r\ncd /d "%~dp0"\r\npy -3 launch_edgeagri.py\r\n',
            encoding="gbk",
        )


def create_shortcut() -> None:
    desktop = Path(os.environ["USERPROFILE"]) / "Desktop"
    broken_bat = desktop / "EdgeAgri总控平台.bat"
    if broken_bat.exists():
        broken_bat.unlink()
    old_shortcut = desktop / OLD_SHORTCUT_NAME
    if old_shortcut.exists():
        old_shortcut.unlink()

    vbs_path = BASE_DIR / "_create_shortcut.vbs"
    shortcut_path = desktop / SHORTCUT_NAME
    vbs = f"""
Set shell = WScript.CreateObject("WScript.Shell")
Set shortcut = shell.CreateShortcut("{shortcut_path}")
shortcut.TargetPath = "{BAT_PATH}"
shortcut.WorkingDirectory = "{BASE_DIR}"
shortcut.IconLocation = "{ICON_PATH},0"
shortcut.Description = "EdgeAgri-Link 智慧农业云边协同总控平台"
shortcut.Save
"""
    vbs_path.write_text(vbs, encoding="gbk")
    try:
        subprocess.run(["cscript", "//nologo", str(vbs_path)], check=True)
    finally:
        try:
            vbs_path.unlink()
        except OSError:
            pass


def main() -> int:
    ensure_bat_name()
    write_icon(ICON_PATH)
    create_shortcut()
    print(f"icon: {ICON_PATH}")
    print(f"desktop shortcut created: {SHORTCUT_NAME}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
