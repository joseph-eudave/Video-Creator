@echo off
rem Topic in, finished videos out: plan -> write (Claude) -> build (Drama 3, Manim). No further input.
setlocal
set /p TOPIC="Topic (e.g. Why the sky is blue): "
if "%TOPIC%"=="" exit /b 2
set /p N="How many lessons [3]: "
if "%N%"=="" set N=3
set /p NOTE="Your angle or note (optional): "
set "PY=%~dp0tools\.venv\Scripts\python.exe"
"%PY%" "%~dp0pipeline\vc.py" new "%TOPIC%" --lessons %N% --note "%NOTE%"
echo.
pause
