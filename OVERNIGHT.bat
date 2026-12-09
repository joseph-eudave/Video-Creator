@echo off
rem Overnight run (M7+M9): pulls stats (Monday: weekly report), then works through the topic queue (data\queue.json) until it is empty or 07:30.
rem Add topics with the GUI (Queue for tonight) or: vc batch add --next 3
set "PROJ=%~dp0"
if not exist "%PROJ%.zwork\runs" mkdir "%PROJ%.zwork\runs"
set PYTHONIOENCODING=utf-8
for /f %%d in ('powershell -NoProfile -Command "Get-Date -Format yyyy-MM-dd"') do set "D=%%d"
powershell -NoProfile -ExecutionPolicy Bypass -Command "& '%PROJ%vc.bat' analytics pull 2>&1 | Tee-Object -Append -FilePath '%PROJ%.zwork\runs\overnight-%D%.log'"
for /f %%w in ('powershell -NoProfile -Command "(Get-Date).DayOfWeek"') do if "%%w"=="Monday" powershell -NoProfile -ExecutionPolicy Bypass -Command "& '%PROJ%vc.bat' analytics report 2>&1 | Tee-Object -Append -FilePath '%PROJ%.zwork\runs\overnight-%D%.log'"
powershell -NoProfile -ExecutionPolicy Bypass -Command "& '%PROJ%vc.bat' batch run --max-hours 7 --stop-at 07:30 2>&1 | Tee-Object -Append -FilePath '%PROJ%.zwork\runs\overnight-%D%.log'"
