@echo off
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0voice.ps1" -Lang en -SkipExisting -NoPause
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0voice.ps1" -Lang es -SkipExisting -NoPause
