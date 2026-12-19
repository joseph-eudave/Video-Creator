# Same environments as setup_firebat.ps1, made to fit this PC's disk (2026-12-18):
# - Python 3.12 for every venv (no 3.11 on Firebat outside TouchDesigner's copy)
# - ONE copy of torch 2.7.1+cu128 shared through torchbase\ (junctions into the Stable Audio 3 venv) and a
#   torchbase.pth in each venv, instead of a 5 GB torch per venv. Each venv still has its own numpy etc.
#   (its own site-packages comes before the .pth path).
# Resemble Enhance reuses the Dec 14 test's python (-ResemblePython), as in the original script.
param([string]$ResemblePython = "D:\projects\speech-enhance-test\.venv\Scripts\python.exe",
      [switch]$SkipClearVoice, [switch]$SkipUniPASE, [switch]$SkipStreamFM, [switch]$SkipScore)
$ErrorActionPreference = "Continue"
$Root = $PSScriptRoot
$Code = Join-Path $Root "code"; $Weights = Join-Path $Root "weights"; $Base = Join-Path $Root "torchbase"
New-Item -ItemType Directory -Force $Code, $Weights | Out-Null
$Paths = @{}
if (Test-Path (Join-Path $Root "pythons.json")) {
    (Get-Content (Join-Path $Root "pythons.json") -Raw | ConvertFrom-Json).PSObject.Properties | ForEach-Object { $Paths[$_.Name] = $_.Value }
}
$TorchDeps = @("sympy==1.14.0", "networkx", "jinja2", "filelock", "fsspec", "typing_extensions", "setuptools")

function Clone($url, $dir, $commit) {
    if (-not (Test-Path $dir)) { git clone $url $dir }
    git -C $dir fetch --depth 1 origin $commit
    git -C $dir checkout $commit
}
function NewVenv($name) {
    $v = Join-Path $Root $name
    if (-not (Test-Path $v)) { py -3.12 -m venv $v }
    $py = Join-Path $v "Scripts\python.exe"
    & $py -m pip install --upgrade pip | Out-Host
    Set-Content -Path (Join-Path $v "Lib\site-packages\torchbase.pth") -Value $Base -Encoding ascii
    & $py -m pip install @TorchDeps | Out-Host
    & $py -c "import torch; print('$name torch', torch.__version__, 'CUDA', torch.cuda.is_available())" | Out-Host
    return $py
}

if ($ResemblePython) {
    & $ResemblePython -c "import resemble_enhance, torch; print('Resemble Enhance found, CUDA:', torch.cuda.is_available())"
    & $ResemblePython -m pip install soundfile scipy | Out-Null
    $Paths.resemble = $ResemblePython
}

if (-not $SkipClearVoice) {
    $py = NewVenv ".venv-clearvoice"
    & $py -m pip install torchvision==0.22.1 --no-deps --index-url https://download.pytorch.org/whl/cu128
    & $py -m pip install pillow clearvoice==0.1.2 soundfile scipy
    $cw = Join-Path $Weights "clearvoice"; New-Item -ItemType Directory -Force $cw | Out-Null
    Push-Location $cw
    & $py -c "from clearvoice import ClearVoice; ClearVoice(task='speech_enhancement', model_names=['MossFormer2_SE_48K']); print('MossFormer2_SE_48K ready')"
    & $py -c "from clearvoice import ClearVoice; ClearVoice(task='speech_enhancement', model_names=['MossFormerGAN_SE_16K']); ClearVoice(task='speech_super_resolution', model_names=['MossFormer2_SR_48K']); print('GAN_16K + SR_48K ready')"
    Pop-Location
    $Paths.clearvoice = $py
}

if (-not $SkipUniPASE) {
    Clone "https://github.com/xiaobin-rong/unipase.git" (Join-Path $Code "unipase") "857b60ad05d37a2cf6d7a89883ec9fc4fc164b45"
    $py = NewVenv ".venv-unipase"
    & $py -m pip install einops omegaconf numpy scipy soundfile tqdm "huggingface_hub>=0.36"
    & $py -m pip install --no-deps espnet==202511
    $uw = Join-Path $Weights "unipase"
    & $py -c "from huggingface_hub import hf_hub_download as d; [d('Xiaobin-Rong/unipase', f, local_dir=r'$uw') for f in ['config.json','DeWavLM-Omni.pt','Adapter.pt','Vocoder_DWO-L1.pt','PostNet.pt']]; print('UniPASE weights ready')"
    & $py -c "import sys; sys.path.insert(0, r'$(Join-Path $Code 'unipase')'); from models.unipase import UniPASE; print('UniPASE code imports OK')"
    $Paths.unipase = $py
}

if (-not $SkipStreamFM) {
    $sd = Join-Path $Code "streamfm"
    Clone "https://github.com/sp-uhh/streamfm.git" $sd "ab2700c1154acc5c2ce67a5344182028336413f5"
    $py = NewVenv ".venv-streamfm"
    # its torch/torchaudio pins are dropped: the shared torch 2.7.1 is used instead of 2.7.0
    $req = Join-Path $Root "streamfm-requirements.txt"
    Get-Content (Join-Path $sd "requirements.txt") | Where-Object { $_ -notmatch '^\s*(torch|torchaudio|torchvision)\b' -and $_ -notmatch '^\s*--' } | Set-Content $req -Encoding utf8
    & $py -m pip install -r $req
    & $py -m pip install soundfile gdown
    if (-not (Test-Path (Join-Path $sd "checkpoints\streamfm_se_predgen.ckpt"))) {
        & $py -m gdown "https://drive.google.com/drive/folders/1u2QKjGAdxblQVV8-qmifSM9AwhT86LER?usp=sharing" -O (Join-Path $sd "checkpoints") --folder
    }
    $Paths.streamfm = $py
}

if (-not $SkipScore) {
    $py = NewVenv ".venv-score"
    & $py -m pip install numpy soundfile scipy pyloudnorm onnxruntime speechmos distillmos webrtcvad-wheels librosa faster-whisper
    & $py -m pip install --no-deps resemblyzer
    & $py -c "import speechmos, distillmos, resemblyzer, pyloudnorm; print('scoring env OK')"
    $Paths.score = $py
}

$Paths | ConvertTo-Json | Set-Content (Join-Path $Root "pythons.json") -Encoding utf8
Write-Host "pythons.json written"
