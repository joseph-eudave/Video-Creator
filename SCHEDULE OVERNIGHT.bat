@echo off
rem Registers OVERNIGHT.bat as a Windows scheduled task: every night at 00:30 (PC must be on, user logged in).
rem Remove it later with:  schtasks /Delete /TN "Sinwave overnight" /F
set "PROJ=%~dp0"
schtasks /Create /F /SC DAILY /ST 00:30 /TN "Sinwave overnight" /TR "\"%PROJ%OVERNIGHT.bat\""
schtasks /Query /TN "Sinwave overnight"
pause
