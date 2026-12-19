# One command, no further input: voice -> timing -> render -> mix -> licence check, for every language.
#   make_video.ps1 -Project fourier-30s                 languages from project.json
#   make_video.ps1 -Project fourier-30s -Langs es       one language
#   make_video.ps1 -Project fourier-30s -Force          regenerate voice and video from scratch
# First run also prepares the render environment (uv venv + Manim 0.22.1). Logs: projects\<p>\out\make-*.log
param(
  [Parameter(Mandatory = $true)][ValidatePattern('^[a-z0-9][a-z0-9-]*$')][string]$Project,
  [string[]]$Langs = @(),
  [switch]$Force,
  [switch]$NoPause
)
$ErrorActionPreference = 'Stop'
$root    = Split-Path $PSScriptRoot -Parent                       # the project folder
$proj    = Join-Path $root "projects\$Project"
$out     = Join-Path $proj 'out'
$venv    = Join-Path $PSScriptRoot '.venv'
$py      = Join-Path $venv 'Scripts\python.exe'
$drama   = Join-Path $PSScriptRoot 'drama3'
$stamp   = Get-Date -Format 'yyyyMMdd-HHmmss'
New-Item -ItemType Directory -Force $out | Out-Null
Start-Transcript -Path (Join-Path $out "make-$stamp.log") -Force | Out-Null
$env:Path = [Environment]::GetEnvironmentVariable('Path','Machine') + ';' + [Environment]::GetEnvironmentVariable('Path','User') + ";$env:LOCALAPPDATA\Microsoft\WinGet\Links"
$report = [ordered]@{ project = $Project; started = (Get-Date).ToString('s'); steps = @() }
$t0 = Get-Date

function Step([string]$stepName, [scriptblock]$body) {
  Write-Host "`n== $stepName" -ForegroundColor Cyan
  $s = Get-Date
  try { & $body } catch { $report.steps += [ordered]@{ step = $stepName; ok = $false; error = "$_" }; throw }
  $report.steps += [ordered]@{ step = $stepName; ok = $true; seconds = [math]::Round(((Get-Date) - $s).TotalSeconds, 1) }
}
function Native([string]$exe, [string[]]$a) {
  # PS 5.1: native stderr under 'Stop' would abort on the first warning, so relax around the call
  $ErrorActionPreference = 'Continue'
  & $exe @a 2>&1 | ForEach-Object { "$_" } | Out-Host
  $code = $LASTEXITCODE
  $ErrorActionPreference = 'Stop'
  if ($code -ne 0) { throw "$([IO.Path]::GetFileName($exe)) exited $code" }
}

try {
  if (-not (Test-Path $proj)) { throw "no project folder $proj" }
  $pj = Get-Content -Raw -Encoding UTF8 (Join-Path $proj 'project.json') | ConvertFrom-Json
  if (-not $Langs -or $Langs.Count -eq 0) { $Langs = @($pj.languages) }
  if (-not $Langs) { $Langs = @('en') }
  $sceneFile = $pj.scene.file; $sceneClass = $pj.scene.class
  # the first ffmpeg on PATH (winget install Gyan.FFmpeg); keep a cut-down copy such as TouchDesigner's after it
  $c = Get-Command ffmpeg -ErrorAction SilentlyContinue | Select-Object -First 1
  if ($c) { $ff = $c.Source } else { throw 'ffmpeg not found on PATH (winget install Gyan.FFmpeg)' }
  $report.languages = $Langs

  Step 'environment' {
    if (-not (Get-Command uv -ErrorAction SilentlyContinue)) {
      Native 'winget' @('install', '--id', 'astral-sh.uv', '-e', '--silent', '--accept-source-agreements', '--accept-package-agreements')
      $env:Path += ";$env:LOCALAPPDATA\Microsoft\WinGet\Links"
    }
    if (-not (Test-Path $py)) { Native 'uv' @('venv', '--python', '3.12', $venv) }
    $ErrorActionPreference = 'Continue'
    $have = (& $py -c "import importlib.metadata as m; print(m.version('manim'))" 2>&1 | Select-Object -Last 1) -as [string]
    $ErrorActionPreference = 'Stop'
    if ($have -ne '0.22.1') { Native 'uv' @('pip', 'install', '--python', $py, 'manim==0.22.1') }
    # vc new --from <url|pdf>: trafilatura (Apache-2.0) and pypdf (BSD-3); quick no-op when already there
    Native 'uv' @('pip', 'install', '--python', $py, 'trafilatura>=2.0', 'pypdf>=5')
    # vc research / vc new --research: ddgs (MIT) web search, no key and no server
    Native 'uv' @('pip', 'install', '--python', $py, 'ddgs>=9.16')
    $projects = if ($env:VC_PROJECTS) { $env:VC_PROJECTS } else { Split-Path $root -Parent }
    $exe = Join-Path $projects 'audio.cpp\build\windows-cuda-release\bin\audiocpp_cli.exe'
    $model = Join-Path $projects 'models\Drama-3-GGUF\drama-3-backbone-8bit-experts-Q3_K_S.gguf'
    if (-not (Test-Path $exe)) { Native 'powershell' @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', (Join-Path $drama 'setup.ps1'), '-SkipDownload', '-NoPause') }
    if (-not (Test-Path $model)) { Native 'powershell' @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', (Join-Path $drama 'download.ps1'), '-NoPause') }
    foreach ($p in @($exe, $model)) { if (-not (Test-Path $p)) { throw "still missing after setup: $p" } }
  }

  Push-Location $proj
  foreach ($lang in $Langs) {
    $voiceArgs = @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', (Join-Path $drama 'voice.ps1'), '-Project', $proj, '-Lang', $lang, '-NoPause')
    if (-not $Force) { $voiceArgs += '-SkipExisting' }
    Step "voice ($lang)" {
      Native 'powershell' $voiceArgs
      $st = Get-Content -Raw (Join-Path $drama "logs\status-voice-$lang.json") | ConvertFrom-Json
      if (-not $st.ok) { throw "voice ($lang): $($st.message)" }
    }
    Step "timing ($lang)" { Native $py @('fit_timing.py', '--lang', $lang, '--ffmpeg', $ff) }
    $videoName = "${sceneClass}_$lang"
    Step "render ($lang)" {
      $env:VC_LANG = $lang
      Native $py @('-m', 'manim', '-qh', '--fps', '30', $sceneFile, $sceneClass, '-o', $videoName, '--disable_caching')
    }
    Step "mix ($lang)" {
      $video = Join-Path $proj "media\videos\$([IO.Path]::GetFileNameWithoutExtension($sceneFile))\1920p30\$videoName.mp4"
      Native $py @('mux.py', '--lang', $lang, '--ffmpeg', $ff, '--video', $video, '--out', (Join-Path $out "$Project-$lang.mp4"))
    }
  }
  Pop-Location

  Step 'licence check' { Native $py @((Join-Path $root 'pipeline\orchestrate.py'), 'licence', 'check', '--project', $proj, '--all') }

  $report.outputs = @($Langs | ForEach-Object { Join-Path $out "$Project-$_.mp4" })
  $report.ok = $true
  Write-Host "`nDONE in $([math]::Round(((Get-Date) - $t0).TotalMinutes, 1)) min:" -ForegroundColor Green
  $report.outputs | ForEach-Object { Write-Host "  $_" -ForegroundColor Green }
} catch {
  $report.ok = $false; $report.error = "$_"
  Write-Host "FAILED: $_" -ForegroundColor Red
} finally {
  $report.finished = (Get-Date).ToString('s')
  $report | ConvertTo-Json -Depth 5 | Set-Content -Encoding UTF8 (Join-Path $out 'report.json')
  Stop-Transcript | Out-Null
  if (-not $NoPause) { Read-Host 'Press Enter to close' }
}
