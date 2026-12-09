@echo off
rem Schedule every approved video in Postiz (approve them first in GUI.bat -> Spot-check).
rem First time: set POSTIZ_API_KEY (Postiz -> Settings -> Public API) with:  setx POSTIZ_API_KEY "your-key"
rem and fill config\pipeline.json -> publishing.postiz.accounts with ids from:  vc publish --integrations
set "PY=%~dp0tools\.venv\Scripts\python.exe"
"%PY%" "%~dp0pipeline\vc.py" publish --dry-run
echo.
choice /M "Schedule these now"
if errorlevel 2 goto end
"%PY%" "%~dp0pipeline\vc.py" publish
:end
pause
