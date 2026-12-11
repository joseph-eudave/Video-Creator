# Drama 3 voice for a project, one model load for all lines (audio.cpp batch mode).
#   voice.ps1 -Lang en            English  : script.json    -> voice\sNN.wav
#   voice.ps1 -Lang es            Spanish  : script.es.json -> voice\es\sNN.wav
#   -SkipExisting                 keep lines already generated
#   -Only s03                     one line
#   -Candidates 5                 make 5 native narrator candidates for -Lang into voice\<lang>\candidates\ and stop
# Each language has its OWN native narrator anchor, so every line keeps a native accent:
#   en -> voice\s01.wav (approved take)      other -> voice\<lang>\anchor.wav
# Lines are cloned from their language's anchor. A missing anchor is generated natively (no reference).
# Cloning across languages (e.g. Spanish lines from the English anchor) carries the English accent.
param(
  [string]$Project = (Join-Path (Split-Path (Split-Path $PSScriptRoot -Parent) -Parent) 'projects\fourier-30s'),
  [ValidatePattern('^[a-z]{2}$')][string]$Lang = 'en',
  [string]$Only = '',
  [switch]$SkipExisting,
  [int]$CpuExpertLayers = 40,
  [int]$Seed = 123,
  [int]$Candidates = 0,
  [switch]$NoPause
)
$ErrorActionPreference = 'Stop'
$logs  = Join-Path $PSScriptRoot 'logs'
$projects = if ($env:VC_PROJECTS) { $env:VC_PROJECTS } else { Split-Path (Split-Path (Split-Path $PSScriptRoot -Parent) -Parent) -Parent }
$exe   = Join-Path $projects 'audio.cpp\build\windows-cuda-release\bin\audiocpp_cli.exe'
$model = Join-Path $projects 'models\Drama-3-GGUF\drama-3-backbone-8bit-experts-Q3_K_S.gguf'
$utf8  = New-Object System.Text.UTF8Encoding($false)   # no BOM: the CLI reads the bytes as-is
Start-Transcript -Path (Join-Path $logs "voice-$Lang.log") -Force | Out-Null
$report = [ordered]@{ lang = $Lang; model = 'drama-3 Q3_K_S (Jmica/Drama-3-GGUF)'; licence = 'fish-audio-community-1.0';
                      cpu_expert_layers = $CpuExpertLayers; seed = $Seed }

function Run-Cli([string[]]$cliArgs, [string]$tag) {
  $mon = Start-Job { $max = 0; while ($true) { $m = [int](nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits); if ($m -gt $max) { $max = $m; Set-Content $using:logs\vram_peak.txt $max }; Start-Sleep 1 } }
  $ErrorActionPreference = 'Continue'   # PS 5.1: piped native stderr under 'Stop' aborts on the first warning
  $t = Measure-Command { & $exe @cliArgs 2>&1 | ForEach-Object { "$_" } | Tee-Object -Variable cliOut | Out-Host }
  $code = $LASTEXITCODE
  $ErrorActionPreference = 'Stop'
  Stop-Job $mon; Remove-Job $mon
  $cliOut | Out-File -Append -Encoding utf8 (Join-Path $logs "voice-cli-$Lang.log")
  $peak = [int]((Get-Content (Join-Path $logs 'vram_peak.txt') -ErrorAction SilentlyContinue) | Select-Object -First 1)
  Remove-Item (Join-Path $logs 'vram_peak.txt') -ErrorAction SilentlyContinue
  $report[$tag] = [ordered]@{ exit = $code; seconds = [math]::Round($t.TotalSeconds, 1); vram_peak_mib = $peak }
  if ($code -ne 0) { throw "$tag failed (exit $code) - see logs\voice-cli-$Lang.log" }
}

function Text-Hash([string]$t) { $sha = [Security.Cryptography.SHA256]::Create(); ($sha.ComputeHash([Text.Encoding]::UTF8.GetBytes($t)) | ForEach-Object { $_.ToString('x2') }) -join '' }
function Read-Manifest([string]$dir) { $f = Join-Path $dir 'voice-manifest.json'; $h = @{}; if (Test-Path $f) { (Get-Content -Raw $f | ConvertFrom-Json).PSObject.Properties | ForEach-Object { $h[$_.Name] = $_.Value } }; $h }
function Write-Manifest([string]$dir, $h) { $h | ConvertTo-Json | Set-Content -Encoding ASCII (Join-Path $dir 'voice-manifest.json') }

$common = @('--family', 'fish_drama3', '--backend', 'cuda', '--mode', 'offline', '--model', $model,
            '--max-tokens', '700', '--seed', "$Seed", '--threads', '14',
            '--session-option', "fish_drama3.cpu_expert_layers=$CpuExpertLayers",
            '--session-option', 'fish_drama3.context_length=2048', '--request-option', 'top_p=0.9')
try {
  foreach ($p in @($exe, $model)) { if (-not (Test-Path $p)) { throw "missing $p - run 2-setup.bat first" } }
  $en = Get-Content -Raw -Encoding UTF8 (Join-Path $Project 'script.json') | ConvertFrom-Json
  $scriptFile = if ($Lang -eq 'en') { 'script.json' } else { "script.$Lang.json" }
  $script = Get-Content -Raw -Encoding UTF8 (Join-Path $Project $scriptFile) | ConvertFrom-Json
  $voiceDir = Join-Path $Project 'voice'
  $outDir = if ($Lang -eq 'en') { $voiceDir } else { Join-Path $voiceDir $Lang }
  New-Item -ItemType Directory -Force $outDir | Out-Null
  $manifest = Read-Manifest $outDir

  # 1. this language's native narrator anchor
  $s01 = $script.segments | Where-Object { $_.id -eq 's01' }
  $anchorText = $s01.narration
  $anchor = if ($Lang -eq 'en') { Join-Path $voiceDir 's01.wav' } else { Join-Path $outDir 'anchor.wav' }

  if ($Candidates -gt 0) {
    # several native takes of line s01 with different seeds, one model load; the owner picks one
    $candDir = Join-Path $outDir 'candidates'; New-Item -ItemType Directory -Force $candDir | Out-Null
    $seeds = @($Seed); if ($Candidates -gt 1) { $seeds += @(1..($Candidates - 1) | ForEach-Object { 200 + $_ }) }
    $seq = @{ requests = @($seeds | ForEach-Object { @{ id = "seed-$_"; text = $anchorText; seed = $_ } }) }
    $seqFile = Join-Path $logs "candidates-$Lang.json"
    [IO.File]::WriteAllText($seqFile, ($seq | ConvertTo-Json -Depth 5), $utf8)
    Write-Host "== $Lang narrator candidates: seeds $($seeds -join ', ')" -ForegroundColor Cyan
    Run-Cli (@('--task', 'tts') + $common + @('--request-sequence', $seqFile, '--out-dir', $candDir)) 'candidates'
    $report.candidates = @(Get-ChildItem $candDir -Filter *.wav | ForEach-Object { $_.Name })
    $report.ok = $true
    Write-Host "CANDIDATES OK ($Lang): $candDir" -ForegroundColor Green
    return
  }

  if (-not (Test-Path $anchor)) {
    Write-Host "== $Lang native anchor (no reference, seed $Seed)" -ForegroundColor Cyan
    Run-Cli (@('--task', 'tts') + $common + @('--text', $anchorText, '--out', $anchor)) 'anchor'
  }
  $anchorHash = (Get-FileHash -Algorithm SHA256 $anchor).Hash.ToLower()
  $report.anchor = $anchor
  # a non-English s01 is the anchor take itself
  if ($Lang -ne 'en') {
    $s01Out = Join-Path $outDir 's01.wav'
    if ($manifest['s01'] -ne $anchorHash -or -not (Test-Path $s01Out)) { Copy-Item -Force $anchor $s01Out }
    $manifest['s01'] = $anchorHash
  } elseif (-not $manifest['s01']) { $manifest['s01'] = $anchorHash }

  # 2. every other line in one batch, cloned from this language's anchor.
  #    A line is current only if its text AND the anchor are unchanged.
  $batchDir = Join-Path $logs "batch-$Lang"
  if (Test-Path $batchDir) { Remove-Item -Recurse -Force $batchDir }
  New-Item -ItemType Directory -Force $batchDir | Out-Null
  $todo = @()
  foreach ($seg in $script.segments) {
    if ($Only -and $seg.id -ne $Only) { continue }
    if ($seg.id -eq 's01') { continue }                                # the anchor take
    $out = Join-Path $outDir "$($seg.id).wav"
    $key = Text-Hash ($seg.narration + '|' + $anchorHash)
    # English lines made before per-language anchors stored the text-only hash: still valid (same anchor)
    if ($Lang -eq 'en' -and $manifest[$seg.id] -eq (Text-Hash $seg.narration)) { $manifest[$seg.id] = $key }
    if ($SkipExisting -and (Test-Path $out) -and $manifest[$seg.id] -eq $key) {
      Write-Host "== $($seg.id): up to date, skipping"; continue }
    [IO.File]::WriteAllText((Join-Path $batchDir "$($seg.id).txt"), $seg.narration, $utf8)
    $todo += $seg.id
  }
  if ($todo.Count -gt 0) {
    Write-Host "== $Lang batch: $($todo -join ', ')  (voice from $anchor)" -ForegroundColor Cyan
    Run-Cli (@('--task', 'clon') + $common + @('--voice-ref', $anchor, '--request-option', "reference_text=$anchorText",
             '--batch-text-dir', $batchDir, '--out-dir', $outDir,
             '--batch-manifest-out', (Join-Path $logs "manifest-$Lang.json"))) 'batch'
  }
  foreach ($seg in $script.segments) { if ($todo -contains $seg.id) { $manifest[$seg.id] = Text-Hash ($seg.narration + '|' + $anchorHash) } }
  Write-Manifest $outDir $manifest
  $report.generated = $todo
  $missing = @($script.segments | Where-Object { -not (Test-Path (Join-Path $outDir "$($_.id).wav")) } | ForEach-Object { $_.id })
  if ($missing.Count) { throw "no WAV for: $($missing -join ', ')" }
  $report.ok = $true
  Write-Host "VOICE OK ($Lang): $outDir" -ForegroundColor Green
} catch {
  Write-Host "FAILED: $_" -ForegroundColor Red
  $report.ok = $false; $report.message = "$_"
} finally {
  $report | ConvertTo-Json -Depth 4 | Set-Content -Encoding ASCII (Join-Path $logs "status-voice-$Lang.json")
  Stop-Transcript | Out-Null
  if (-not $NoPause) { Read-Host 'Press Enter to close' }
}
