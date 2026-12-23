@echo off
setlocal
cd /d "%~dp0.."
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0Start-JARMAR.ps1" %*
if errorlevel 1 (
  echo.
  echo JARMAR could not start. Review the error above and .jarmar-runtime logs.
  pause
)
