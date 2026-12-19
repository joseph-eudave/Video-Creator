# Voice cleaner comparison kit (Firebat)

Runs the same Drama 3 voice takes through Resemble Enhance (full), UniPASE, ClearerVoice MossFormer2_SE_48K and
Stream.FM, then scores them and builds a blind listening page. It does not touch the Video-Creator repo.
The research behind it is in COMPARISON.md.

## Before you start

- In the repo this kit lives in `tools/voice-cleaners/`. Copy this whole folder somewhere outside the
  Video-Creator repo before running it, for example `F:\voice-cleaners`, because setup downloads about 5 GB of
  code, weights and Python environments next to the scripts.
- Free the GPU: close LM Studio, ComfyUI and pause the GUI queue.
- Needs git, the `py` launcher with Python 3.11 and 3.12, and (for Stream.FM only) Microsoft C++ Build Tools.
- Know which python ran Resemble Enhance in the Dec 14 test. That env is reused, because Resemble's pip package
  needs DeepSpeed, which rarely builds on Windows.

## Steps

```powershell
cd F:\voice-cleaners
powershell -ExecutionPolicy Bypass -File .\setup_firebat.ps1 -ResemblePython "C:\path\to\resemble\env\Scripts\python.exe"
powershell -ExecutionPolicy Bypass -File .\run_all.ps1 -VoiceRoot "F:\path\to\Video-Creator\projects"
```

Setup downloads about 5 GB (four torch installs plus weights). Skip a tool with `-SkipStreamFM`, `-SkipUniPASE` or `-SkipClearVoice`.
`run_all.ps1` options: `-Clips 8`, `-Tools resemble_full,unipase` to run a subset, `-Asr ""` to skip the word check,
`-Utmos` to add UTMOS (downloads its code from GitHub the first time), `-KeepClips` to reuse the same clips.

Short on disk or without Python 3.11? `setup_shared.ps1` makes the same environments on Python 3.12 with ONE
shared torch 2.7.1+cu128: `torchbase\` holds junctions to an existing torch install (the Stable Audio 3 venv on
Firebat: torch, torchaudio, torio, functorch, torchgen and their dist-info) and each venv gets a `torchbase.pth`.
Make the junctions first, then run it instead of setup_firebat.ps1 (used on Firebat, 2026-12-18).

## What you get in out\

- `report.md`: one table for the plain takes and one for the takes with 30 dB of added hiss, plus speed and VRAM per tool.
  Columns: DNSMOS (SIG, BAK, OVRL), DistillMOS, speaker similarity to the original, bandwidth in kHz,
  noise floor in dB, timing shift, length change, and word changes against the original (faster-whisper).
- `blind\listen.html`: every clip loudness-matched to -20 LUFS, tools shuffled as A, B, C. Pick the best per clip,
  tick anything that sounds wrong, press Save. Then run `.venv-score\Scripts\python.exe reveal.py --out out`
  to add the unblinded result to report.md.
- `<tool>\`: the cleaned WAVs at each tool's own rate, with `run.json` timings.

The MOS models listen at 16 kHz, so they cannot hear lost treble. That is why bandwidth is its own column:
Stream.FM will score fine on MOS but show 8 kHz there.

## Files

| File | Job |
|---|---|
| setup_firebat.ps1 | one venv per tool, pinned code commits, weight downloads, writes pythons.json |
| run_all.ps1 | picks clips, runs each tool, scores, builds the listening page |
| prepare_clips.py | picks N voice takes (round robin over lessons and languages), trims to 15 s, adds hiss copies |
| run_cleaner.py | runs one tool on every clip, logs seconds, real-time factor and peak VRAM |
| score.py | scores and writes report.md, scores.csv, blind\ |
| reveal.py | joins your blind answers with the key |

## What was tested in the cloud

- prepare_clips.py and score.py ran end to end on sample audio, with fake cleaners that cut to 16 kHz and shift by
  100 ms; the report caught both.
- UniPASE's code imports with the trimmed install used here.
- Stream.FM's command line with Windows paths parses correctly.
- reveal.py joined sample answers with the key correctly.
- Not tested: any real model run and the PowerShell scripts. The cloud has no GPU and cannot download the weights.

## Known quirks

- UniPASE's own `--enable_plc` flag is always on because of a bug in its script; run_cleaner.py calls the model
  directly with packet-loss repair off (use `--plc` to turn it on).
- Stream.FM's inference script needs CUDA and its working folder set to the repo; run_cleaner.py handles both.
- ClearVoice saves weights to `.\checkpoints` under the folder it starts in; the scripts keep that inside `weights\clearvoice`.
