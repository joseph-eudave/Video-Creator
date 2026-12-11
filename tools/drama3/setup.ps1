# Drama 3 local setup: installs uv (+ CMake if needed), builds audio.cpp @4faef96 with CUDA,
# and downloads the Q3_K_S model in a second window. Logs: tools\drama3\logs\
param([switch]$SkipDownload, [switch]$NoPause)
$ErrorActionPreference = 'Stop'
$here   = $PSScriptRoot
$logs   = Join-Path $here 'logs'
$projects = if ($env:VC_PROJECTS) { $env:VC_PROJECTS } else { Split-Path (Split-Path (Split-Path $PSScriptRoot -Parent) -Parent) -Parent }
$src    = Join-Path $projects 'audio.cpp'
$commit = '4faef969850e2dd485e717fe2159875b91cfa3dc'
New-Item -ItemType Directory -Force $logs | Out-Null
Start-Transcript -Path (Join-Path $logs 'setup.log') -Force | Out-Null

function Status($step, $ok, $extra) {
  $s = [ordered]@{ step = $step; ok = $ok; at = (Get-Date).ToString('s') }
  if ($extra) { $extra.GetEnumerator() | ForEach-Object { $s[$_.Key] = $_.Value } }
  $s | ConvertTo-Json | Set-Content -Encoding ASCII (Join-Path $logs "status-$step.json")
}
function Refresh-Path { $env:Path = [Environment]::GetEnvironmentVariable('Path','Machine') + ';' + [Environment]::GetEnvironmentVariable('Path','User') + ";$env:LOCALAPPDATA\Microsoft\WinGet\Links" }

try {
  Write-Host '== 1/4 tools' -ForegroundColor Cyan
  Refresh-Path
  if (-not (Get-Command uv -ErrorAction SilentlyContinue)) {
    winget install --id astral-sh.uv -e --silent --accept-source-agreements --accept-package-agreements
    Refresh-Path
  }
  $vsCmake = Get-ChildItem 'C:\Program Files*\Microsoft Visual Studio\*\*\Common7\IDE\CommonExtensions\Microsoft\CMake\CMake\bin\cmake.exe' -ErrorAction SilentlyContinue | Select-Object -First 1
  if (-not $vsCmake -and -not (Get-Command cmake -ErrorAction SilentlyContinue)) {
    winget install --id Kitware.CMake -e --silent --accept-source-agreements --accept-package-agreements
    Refresh-Path
  }
  uv --version
  Status 'tools' $true @{ uv = (Get-Command uv).Source; vs_cmake = [string]$vsCmake }

  Write-Host '== 2/4 model download (second window)' -ForegroundColor Cyan
  if (-not $SkipDownload) { Start-Process powershell -ArgumentList '-NoProfile','-ExecutionPolicy','Bypass','-File',"`"$(Join-Path $here 'download.ps1')`"" }

  Write-Host '== 3/4 source' -ForegroundColor Cyan
  if (-not (Test-Path (Join-Path $src '.git'))) { git clone https://github.com/0xShug0/audio.cpp.git $src }
  Push-Location $src
  git fetch origin
  git checkout --force $commit
  git -c submodule.external/audio.cpp-server-frontends.url=https://github.com/0xShug0/audio.cpp-server-frontends.git submodule update --init --recursive
  Status 'source' $true @{ path = $src; commit = (git rev-parse HEAD) }

  Write-Host '== 4/4 build (10-20 min)' -ForegroundColor Cyan
  $ErrorActionPreference = 'Continue'
  # VS 2026 lives in ...\Visual Studio\18\, which the build script's year search misses (it fell back to
  # VS 2019 / MSVC 19.29, too old for this code). Ask vswhere for the newest C++ toolset and pass it explicitly.
  $vswhere = "${env:ProgramFiles(x86)}\Microsoft Visual Studio\Installer\vswhere.exe"
  $vs = & $vswhere -latest -products * -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath
  Write-Host "Using Visual Studio: $vs"
  # a cache from another compiler can't be reused: drop the stale build dir from the failed VS 2019 attempt
  $bdir = Join-Path $src 'build\windows-cuda-release'
  if ((Test-Path "$bdir\CMakeCache.txt") -and -not (Select-String -Quiet -SimpleMatch -Path "$bdir\CMakeCache.txt" -Pattern ($vs -replace '\\', '/'))) { Remove-Item -Recurse -Force $bdir }
  & .\scripts\build_windows.ps1 -Preset windows-cuda-release -ModelSet custom -Models fish_drama3 -Target audiocpp_cli -Jobs 14 -CudaArchitectures 86 -VsInstall $vs 2>&1 |
    Tee-Object -FilePath (Join-Path $logs 'build.log')
  $exe = Join-Path $src 'build\windows-cuda-release\bin\audiocpp_cli.exe'
  Pop-Location
  if (-not (Test-Path $exe)) { throw "build finished but $exe is missing - see logs\build.log" }
  Status 'build' $true @{ exe = $exe }
  Write-Host "BUILD OK: $exe" -ForegroundColor Green
} catch {
  Write-Host "FAILED: $_" -ForegroundColor Red
  Status 'error' $false @{ message = "$_" }
} finally {
  Stop-Transcript | Out-Null
  if (-not $NoPause) { Read-Host 'Press Enter to close' }
}
