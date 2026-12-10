# audio.cpp for Drama 3 on THIS computer (Drama 3 only, no S2 Pro): clones audio.cpp @4faef96 next to the
# project (<drive>\projects\audio.cpp) and builds audiocpp_cli with CUDA for RTX 30-series (sm_86).
# Needs Visual Studio with C++ tools and the CUDA toolkit. 10-20 min. Log: logs\build-here.log
param([switch]$NoPause, [switch]$Force)   # -Force: build even when the CUDA/MSVC check says it will fail
$ErrorActionPreference = 'Stop'
$logs = Join-Path $PSScriptRoot 'logs'
New-Item -ItemType Directory -Force $logs | Out-Null
$projects = if ($env:VC_PROJECTS) { $env:VC_PROJECTS } else { Split-Path (Split-Path (Split-Path $PSScriptRoot -Parent) -Parent) -Parent }
$src = Join-Path $projects 'audio.cpp'
$commit = '4faef969850e2dd485e717fe2159875b91cfa3dc'
Start-Transcript -Path (Join-Path $logs 'build-here.log') -Force | Out-Null
try {
  $env:CUDA_PATH = [Environment]::GetEnvironmentVariable('CUDA_PATH','Machine')
  $env:Path = [Environment]::GetEnvironmentVariable('Path','Machine') + ';' + [Environment]::GetEnvironmentVariable('Path','User') + ";$env:LOCALAPPDATA\Microsoft\WinGet\Links"
  Write-Host "== 1/2 source: $src" -ForegroundColor Cyan
  if (-not (Test-Path (Join-Path $src '.git'))) { git clone https://github.com/0xShug0/audio.cpp.git $src }
  Push-Location $src
  git fetch origin
  git checkout --force $commit
  git -c submodule.external/audio.cpp-server-frontends.url=https://github.com/0xShug0/audio.cpp-server-frontends.git submodule update --init --recursive
  Write-Host '== 2/2 build (10-20 min)' -ForegroundColor Cyan
  $bdir = Join-Path $src 'build\windows-cuda-release'
  if (Test-Path "$bdir\CMakeCache.txt") { Remove-Item -Recurse -Force $bdir }
  $vswhere = "${env:ProgramFiles(x86)}\Microsoft Visual Studio\Installer\vswhere.exe"
  $vs = & $vswhere -latest -products * -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath
  if (-not $vs) { throw 'Visual Studio with "Desktop development with C++" is needed' }
  Write-Host "Using Visual Studio: $vs"
  # Newest MSVC (14.51+, VS 2026 updates) needs CUDA 13.4+: its STL refuses older CUDA (STL1002) and CUDA 13.3's
  # cudafe++ crashes on it. Any other pair is left to the stock build script.
  $nvcc = Join-Path $env:CUDA_PATH 'bin\nvcc.exe'
  $cudaVer = [version]'0.0'
  if (Test-Path $nvcc) {
    $m = [regex]::Match(((& $nvcc --version) -join ' '), 'release (\d+\.\d+)')
    if ($m.Success) { $cudaVer = [version]$m.Groups[1].Value } else { Write-Host 'Could not read the CUDA version from nvcc; continuing.' -ForegroundColor Yellow }
  }
  Write-Host "CUDA: $cudaVer ($env:CUDA_PATH)"
  $script = '.\scripts\build_windows.ps1'
  # vcvars picks the newest MSVC. Only MSVC 14.51 and newer refuse CUDA older than 13.4; 14.50 and older
  # (VS 2022 included) build fine with it, so those are not stopped any more.
  $newest = Get-ChildItem "$vs\VC\Tools\MSVC" -Directory | Sort-Object { try { [version]$_.Name } catch { [version]'0.0' } } -Descending | Select-Object -First 1
  $msvcVer = try { [version]$newest.Name } catch { [version]'0.0' }
  Write-Host "MSVC: $msvcVer"
  if ($cudaVer -gt [version]'0.0' -and $cudaVer -lt [version]'13.4' -and $msvcVer -ge [version]'14.51') {
    $msg = "CUDA $cudaVer cannot build with MSVC $msvcVer (14.51+ needs CUDA 13.4 or newer): install CUDA Toolkit 13.4+ " +
           '(developer.nvidia.com/cuda-downloads), then run this again.'
    if ($Force) { Write-Host "$msg Building anyway (-Force)." -ForegroundColor Yellow } else { throw $msg }
  }
  $ErrorActionPreference = 'Continue'
  & $script -Preset windows-cuda-release -ModelSet custom -Models fish_drama3 -Target audiocpp_cli `
    -Jobs $env:NUMBER_OF_PROCESSORS -CudaArchitectures 86 -VsInstall $vs 2>&1 | Tee-Object -FilePath (Join-Path $logs 'build-here-cmake.log')
  $ErrorActionPreference = 'Stop'
  Pop-Location
  $exe = Join-Path $src 'build\windows-cuda-release\bin\audiocpp_cli.exe'
  if (-not (Test-Path $exe)) { throw "build finished but $exe is missing - see logs\build-here-cmake.log" }
  [ordered]@{ ok = $true; exe = $exe; at = (Get-Date).ToString('s') } | ConvertTo-Json | Set-Content -Encoding UTF8 (Join-Path $logs 'status-build-here.json')
  Write-Host "BUILD OK: $exe" -ForegroundColor Green
} catch {
  Write-Host "FAILED: $_" -ForegroundColor Red
  [ordered]@{ ok = $false; message = "$_" } | ConvertTo-Json | Set-Content -Encoding UTF8 (Join-Path $logs 'status-build-here.json')
} finally { Stop-Transcript | Out-Null; if (-not $NoPause) { Read-Host 'Press Enter to close' } }
