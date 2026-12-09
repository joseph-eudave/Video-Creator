@echo off
REM Makes 5 native Spanish narrator candidates for fourier-30s (one model load, about 3 min).
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0voice.ps1" -Lang es -Candidates 5 -NoPause
