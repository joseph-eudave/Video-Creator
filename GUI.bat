@echo off
rem Local GUI: chat, new topics, job queue, previews, spot-check. Opens http://127.0.0.1:8765 in the browser.
rem Double-click this file. A second double-click only opens the browser on the GUI that is already running.
setlocal
set "PY=%~dp0tools\.venv\Scripts\python.exe"
if not exist "%PY%" (
  echo The render environment is missing. Run "MAKE fourier-30s.bat" once to create it, then start this again.
  pause
  exit /b 2
)
title Video-Creator GUI - close this window to stop it
"%PY%" "%~dp0pipeline\gui\server.py"
if errorlevel 1 (
  echo.
  echo The GUI stopped with an error; the lines above say why.
  pause
)
