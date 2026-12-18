# One-time setup on Firebat (Windows, RTX 3070). Run from this folder in PowerShell:
#   powershell -ExecutionPolicy Bypass -File .\setup_firebat.ps1 -ResemblePython "<python that already runs Resemble Enhance>"
#
# Makes one Python environment per cleaner, because their pinned libraries clash
# (ClearVoice needs numpy < 2, UniPASE's code was written for numpy 2, Stream.FM pins torch 2.7.0):
#   .venv-clearvoice  ClearerVoice (pip package clearvoice 0.1.2) + MossFormer2_SE_48K weights
#   .venv-unipase     UniPASE code at a pinned commit + its 4 checkpoints from Hugging Face
#   .venv-streamfm    Stream.FM code at a pinned commit + its checkpoints from the authors' Google Drive
#   .venv-score       scoring: DNSMOS, DistillMOS, Resemblyzer, pyloudnorm (+ faster-whisper for the word check)
# Resemble Enhance is NOT reinstalled: pass the python that already ran it in the Dec 14 test (-ResemblePython).
# Its pip package pulls DeepSpeed, which is hard to build on Windows; -InstallResemble tries anyway.
#
# Nothing here touches the Video-Creator repo. Needs: git, the py launcher with Python 3.11 and 3.12,
# and the Microsoft C++ Build Tools (Stream.FM's pesq and pyroomacoustics compile on install).
param(
    [string]$ResemblePython = "",
    [switch]$InstallResemble,
    [switch]$SkipClearVoice,
    [switch]$SkipUniPASE,
    [switch]$SkipStreamFM,
    [switch]$SkipScore,
    [string]$TorchIndex = "https://download.pytorch.org/whl/cu128"
)
$ErrorActionPreference = "Stop"
$Root = $PSScriptRoot
$Code = Join-Path $Root "code"
$Weights = Join-Path $Root "weights"
New-Item -ItemType Directory -Force $Code, $Weights | Out-Null
$Paths = @{}

function Clone($url, $dir, $commit) {
    if (-not (Test-Path $dir)) { git clone $url $dir }
    git -C $dir fetch --depth 1 origin $commit
    git -C $dir checkout $commit
}
function NewVenv($name, $pyver) {
    $v = Join-Path $Root $name
    if (-not (Test-Path $v)) { py -$pyver -m venv $v }
    $py = Join-Path $v "Scripts\python.exe"
    & $py -m pip install --upgrade pip | Out-Null
    return $py
}

# ---------------------------------------------------------------- Resemble Enhance (baseline)
if ($ResemblePython) {
    & $ResemblePython -c "import resemble_enhance, torch; print('Resemble Enhance found, CUDA:', torch.cuda.is_available())"
    & $ResemblePython -m pip install soundfile scipy | Out-Null
    $Paths.resemble = $ResemblePython
} elseif ($InstallResemble) {
    $py = NewVenv ".venv-resemble" "3.11"
    & $py -m pip install torch==2.7.1 torchaudio==2.7.1 --index-url $TorchIndex
    & $py -m pip install resemble-enhance soundfile scipy
    $Paths.resemble = $py
} else {
    Write-Warning "No -ResemblePython given: the Resemble Enhance baseline will be skipped. Pass the python that ran it on Dec 14."
}

# ---------------------------------------------------------------- ClearerVoice-Studio
if (-not $SkipClearVoice) {
    $py = NewVenv ".venv-clearvoice" "3.11"
    & $py -m pip install torch==2.7.1 torchaudio==2.7.1 torchvision==0.22.1 --index-url $TorchIndex
    & $py -m pip install clearvoice==0.1.2 soundfile scipy
    $cw = Join-Path $Weights "clearvoice"
    New-Item -ItemType Directory -Force $cw | Out-Null
    Push-Location $cw
    # downloads alibabasglab/MossFormer2_SE_48K (and the two models for the optional chain) into .\checkpoints
    & $py -c "from clearvoice import ClearVoice; ClearVoice(task='speech_enhancement', model_names=['MossFormer2_SE_48K']); print('MossFormer2_SE_48K ready')"
    & $py -c "from clearvoice import ClearVoice; ClearVoice(task='speech_enhancement', model_names=['MossFormerGAN_SE_16K']); ClearVoice(task='speech_super_resolution', model_names=['MossFormer2_SR_48K']); print('GAN_16K + SR_48K ready')"
    Pop-Location
    $Paths.clearvoice = $py
}

# ---------------------------------------------------------------- UniPASE
if (-not $SkipUniPASE) {
    Clone "https://github.com/xiaobin-rong/unipase.git" (Join-Path $Code "unipase") "857b60ad05d37a2cf6d7a89883ec9fc4fc164b45"
    $py = NewVenv ".venv-unipase" "3.12"
    & $py -m pip install torch==2.7.1 torchaudio==2.7.1 --index-url $TorchIndex
    & $py -m pip install einops omegaconf numpy scipy soundfile tqdm "huggingface_hub>=0.36"
    # UniPASE only uses two small torch-only files from espnet; the full espnet install pulls compilers' worth of extras
    & $py -m pip install --no-deps espnet==202511
    $uw = Join-Path $Weights "unipase"
    & $py -c "from huggingface_hub import hf_hub_download as d; [d('Xiaobin-Rong/unipase', f, local_dir=r'$uw') for f in ['config.json','DeWavLM-Omni.pt','Adapter.pt','Vocoder_DWO-L1.pt','PostNet.pt']]; print('UniPASE weights ready')"
    & $py -c "import sys; sys.path.insert(0, r'$(Join-Path $Code 'unipase')'); from models.unipase import UniPASE; print('UniPASE code imports OK')"
    $Paths.unipase = $py
}

# ---------------------------------------------------------------- Stream.FM
if (-not $SkipStreamFM) {
    $sd = Join-Path $Code "streamfm"
    Clone "https://github.com/sp-uhh/streamfm.git" $sd "ab2700c1154acc5c2ce67a5344182028336413f5"
    $py = NewVenv ".venv-streamfm" "3.11"
    & $py -m pip install -r (Join-Path $sd "requirements.txt") --extra-index-url https://download.pytorch.org/whl/cu128
    & $py -m pip install soundfile   # torchaudio 2.7 on Windows needs a file backend
    if (-not (Test-Path (Join-Path $sd "checkpoints\streamfm_se_predgen.ckpt"))) {
        & $py -m gdown "https://drive.google.com/drive/folders/1u2QKjGAdxblQVV8-qmifSM9AwhT86LER?usp=sharing" -O (Join-Path $sd "checkpoints") --folder
    }
    foreach ($f in "streamfm_se_predgen.ckpt", "streamfm_se_predictor.ckpt") {
        if (-not (Test-Path (Join-Path $sd "checkpoints\$f"))) { Write-Warning "Stream.FM checkpoint missing: checkpoints\$f (download it from the Google Drive folder in its README by hand)" }
    }
    $Paths.streamfm = $py
}

# ---------------------------------------------------------------- scoring
if (-not $SkipScore) {
    $py = NewVenv ".venv-score" "3.11"
    & $py -m pip install torch==2.7.1 torchaudio==2.7.1 --index-url $TorchIndex
    & $py -m pip install numpy soundfile scipy pyloudnorm onnxruntime speechmos distillmos webrtcvad-wheels librosa faster-whisper
    & $py -m pip install --no-deps resemblyzer   # its webrtcvad needs a compiler; webrtcvad-wheels above is the same module prebuilt
    & $py -c "import speechmos, distillmos, resemblyzer, pyloudnorm; print('scoring env OK')"
    $Paths.score = $py
}

$Paths | ConvertTo-Json | Set-Content (Join-Path $Root "pythons.json") -Encoding utf8
Write-Host ""
Write-Host "Saved the python of each environment to pythons.json. Next: run_all.ps1 -VoiceRoot <Video-Creator projects folder>"
