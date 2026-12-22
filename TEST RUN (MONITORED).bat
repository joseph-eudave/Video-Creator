@echo off
rem Builds a topic while logging GPU/CPU/RAM every 3 s, then writes a per-stage report (time, heat, VRAM, RAM).
rem Usage: TEST RUN (MONITORED).bat [topic folder]   default: topics\sound-is-a-wave-3d   (needs no Claude login)
setlocal
cd /d "%~dp0"
set "TOPIC=%~1"
if "%TOPIC%"=="" set "TOPIC=topics\sound-is-a-wave-3d"
for /f %%t in ('powershell -NoProfile -Command "Get-Date -Format yyyyMMdd-HHmmss"') do set "STAMP=%%t"
for /f %%t in ('powershell -NoProfile -Command "Get-Date -Format s"') do set "SINCE=%%t"
set "RUN=.zwork\runs\%STAMP%"
mkdir "%RUN%" 2>nul
start "hwmon" /min powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0tools\hwmon.ps1" -Out "%RUN%\hw.csv" -StopFile "%RUN%\stop"
echo Monitoring into %RUN% ... building %TOPIC%
call "%~dp0vc.bat" build "%TOPIC%" --force > "%RUN%\build.log" 2>&1
set "RC=%ERRORLEVEL%"
type nul > "%RUN%\stop"
timeout /t 4 /nobreak >nul
"%~dp0tools\.venv\Scripts\python.exe" "%~dp0pipeline\core\hwreport.py" "%RUN%" --since %SINCE%
echo.
echo Build exit code %RC%. Full log: %RUN%\build.log   Report: %RUN%\summary.md
pause
