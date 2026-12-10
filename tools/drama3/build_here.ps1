# audio.cpp for Drama 3 on THIS computer (Drama 3 only, no S2 Pro): clones audio.cpp @4faef96 next to the
# project (<drive>\projects\audio.cpp) and builds audiocpp_cli with CUDA for RTX 30-series (sm_86).
# Needs Visual Studio with C++ tools and the CUDA toolkit. 10-20 min. Log: logs\build-here.log
param([switch]$NoPause)
$ErrorActionPreference = 'Stop'
$logs = Join-Path $PSScriptRoot 'logs'
New-Item -ItemType Directory -Force $logs | Out-Null
$projects = Split-Path (Split-Path (Split-Path $PSScriptRoot -Parent) -Parent) -Parent
$src = Join-Path $projects 'audio.cpp'
$commit = '4faef969850e2dd485e717fe2159875b91cfa3dc'
Start-Transcript -Path (Join-Path $logs 'build-here.log') -Force | Out-Null
try {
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
  # CUDA's cudafe++ crashes (0xC0000005) with MSVC 14.51+ (VS 2026 updates); 14.50.x works.
  # Build with the newest 14.50 toolset through a patched copy of audio.cpp's build script.
  $good = Get-ChildItem "$vs\VC\Tools\MSVC" -Directory -ErrorAction SilentlyContinue | Where-Object { $_.Name -like '14.50.*' } |
          Sort-Object Name -Descending | Select-Object -First 1
  if (-not $good) {
    throw ('MSVC 14.50 is not installed (CUDA crashes with the newer 14.5x compilers). Open Visual Studio Installer > Modify > ' +
           'Individual components, search "14.50", tick "MSVC v14.50 ... x64/x86 build tools", install, then run this again.')
  }
  Write-Host "Using MSVC toolset: $($good.Name)"
  $bw = Get-Content -Raw .\scripts\build_windows.ps1
  $bw = $bw.Replace('"$VsInstall\VC\Tools\MSVC\*\bin\Hostx64\x64\cl.exe"', ('"$VsInstall\VC\Tools\MSVC\' + $good.Name + '\bin\Hostx64\x64\cl.exe"'))
  if ($bw -notmatch [regex]::Escape($good.Name)) { throw 'could not pin the MSVC toolset in build_windows.ps1' }
  Set-Content -Encoding UTF8 .\scripts\build_windows.msvc1450.ps1 $bw
  $ErrorActionPreference = 'Continue'
  & .\scripts\build_windows.msvc1450.ps1 -Preset windows-cuda-release -ModelSet custom -Models fish_drama3 -Target audiocpp_cli `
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
