# Runs the whole comparison on Firebat after setup_firebat.ps1:
#   powershell -ExecutionPolicy Bypass -File .\run_all.ps1 -VoiceRoot "<path to Video-Creator>\projects"
# Free the GPU first (LM Studio, ComfyUI, the GUI queue). Every cleaner runs on the same clips, one after another.
param(
    [Parameter(Mandatory = $true)][string]$VoiceRoot,   # Video-Creator projects folder, or any folder of TTS .wav files
    [int]$Clips = 8,
    [string]$Tools = "resemble_full,clearvoice_se48,unipase,streamfm_se",   # also: resemble_denoise, clearvoice_gan16_sr48
    [string]$Asr = "small",      # faster-whisper model for the changed-words check; "" to skip
    [switch]$Utmos,              # also score with UTMOS22 (downloads its code and ~400 MB from GitHub on first use)
    [switch]$KeepClips           # reuse clips\ from an earlier run
)
$ErrorActionPreference = "Stop"
$Root = $PSScriptRoot
Set-Location $Root
$P = Get-Content (Join-Path $Root "pythons.json") -Raw | ConvertFrom-Json
$Out = Join-Path $Root "out"
$ClipDir = Join-Path $Root "clips"

if (-not $KeepClips -or -not (Test-Path (Join-Path $ClipDir "manifest.json"))) {
    & $P.score prepare_clips.py --src $VoiceRoot --n $Clips --out $ClipDir
    if ($LASTEXITCODE) { throw "prepare_clips failed" }
}

$cw = @("--weights", (Join-Path $Root "weights\clearvoice"))
$map = @{
    resemble_full         = @{ env = "resemble";   args = @() }
    resemble_denoise      = @{ env = "resemble";   args = @() }
    clearvoice_se48       = @{ env = "clearvoice"; args = $cw }
    clearvoice_gan16_sr48 = @{ env = "clearvoice"; args = $cw }
    unipase               = @{ env = "unipase";    args = @("--repo", (Join-Path $Root "code\unipase"), "--weights", (Join-Path $Root "weights\unipase")) }
    streamfm_se           = @{ env = "streamfm";   args = @("--repo", (Join-Path $Root "code\streamfm")) }
}
$failed = @()
foreach ($t in $Tools.Split(",")) {
    $t = $t.Trim()
    if (-not $map.ContainsKey($t)) { Write-Warning "unknown tool $t"; continue }
    $envName = $map[$t].env
    $extra = $map[$t].args
    $py = $P.$envName
    if (-not $py) { Write-Warning "skipping $t (no $envName environment in pythons.json)"; continue }
    Write-Host "`n=== $t ===" -ForegroundColor Cyan
    & $py (Join-Path $Root "run_cleaner.py") --tool $t --clips $ClipDir --out $Out @extra
    if ($LASTEXITCODE) { Write-Warning "$t failed (exit $LASTEXITCODE); the others still run"; $failed += $t }
}

$scoreArgs = @("score.py", "--clips", $ClipDir, "--out", $Out)
if ($Asr) { $scoreArgs += @("--asr", $Asr) }
if ($Utmos) { $scoreArgs += "--utmos" }
& $P.score @scoreArgs
if ($failed) { Write-Warning ("These cleaners failed: " + ($failed -join ", ")) }
Write-Host "`nReport: $Out\report.md"
Write-Host "Listen: $Out\blind\listen.html  (then: $($P.score) reveal.py --out out)"
