@echo off
rem vc: the automated pipeline. Examples:
rem   vc build topics\fourier
rem   vc build topics\fourier --lang es --force
rem   vc narrator --lang es --candidates 5
setlocal
set "PY=%~dp0tools\.venv\Scripts\python.exe"
if not exist "%PY%" (
  echo The render environment is missing. Run "MAKE fourier-30s.bat" once to create it.
  exit /b 2
)
"%PY%" "%~dp0pipeline\vc.py" %*
