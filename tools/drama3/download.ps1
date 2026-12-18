# Downloads Drama 3 Q3_K_S GGUF (18.9 GiB) + licence files. Resumable: re-run if interrupted.
param([switch]$NoPause)
$ErrorActionPreference = 'Stop'
$logs = Join-Path $PSScriptRoot 'logs'
$projects = if ($env:VC_PROJECTS) { $env:VC_PROJECTS } else { Split-Path (Split-Path (Split-Path $PSScriptRoot -Parent) -Parent) -Parent }
$dest = Join-Path $projects 'models\Drama-3-GGUF'
$env:Path += ";$env:LOCALAPPDATA\Microsoft\WinGet\Links"
Start-Transcript -Path (Join-Path $logs 'download.log') -Force | Out-Null
try {
  uv run --no-project --python 3.12 --with huggingface_hub hf download Jmica/Drama-3-GGUF `
    drama-3-backbone-8bit-experts-Q3_K_S.gguf LICENSE NOTICE --local-dir $dest
  if ($LASTEXITCODE -ne 0) { throw "hf download exited $LASTEXITCODE" }
  $f = Get-Item (Join-Path $dest 'drama-3-backbone-8bit-experts-Q3_K_S.gguf')
  [ordered]@{ step='download'; ok=$true; file=$f.FullName; bytes=$f.Length; at=(Get-Date).ToString('s') } |
    ConvertTo-Json | Set-Content -Encoding ASCII (Join-Path $logs 'status-download.json')
  Write-Host "DOWNLOAD OK: $($f.FullName)" -ForegroundColor Green
} catch {
  Write-Host "FAILED: $_" -ForegroundColor Red
  [ordered]@{ step='download'; ok=$false; message="$_" } | ConvertTo-Json | Set-Content -Encoding ASCII (Join-Path $logs 'status-download.json')
} finally { Stop-Transcript | Out-Null; if (-not $NoPause) { Read-Host 'Press Enter to close' } }
