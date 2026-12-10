@echo off
rem Builds audio.cpp for Drama 3 on this computer (CUDA, RTX 30-series). Run after 3-setup-this-pc.bat.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0build_here.ps1"
