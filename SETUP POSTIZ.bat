@echo off
rem Self-hosted Postiz on this PC, reachable at https://<your host> through a Cloudflare Tunnel.
rem Guide: plan\postiz-cloudflare-setup.md (do steps 1-2 there first: domain on Cloudflare + tunnel token).
setlocal
for %%I in ("%~dp0.") do set "PROJ=%%~fI"
for %%I in ("%~dp0..") do set "PROJECTS=%%~fI"
if defined VC_PROJECTS set "PROJECTS=%VC_PROJECTS%"
set "PZ=%PROJECTS%\postiz"
set "PY=%PROJ%\tools\.venv\Scripts\python.exe"
where docker >nul 2>nul || ( echo Docker Desktop is missing: install it, start it, then run this again & pause & exit /b 1 )
where git >nul 2>nul || ( echo git is missing & pause & exit /b 1 )
set /p HOST=Public address for Postiz (example: postiz.yourdomain.com):
if "%HOST%"=="" exit /b 1
if not exist "%PZ%\docker-compose.yaml" git clone https://github.com/gitroomhq/postiz-docker-compose.git "%PZ%" || goto fail
if not exist "%PZ%\dynamicconfig" mkdir "%PZ%\dynamicconfig"
"%PY%" "%PROJ%\tools\postiz\postiz_setup.py" "%PZ%" "%HOST%" || goto fail
cd /d "%PZ%"
docker compose up -d || goto fail
echo.
where cloudflared >nul 2>nul || winget install --id Cloudflare.cloudflared -e --accept-package-agreements --accept-source-agreements
echo.
echo Paste the tunnel token from the Cloudflare dashboard (Zero Trust ^> Networks ^> Tunnels ^> your tunnel ^> Windows).
echo It is only passed to cloudflared and not saved by this script.
set /p TOKEN=Token:
if not "%TOKEN%"=="" cloudflared service install %TOKEN%
set "TOKEN="
echo.
echo Postiz is starting (first start takes a few minutes). Open https://%HOST% and create your account.
echo Then: Settings ^> Public API ^> copy the key, and run in a NEW terminal:
echo     setx POSTIZ_API_KEY "the key"
echo Then: vc publish --integrations
pause
exit /b 0
:fail
echo.
echo Something failed (message above).
pause
exit /b 1
