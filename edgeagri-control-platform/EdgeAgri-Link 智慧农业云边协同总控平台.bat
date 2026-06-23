@echo off
cd /d "%~dp0"
if exist ".venv\Scripts\pythonw.exe" (
  ".venv\Scripts\pythonw.exe" "launch_edgeagri.py"
) else (
  py -3 "launch_edgeagri.py"
)
