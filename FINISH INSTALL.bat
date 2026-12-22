@echo off
rem Windows-side finish of the 2026-12-07 install (files and patches are already applied).
set "PROJ=%~dp0"
set "PY=%PROJ%tools\.venv\Scripts\python.exe"
where uv >nul 2>nul && uv pip install --python "%PY%" pedalboard faster-whisper google-api-python-client google-auth-oauthlib
"%PY%" -c "import pedalboard; print('pedalboard', pedalboard.__version__)" || echo Pedalboard is NOT installed - tell Claude.
"%PY%" -c "import faster_whisper; print('faster-whisper ok')" || echo faster-whisper is NOT installed: voice check will be skipped
"%PY%" "%PROJ%pipeline\vc.py" library index
echo.
echo Check (nothing is rendered):
"%PY%" "%PROJ%pipeline\vc.py" build "%PROJ%topics\sound-is-a-wave-3d" --dry-run
pause
