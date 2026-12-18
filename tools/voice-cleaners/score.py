"""Score every cleaner's output against the original clip and build a blind listening page.

  python score.py --clips clips --out out [--asr small] [--utmos]

For each clip and each tool folder in out/ (and the untouched original) it measures:
  dnsmos_sig/bak/ovrl  Microsoft DNSMOS P.835 (16 kHz): voice quality, background quietness, overall (1-5)
  distillmos           DistillMOS (16 kHz), a small MOS predictor (1-5)
  utmos                UTMOS22 strong (16 kHz), only with --utmos (downloads ~400 MB from GitHub once)
  spk_sim              Resemblyzer cosine similarity to the original: 1.0 = same voice; under ~0.85 = voice changed
  bandwidth_khz        highest frequency the voice still reaches (60 dB under the loudest band); 16 kHz models stop near 8
  floor_db             level of the quietest 10% of 20 ms frames after matching loudness: the hiss in pauses (lower = cleaner)
  lag_ms, len_diff_ms  timing shift and length change against the original (captions and cuts rely on these)
  wer_vs_orig          only with --asr: words that changed between the transcripts of original and output (hallucination check)

Writes out/report.md, out/scores.csv, out/scores.json, and out/blind/ (listen.html, loudness-matched 48 kHz files, key.json).
Note: DNSMOS, DistillMOS and UTMOS listen at 16 kHz, so they cannot hear lost treble; bandwidth_khz and your ears can.

Needs numpy, soundfile, scipy, pyloudnorm, torch, speechmos, distillmos, resemblyzer (+ faster-whisper for --asr).
"""
import argparse
import csv
import html
import json
import random
import re
from math import gcd
from pathlib import Path

import numpy as np
import pyloudnorm as pyln
import soundfile as sf
from scipy.signal import resample_poly, welch, correlate

LISTEN_SR = 48000
LISTEN_LUFS = -20.0


def load(path: Path):
    x, sr = sf.read(str(path), dtype="float32", always_2d=True)
    return x.mean(axis=1), sr


def rs(x, sr, target):
    if sr == target:
        return x.astype(np.float32)
    g = gcd(sr, target)
    return resample_poly(x, target // g, sr // g).astype(np.float32)


def lufs(x, sr):
    pad = max(0, int(0.5 * sr) - len(x))
    v = pyln.Meter(sr).integrated_loudness(np.pad(x, (0, pad)) if pad else x)
    return float(v) if np.isfinite(v) else -70.0


def bandwidth_khz(x, sr):
    f, p = welch(x, sr, nperseg=4096)
    pdb = 10 * np.log10(p + 1e-20)
    sm = np.convolve(pdb, np.ones(9) / 9, mode="same")
    above = np.nonzero(sm > sm.max() - 60)[0]
    return round(float(f[above[-1]]) / 1000, 1) if len(above) else 0.0


def floor_db(x, sr):
    g = 10 ** ((LISTEN_LUFS - lufs(x, sr)) / 20)
    y = x * g
    w = int(0.02 * sr)
    n = len(y) // w
    if n < 10:
        return None
    r = np.sqrt(np.mean(y[: n * w].reshape(n, w) ** 2, axis=1) + 1e-12)
    return round(float(20 * np.log10(np.percentile(r, 10))), 1)


def lag_ms(ref16, y16):
    def env(z):
        w = 160
        n = len(z) // w
        return np.sqrt(np.mean(z[: n * w].reshape(n, w) ** 2, axis=1))
    a, b = env(ref16), env(y16)
    n = min(len(a), len(b))
    if n < 20:
        return None
    a, b = a[:n] - a[:n].mean(), b[:n] - b[:n].mean()
    c = correlate(b, a, mode="full")
    k = int(np.argmax(c)) - (n - 1)
    return int(k * 10)  # 10 ms per envelope step


def words(t):
    return re.sub(r"[^\w\s']", " ", t.lower()).split()


def wer(ref, hyp):
    r, h = words(ref), words(hyp)
    if not r:
        return None
    d = list(range(len(h) + 1))
    for i in range(1, len(r) + 1):
        prev, d[0] = d[0], i
        for j in range(1, len(h) + 1):
            cur = min(d[j] + 1, d[j - 1] + 1, prev + (r[i - 1] != h[j - 1]))
            prev, d[j] = d[j], cur
    return round(d[-1] / len(r), 3)


class Scorers:
    def __init__(self, a):
        import torch
        from speechmos import dnsmos
        import distillmos
        from resemblyzer import VoiceEncoder
        self.torch, self.dnsmos = torch, dnsmos
        self.dmos = distillmos.ConvTransformerSQAModel().eval()
        self.enc = VoiceEncoder(device="cpu", verbose=False)
        self.utmos = None
        if a.utmos:
            self.utmos = torch.hub.load("tarepan/SpeechMOS:v1.2.0", "utmos22_strong", trust_repo=True).eval()
        self.asr = None
        if a.asr:
            from faster_whisper import WhisperModel
            dev = "cuda" if torch.cuda.is_available() else "cpu"
            self.asr = WhisperModel(a.asr, device=dev, compute_type="float16" if dev == "cuda" else "int8")
        self.lang = a.lang

    def embed(self, x16):
        from resemblyzer import preprocess_wav
        return self.enc.embed_utterance(preprocess_wav(x16, source_sr=16000))

    def transcribe(self, x16, lang):
        segs, _ = self.asr.transcribe(x16, language=lang, beam_size=5, vad_filter=False)
        return " ".join(s.text for s in segs).strip()

    def score(self, x, sr, ref=None):
        t = self.torch
        x16 = rs(x, sr, 16000)
        # DNSMOS refuses samples past +-1; a cleaner that overshoots gets clipped here, as a 16-bit export would.
        d = self.dnsmos.run(np.clip(x16, -1.0, 1.0), sr=16000)
        with t.no_grad():
            dm = float(self.dmos(t.from_numpy(x16)[None]).item())
            ut = float(self.utmos(t.from_numpy(x16)[None], 16000).item()) if self.utmos else None
        s = {"dnsmos_sig": round(float(d["sig_mos"]), 3), "dnsmos_bak": round(float(d["bak_mos"]), 3),
             "dnsmos_ovrl": round(float(d["ovrl_mos"]), 3), "distillmos": round(dm, 3),
             "utmos": round(ut, 3) if ut is not None else None,
             "bandwidth_khz": bandwidth_khz(x, sr), "floor_db": floor_db(x, sr)}
        emb = self.embed(x16)
        if ref is not None:
            s["spk_sim"] = round(float(np.dot(emb, ref["emb"]) / (np.linalg.norm(emb) * np.linalg.norm(ref["emb"]))), 3)
            s["lag_ms"] = lag_ms(ref["x16"], x16)
            s["len_diff_ms"] = int(round((len(x16) - len(ref["x16"])) / 16))
            if self.asr is not None and ref.get("text"):
                s["wer_vs_orig"] = wer(ref["text"], self.transcribe(x16, ref["lang"]))
        return s, x16, emb


def mean(vals):
    v = [x for x in vals if x is not None]
    return round(float(np.mean(v)), 3) if v else None


COLS = ["dnsmos_ovrl", "dnsmos_sig", "dnsmos_bak", "distillmos", "utmos", "spk_sim", "bandwidth_khz", "floor_db",
        "wer_vs_orig", "lag_ms"]


def write_blind(out: Path, clips, tools, rng):
    bdir = out / "blind"
    (bdir / "audio").mkdir(parents=True, exist_ok=True)
    key, rows = {}, []
    for c in clips:
        x, sr = load(Path(c["_path"]))
        files = {"original": rs(x, sr, LISTEN_SR)}
        for t in tools:
            p = out / t / f"{c['id']}.wav"
            if p.exists():
                y, ysr = load(p)
                files[t] = rs(y, ysr, LISTEN_SR)
        # same loudness for all, then one shared cut if any would pass -1 dBFS
        gains = {k: 10 ** ((LISTEN_LUFS - lufs(v, LISTEN_SR)) / 20) for k, v in files.items()}
        over = max(np.abs(v).max() * gains[k] for k, v in files.items())
        cut = min(1.0, 10 ** (-1 / 20) / over) if over > 0 else 1.0
        cleaners = [k for k in files if k != "original"]
        rng.shuffle(cleaners)
        labels = {k: chr(65 + i) for i, k in enumerate(cleaners)}
        key[c["id"]] = labels
        sf.write(str(bdir / "audio" / f"{c['id']}_original.wav"), files["original"] * gains["original"] * cut,
                 LISTEN_SR, subtype="PCM_24")
        opts = []
        for k in cleaners:
            name = f"{c['id']}_{labels[k]}.wav"
            sf.write(str(bdir / "audio" / name), files[k] * gains[k] * cut, LISTEN_SR, subtype="PCM_24")
            opts.append((labels[k], name))
        opts.sort()
        rows.append((c, opts))
    (bdir / "key.json").write_text(json.dumps(key, indent=1), encoding="utf-8")

    def row(c, opts):
        cid = html.escape(c["id"])
        cells = "".join(
            f"<div class=opt><b>{L}</b><audio controls preload=none src='audio/{html.escape(n)}'></audio>"
            f"<label><input type=radio name='best_{cid}' value='{L}'> best</label>"
            f"<label><input type=checkbox name='bad_{cid}' value='{L}'> artefact or voice changed</label></div>"
            for L, n in opts)
        return (f"<section><h2>{cid} <small>{html.escape(c['variant'])}, {c['seconds']} s</small></h2>"
                f"<div class=opt><b>Original</b><audio controls preload=none src='audio/{cid}_original.wav'></audio></div>"
                f"{cells}</section>")

    page = f"""<!doctype html><meta charset=utf-8><title>Voice cleaner blind test</title>
<style>body{{font:15px system-ui;max-width:980px;margin:2em auto;padding:0 1em}}section{{border-top:1px solid #ccc;padding:.6em 0}}
.opt{{display:flex;gap:1em;align-items:center;margin:.25em 0}}.opt b{{width:5em}}small{{color:#777;font-weight:normal}}</style>
<h1>Voice cleaner blind test</h1>
<p>Same loudness for every version (-20 LUFS). Use headphones. For each clip pick the one you would publish, and tick any
that has an artefact or sounds like a different voice. Then press Save and keep answers.json in this folder.</p>
{''.join(row(c, o) for c, o in rows)}
<p><button id=save>Save my answers</button></p>
<script>
document.getElementById('save').onclick=()=>{{const a={{}};
document.querySelectorAll('section').forEach(s=>{{const id=s.querySelector('h2').firstChild.textContent.trim();
const b=s.querySelector('input[type=radio]:checked');a[id]={{best:b?b.value:null,
bad:[...s.querySelectorAll('input[type=checkbox]:checked')].map(x=>x.value)}};}});
const u=URL.createObjectURL(new Blob([JSON.stringify(a,null,1)],{{type:'application/json'}}));
const l=document.createElement('a');l.href=u;l.download='answers.json';l.click();}};
</script>"""
    (bdir / "listen.html").write_text(page, encoding="utf-8")
    return bdir


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--clips", default="clips")
    ap.add_argument("--out", default="out")
    ap.add_argument("--asr", help="faster-whisper model name for the hallucination check, e.g. small")
    ap.add_argument("--utmos", action="store_true")
    ap.add_argument("--lang", default=None, help="force a language for ASR; default: from the clip id (c01_en)")
    ap.add_argument("--no-blind", action="store_true")
    ap.add_argument("--seed", type=int, default=3)
    a = ap.parse_args()

    clips_dir, out = Path(a.clips), Path(a.out)
    clips = json.loads((clips_dir / "manifest.json").read_text(encoding="utf-8"))
    for c in clips:
        c["_path"] = str(clips_dir / c["file"])
    tools = sorted(p.name for p in out.iterdir() if (p / "run.json").exists())
    if not tools:
        raise SystemExit(f"No tool results in {out} (run run_cleaner.py first)")
    S = Scorers(a)
    rows = []
    for c in clips:
        x, sr = load(Path(c["_path"]))
        s, x16, emb = S.score(x, sr)
        m = re.match(r"c\d+_([a-z]{2})", c["id"])
        lang = a.lang or (m.group(1) if m else None)
        ref = {"x16": x16, "emb": emb, "lang": lang}
        if S.asr is not None:
            ref["text"] = S.transcribe(x16, lang)
        rows.append({"clip": c["id"], "variant": c["variant"], "tool": "original", **s})
        for t in tools:
            p = out / t / f"{c['id']}.wav"
            if not p.exists():
                continue
            y, ysr = load(p)
            ys, _, _ = S.score(y, ysr, ref)
            rows.append({"clip": c["id"], "variant": c["variant"], "tool": t, **ys})
        print("scored", c["id"])

    keys = ["clip", "variant", "tool"] + COLS + ["len_diff_ms"]
    with open(out / "scores.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=keys, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)

    runs = {t: json.loads((out / t / "run.json").read_text(encoding="utf-8")) for t in tools}
    variants = sorted({r["variant"] for r in rows}, key=lambda v: v != "raw")
    summary = {}
    lines = ["# Voice cleaner comparison", "",
             "Means per tool. Higher is better for the MOS columns and spk_sim; lower floor_db = quieter pauses.",
             "MOS models hear only up to 8 kHz, so read bandwidth_khz too. spk_sim under ~0.85 or wer_vs_orig over ~0.05",
             "means the cleaner changed the voice or the words.", ""]
    for v in variants:
        lines += [f"## Clips: {v}", "", "| tool | " + " | ".join(COLS) + " |", "|---" * (len(COLS) + 1) + "|"]
        for t in ["original"] + tools:
            sel = [r for r in rows if r["tool"] == t and r["variant"] == v]
            if not sel:
                continue
            agg = {k: mean([r.get(k) for r in sel]) for k in COLS}
            summary.setdefault(v, {})[t] = agg
            lines.append(f"| {t} | " + " | ".join("" if agg[k] is None else f"{agg[k]}" for k in COLS) + " |")
        lines.append("")
    lines += ["## Speed and GPU memory (RTX 3070 run)", "",
              "| tool | load s | median RTF | torch peak MB | card peak added MB | out rate |", "|---|---|---|---|---|---|"]
    for t in tools:
        r = runs[t]
        osr = sorted({v.get("out_sr") for v in r.get("clips", {}).values()})
        rtf = r.get("rtf_median", r.get("rtf_incl_load"))
        lines.append(f"| {t} | {r.get('load_seconds', '-')} | {rtf} | {r.get('torch_peak_mb', '-')} | "
                     f"{r.get('card_peak_added_mb', '-')} | {osr} |")
    lines += ["", "RTF = seconds of work per second of audio (under 1 = faster than real time)."]
    (out / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (out / "scores.json").write_text(json.dumps({"summary": summary, "runs": runs, "rows": rows}, indent=1),
                                     encoding="utf-8")
    print("\n".join(lines))
    if not a.no_blind:
        b = write_blind(out, clips, tools, random.Random(a.seed))
        print(f"\nBlind page: {b / 'listen.html'}")


if __name__ == "__main__":
    main()
