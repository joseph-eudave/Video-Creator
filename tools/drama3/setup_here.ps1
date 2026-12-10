# Drama 3 on THIS computer: hardware check + model download (no S2 Pro).
# 1. writes logs\hardware.json (GPU, VRAM, RAM, free space) so Claude can pick the right build
# 2. downloads Drama 3 Q3_K_S GGUF (18.9 GiB, resumable) + licence to <drive>\projects\models\Drama-3-GGUF
# The audio.cpp build is a separate step, chosen after the hardware check (CUDA needs an NVIDIA GPU).
param([switch]$NoPause)
$ErrorActionPreference = 'Stop'
$logs = Join-Path $PSScriptRoot 'logs'
New-Item -ItemType Directory -Force $logs | Out-Null
$projects = Split-Path (Split-Path (Split-Path $PSScriptRoot -Parent) -Parent) -Parent   # ...\projects
$dest = Join-Path $projects 'models\Drama-3-GGUF'
$file = 'drama-3-backbone-8bit-experts-Q3_K_S.gguf'
Start-Transcript -Path (Join-Path $logs 'setup-here.log') -Force | Out-Null
function Refresh-Path { $env:Path = [Environment]::GetEnvironmentVariable('Path','Machine') + ';' + [Environment]::GetEnvironmentVariable('Path','User') + ";$env:LOCALAPPDATA\Microsoft\WinGet\Links" }
try {
  Write-Host '== 1/2 hardware check' -ForegroundColor Cyan
  $hw = [ordered]@{ computer = $env:COMPUTERNAME; at = (Get-Date).ToString('s') }
  $hw.cpu = (Get-CimInstance Win32_Processor | Select-Object -First 1).Name
  $hw.cores = (Get-CimInstance Win32_Processor | Measure-Object NumberOfLogicalProcessors -Sum).Sum
  $hw.ram_gb = [math]::Round((Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory / 1GB, 1)
  $hw.gpus = @(Get-CimInstance Win32_VideoController | ForEach-Object { [ordered]@{ name = $_.Name; driver = $_.DriverVersion } })
  $smi = Get-Command nvidia-smi -ErrorAction SilentlyContinue
  if ($smi) {
    $hw.nvidia = @(& nvidia-smi --query-gpu=name,memory.total,driver_version,compute_cap --format=csv,noheader 2>$null)
  } else { $hw.nvidia = @() }
  $drive = (Split-Path $projects -Qualifier).TrimEnd(':')
  $hw.free_gb = [math]::Round((Get-PSDrive $drive).Free / 1GB, 1)
  $hw.visual_studio = [string](& "${env:ProgramFiles(x86)}\Microsoft Visual Studio\Installer\vswhere.exe" -latest -products * -property installationPath 2>$null)
  $hw.cuda_toolkit = [string]$env:CUDA_PATH
  $hw.git = [bool](Get-Command git -ErrorAction SilentlyContinue)
  $hw | ConvertTo-Json -Depth 4 | Set-Content -Encoding UTF8 (Join-Path $logs 'hardware.json')
  $hw | ConvertTo-Json -Depth 4 | Write-Host

  Write-Host "== 2/2 Drama 3 download (18.9 GiB) to $dest" -ForegroundColor Cyan
  if ($hw.free_gb -lt 22) { throw "only $($hw.free_gb) GB free on ${drive}: - need about 22 GB" }
  Refresh-Path
  if (-not (Get-Command uv -ErrorAction SilentlyContinue)) {
    winget install --id astral-sh.uv -e --silent --accept-source-agreements --accept-package-agreements
    Refresh-Path
  }
  uv run --no-project --python 3.12 --with huggingface_hub hf download Jmica/Drama-3-GGUF $file LICENSE NOTICE --local-dir $dest
  if ($LASTEXITCODE -ne 0) { throw "hf download exited $LASTEXITCODE (run again to resume)" }
  $f = Get-Item (Join-Path $dest $file)
  [ordered]@{ ok = $true; file = $f.FullName; bytes = $f.Length; at = (Get-Date).ToString('s') } |
    ConvertTo-Json | Set-Content -Encoding UTF8 (Join-Path $logs 'status-download-here.json')
  Write-Host "DOWNLOAD OK: $($f.FullName)" -ForegroundColor Green
} catch {
  Write-Host "FAILED: $_" -ForegroundColor Red
  [ordered]@{ ok = $false; message = "$_" } | ConvertTo-Json | Set-Content -Encoding UTF8 (Join-Path $logs 'status-download-here.json')
} finally { Stop-Transcript | Out-Null; if (-not $NoPause) { Read-Host 'Press Enter to close' } }
