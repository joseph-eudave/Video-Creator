@echo off
rem Local GUI: chat, new topics, job queue, previews, spot-check. Opens http://127.0.0.1:8765
set "PY=%~dp0tools\.venv\Scripts\python.exe"
"%PY%" "%~dp0pipeline\gui\server.py"
pause
