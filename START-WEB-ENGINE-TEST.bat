@echo off
setlocal
cd /d "%~dp0"
if not exist "web-phase1\engine\faerie-engine.wasm" (
  echo The WASM engine has not been built yet. See WEB-PHASE1.md.
  pause
  exit /b 1
)
where py >nul 2>&1
if not errorlevel 1 (
  start "" http://localhost:8765/
  py -3 -m http.server 8765 --bind 127.0.0.1 --directory web-phase1
) else (
  start "" http://localhost:8765/
  python -m http.server 8765 --bind 127.0.0.1 --directory web-phase1
)
pause
