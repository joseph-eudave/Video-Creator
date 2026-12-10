# Drama 3 voice engine for the pipeline (called by pipeline/vc.py; no prompts).
# One model load per call: all lines of one lesson x language in one audio.cpp batch.
#
# Narrator consistency: every line is cloned from the CHANNEL anchor of its language
# (library/voices/<lang>/anchor.wav + anchor.txt = its transcript). If that anchor does not
# exist yet, it is generated natively (no reference) from -SeedText and saved there, so every
# later lesson uses the same narrator. Never clone across languages: the accent carries over.
#
#   -Candidates N   write N native narrator takes of -SeedText to <anchor dir>\candidates\ and stop
param(
  [Parameter(Mandatory = $true)][string]$ScriptFile,
  [Parameter(Mandatory = $true)][string]$OutDir,
  [Parameter(Mandatory = $true)][string]$Anchor,
  [Parameter(Mandatory = $true)][string]$StatusFile,
  [Parameter(Mandatory = $true)][string]$Exe,
  [Parameter(Mandatory = $true)][string]$Model,
  [string]$SeedText = '',
  [int]$Seed = 123,
  [int]$CpuExpertLayers = 40,
  [int]$Candidates = 0,
  [double]$Temperature = 1.0,
  [double]$TopP = 0.9,
  [int]$TopK = 4097,
  [int]$MaxTokens = 700
)
$ErrorActionPreference = 'Stop'
$utf8 = New-Object System.Text.UTF8Encoding($false)          # no BOM: audio.cpp reads raw bytes
$logDir = Split-Path $StatusFile -Parent
New-Item -ItemType Directory -Force $logDir, $OutDir | Out-Null
$cliLog = Join-Path $logDir 'drama3-cli.log'
$report = [ordered]@{ engine = 'drama3'; seed = $Seed; cpu_expert_layers = $CpuExpertLayers; anchor = $Anchor }

function Run-Cli([string[]]$cliArgs, [string]$tag) {
  $ErrorActionPreference = 'Continue'                        # PS 5.1: native stderr under Stop aborts
  $t = Measure-Command { & $Exe @cliArgs 2>&1 | ForEach-Object { "$_" } | Tee-Object -Variable cliOut | Out-Host }
  $code = $LASTEXITCODE
  $ErrorActionPreference = 'Stop'
  $cliOut | Out-File -Append -Encoding utf8 $cliLog
  $report[$tag] = [ordered]@{ exit = $code; seconds = [math]::Round($t.TotalSeconds, 1) }
  if ($code -ne 0) { throw "$tag failed (exit $code), see $cliLog" }
}
function Text-Hash([string]$t) {
  $sha = [Security.Cryptography.SHA256]::Create()
  ($sha.ComputeHash([Text.Encoding]::UTF8.GetBytes($t)) | ForEach-Object { $_.ToString('x2') }) -join ''
}

$common = @('--family', 'fish_drama3', '--backend', 'cuda', '--mode', 'offline', '--model', $Model,
            '--max-tokens', "$MaxTokens", '--seed', "$Seed", '--threads', '14',
            '--session-option', "fish_drama3.cpu_expert_layers=$CpuExpertLayers",
            '--session-option', 'fish_drama3.context_length=2048', '--request-option', "top_p=$($TopP.ToString([Globalization.CultureInfo]::InvariantCulture))",
            '--request-option', "temperature=$($Temperature.ToString([Globalization.CultureInfo]::InvariantCulture))", '--request-option', "top_k=$TopK")
# sampling other than the defaults is part of each line's cache key, so changing it re-voices the lines
$sampleTag = if ($Temperature -eq 1.0 -and $TopP -eq 0.9 -and $TopK -eq 4097 -and $MaxTokens -eq 700) { '' } else { "|t$Temperature-p$TopP-k$TopK-m$MaxTokens" }
try {
  foreach ($p in @($Exe, $Model)) { if (-not (Test-Path $p)) { throw "missing $p (run tools\drama3\2-setup.bat)" } }
  $script = Get-Content -Raw -Encoding UTF8 $ScriptFile | ConvertFrom-Json
  $segs = @($script.segments)
  if (-not $SeedText) { $SeedText = $segs[0].narration }
  $anchorDir = Split-Path $Anchor -Parent
  $anchorTxt = [IO.Path]::ChangeExtension($Anchor, '.txt')
  New-Item -ItemType Directory -Force $anchorDir | Out-Null

  if ($Candidates -gt 0) {
    $candDir = Join-Path $anchorDir 'candidates'; New-Item -ItemType Directory -Force $candDir | Out-Null
    $seeds = @($Seed); if ($Candidates -gt 1) { $seeds += @(1..($Candidates - 1) | ForEach-Object { 200 + $_ }) }
    $seq = @{ requests = @($seeds | ForEach-Object { @{ id = "seed-$_"; text = $SeedText; seed = $_ } }) }
    $seqFile = Join-Path $logDir 'candidates.json'
    [IO.File]::WriteAllText($seqFile, ($seq | ConvertTo-Json -Depth 5), $utf8)
    [IO.File]::WriteAllText((Join-Path $candDir 'text.txt'), $SeedText, $utf8)
    Run-Cli (@('--task', 'tts') + $common + @('--request-sequence', $seqFile, '--out-dir', $candDir)) 'candidates'
    $report.candidates = @(Get-ChildItem $candDir -Filter *.wav | ForEach-Object { $_.FullName })
    $report.ok = $true
    return
  }

  # 1. channel anchor for this language
  if (-not (Test-Path $Anchor)) {
    Write-Host "== native narrator anchor (seed $Seed): $Anchor" -ForegroundColor Cyan
    Run-Cli (@('--task', 'tts') + $common + @('--text', $SeedText, '--out', $Anchor)) 'anchor_take'
    [IO.File]::WriteAllText($anchorTxt, $SeedText, $utf8)
    $report.anchor_created = $true
  }
  if (-not (Test-Path $anchorTxt)) { throw "anchor transcript missing: $anchorTxt" }
  $anchorText = ([IO.File]::ReadAllText($anchorTxt, $utf8)).Trim()
  $anchorHash = (Get-FileHash -Algorithm SHA256 $Anchor).Hash.ToLower()

  # 2. lines: identical to the anchor text -> the anchor take itself; others cloned in one batch
  $mf = Join-Path $OutDir 'voice-manifest.json'
  $manifest = @{}
  if (Test-Path $mf) { (Get-Content -Raw $mf | ConvertFrom-Json).PSObject.Properties | ForEach-Object { $manifest[$_.Name] = $_.Value } }
  $batchDir = Join-Path $logDir 'batch'
  if (Test-Path $batchDir) { Remove-Item -Recurse -Force $batchDir }
  New-Item -ItemType Directory -Force $batchDir | Out-Null
  $todo = @(); $copied = @()
  foreach ($seg in $segs) {
    $wav = Join-Path $OutDir "$($seg.id).wav"
    $key = Text-Hash ($seg.narration.Trim() + '|' + $anchorHash + $sampleTag)
    if ((Test-Path $wav) -and $manifest[$seg.id] -eq $key) { continue }
    if ($seg.narration.Trim() -eq $anchorText) {
      Copy-Item -Force $Anchor $wav; $manifest[$seg.id] = $key; $copied += $seg.id; continue
    }
    [IO.File]::WriteAllText((Join-Path $batchDir "$($seg.id).txt"), $seg.narration.Trim(), $utf8)
    $todo += $seg.id
  }
  if ($todo.Count -gt 0) {
    Write-Host "== batch: $($todo -join ', ')" -ForegroundColor Cyan
    Run-Cli (@('--task', 'clon') + $common + @('--voice-ref', $Anchor, '--request-option', "reference_text=$anchorText",
             '--batch-text-dir', $batchDir, '--out-dir', $OutDir,
             '--batch-manifest-out', (Join-Path $logDir 'batch-manifest.json'))) 'batch'
    foreach ($seg in $segs) {
      if ($todo -contains $seg.id) { $manifest[$seg.id] = Text-Hash ($seg.narration.Trim() + '|' + $anchorHash + $sampleTag) }
    }
  }
  $manifest | ConvertTo-Json | Set-Content -Encoding ASCII $mf
  $missing = @($segs | Where-Object { -not (Test-Path (Join-Path $OutDir "$($_.id).wav")) } | ForEach-Object { $_.id })
  if ($missing.Count) { throw "no WAV for: $($missing -join ', ')" }
  $report.generated = $todo; $report.copied_anchor = $copied
  $report.ok = $true
} catch {
  Write-Host "FAILED: $_" -ForegroundColor Red
  $report.ok = $false; $report.message = "$_"
} finally {
  [IO.File]::WriteAllText($StatusFile, ($report | ConvertTo-Json -Depth 4), $utf8)
}
