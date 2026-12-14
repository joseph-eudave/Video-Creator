@echo off
rem Installs ACE-Step 1.5 (MIT, music generation) next to the project, for the music stage.
rem Official steps: github.com/ACE-Step/ACE-Step-1.5 docs/en/INSTALL.md. About 10 GB of models.
setlocal
for %%I in ("%~dp0.") do set "PROJ=%%~fI"
for %%I in ("%~dp0..") do set "PROJECTS=%%~fI"
if defined VC_PROJECTS set "PROJECTS=%VC_PROJECTS%"
set "ACE=%PROJECTS%\ACE-Step-1.5"
where git >nul 2>nul || ( echo git is missing: install Git for Windows first & pause & exit /b 1 )
where uv >nul 2>nul || powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
where uv >nul 2>nul || set "PATH=%USERPROFILE%\.local\bin;%PATH%"
if not exist "%ACE%\pyproject.toml" git clone https://github.com/ACE-Step/ACE-Step-1.5.git "%ACE%" || goto fail
cd /d "%ACE%"
uv sync || goto fail
rem 8 GB card: turbo DiT + the small 0.6B language model (official tier table for 6-8 GB)
if not exist .env copy .env.example .env >nul
findstr /b "ACESTEP_LM_MODEL_PATH=" .env >nul && (powershell -c "(gc .env) -replace '^ACESTEP_LM_MODEL_PATH=.*','ACESTEP_LM_MODEL_PATH=acestep-5Hz-lm-0.6B' | sc .env") || echo ACESTEP_LM_MODEL_PATH=acestep-5Hz-lm-0.6B>>.env
uv run acestep-download || goto fail
uv run acestep-download --model acestep-5Hz-lm-0.6B
echo.
echo Test: 20 seconds of music into %PROJ%\.zwork\acestep-test.wav
uv run --project "%ACE%" python "%PROJ%\pipeline\engines\acestep_bed.py" --root "%ACE%" --caption "calm curious instrumental background music, soft piano and pads, no vocals" --duration 20 --bpm 84 --seed 7 --out "%PROJ%\.zwork\acestep-test.wav" || goto fail
echo.
echo ACE-Step works. The music stage uses it from now on (falls back to the built-in pad if it ever fails).
pause
exit /b 0
:fail
echo.
echo Something failed (message above). The music stage keeps using the built-in pad meanwhile.
pause
exit /b 1
