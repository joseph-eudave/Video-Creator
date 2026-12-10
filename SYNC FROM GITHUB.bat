@echo off
rem Update this folder from GitHub (safe: stops if you have uncommitted edits).
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0tools\sync.ps1"
pause
