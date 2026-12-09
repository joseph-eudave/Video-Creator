@echo off
REM Makes every language of projects\fourier-30s end to end. No input needed; results in projects\fourier-30s\out
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0tools\make_video.ps1" -Project fourier-30s
