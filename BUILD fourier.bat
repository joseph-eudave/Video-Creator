@echo off
rem Rebuild the Fourier topic (EN + ES) through the new pipeline core. Re-runs only what changed.
call "%~dp0vc.bat" build "%~dp0topics\fourier" %*
echo.
pause
