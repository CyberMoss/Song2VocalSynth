@echo off
set "ROOT=%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%ROOT%scripts\start.ps1"
if errorlevel 1 (
  echo.
  echo Midimidi failed to start. Please copy the error shown above.
  pause
)
