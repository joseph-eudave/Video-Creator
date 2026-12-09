# Read-only inventory for the Drama 3 setup. Changes nothing; writes check.json next to this file.
$ErrorActionPreference = 'SilentlyContinue'
function Cmd($name, $arg) { $c = Get-Command $name; if ($c) { [ordered]@{ path = $c.Source; version = ((& $name $arg 2>&1) | Select-Object -First 1) -as [string] } } else { $null } }
$vswhere = "${env:ProgramFiles(x86)}\Microsoft Visual Studio\Installer\vswhere.exe"
$vs = if (Test-Path $vswhere) { & $vswhere -products * -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -format json | ConvertFrom-Json | ForEach-Object { @{ name = $_.displayName; version = $_.installationVersion; path = $_.installationPath } } } else { @() }
$nvsmi = (& nvidia-smi --query-gpu=name,driver_version,memory.total,memory.free,compute_cap --format=csv,noheader 2>&1) -join '; '
$cuda = Get-ChildItem "$env:ProgramFiles\NVIDIA GPU Computing Toolkit\CUDA" -Directory | Select-Object -ExpandProperty Name
$os = Get-CimInstance Win32_OperatingSystem
$cpu = Get-CimInstance Win32_Processor | Select-Object -First 1
$disk = Get-PSDrive -PSProvider FileSystem | ForEach-Object { @{ drive = $_.Name; free_gb = [math]::Round($_.Free / 1GB, 1) } }
$wsl = (& wsl.exe -l -v 2>&1 | Out-String) -replace "`0", ''
$r = [ordered]@{
  checked_at   = (Get-Date).ToString('s')
  windows      = "$($os.Caption) $($os.Version)"
  ram_gb       = [math]::Round($os.TotalVisibleMemorySize / 1MB, 1)
  ram_free_gb  = [math]::Round($os.FreePhysicalMemory / 1MB, 1)
  cpu          = "$($cpu.Name) / $($cpu.NumberOfCores) cores / $($cpu.NumberOfLogicalProcessors) threads"
  gpu          = $nvsmi
  cuda_toolkits = $cuda
  nvcc         = Cmd 'nvcc' '--version'
  visual_studio_cpp = $vs
  git          = Cmd 'git' '--version'
  cmake        = Cmd 'cmake' '--version'
  ninja        = Cmd 'ninja' '--version'
  uv           = Cmd 'uv' '--version'
  python       = Cmd 'python' '--version'
  winget       = Cmd 'winget' '--version'
  hf_token_present = (Test-Path "$env:USERPROFILE\.cache\huggingface\token")
  wsl          = $wsl.Trim()
  disks        = $disk
}
$out = Join-Path $PSScriptRoot 'check.json'
$r | ConvertTo-Json -Depth 5 | Set-Content -Encoding UTF8 $out
Write-Host "Saved $out" -ForegroundColor Green
Write-Host "You can close this window."
Read-Host 'Press Enter to close'
