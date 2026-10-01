@echo off
set "ROOT=%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%ROOT%scripts\setup.ps1" -WithSeparation
if errorlevel 1 (
  echo.
  echo Setup failed. Please copy the error shown above.
  pause
  exit /b 1
)
echo.
echo Production setup completed. Double-click start.bat to launch Midimidi.
pause
