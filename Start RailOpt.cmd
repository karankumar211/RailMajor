@echo off
setlocal
title RailOpt AI - keep this window open
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0Start-RailOpt.ps1" -Presentation %*
if errorlevel 1 (
  echo RailOpt did not start. Please keep this message for troubleshooting.
  pause
  exit /b 1
)
