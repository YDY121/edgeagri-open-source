@echo off
setlocal
set "TARGET=%LOCALAPPDATA%\EdgeAgriControlPlatform"
if not exist "%TARGET%" mkdir "%TARGET%"
xcopy /E /I /Y "%~dp0edgeagri-control-platform" "%TARGET%" >nul
cd /d "%TARGET%"
py -3 make_desktop_app.py
start "" "%TARGET%\EdgeAgri总控平台.bat"
endlocal
