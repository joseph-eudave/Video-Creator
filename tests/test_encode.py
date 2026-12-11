"""Video encoder choice: NVENC at high quality when configured and usable, else libx264 as before."""
import subprocess

from core import encode


def _arg(args, flag):
    return args[args.index(flag) + 1]


def test_no_config_keeps_libx264_with_the_callers_preset():
    assert encode.video_args(None, "ffmpeg", x264_preset="veryfast") == \
        ["-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p"]


def test_libx264_configured_never_probes_the_gpu(monkeypatch):
    monkeypatch.setattr(encode, "nvenc_works", lambda f: (_ for _ in ()).throw(AssertionError("probed")))
    args = encode.video_args({"encode": {"video": "libx264"}}, "ffmpeg")
    assert _arg(args, "-c:v") == "libx264"


def test_nvenc_uses_the_high_quality_settings(monkeypatch):
    monkeypatch.setattr(encode, "nvenc_works", lambda f: True)
    args = encode.video_args({"encode": {"video": "h264_nvenc"}}, "ffmpeg")
    assert _arg(args, "-c:v") == "h264_nvenc"
    assert _arg(args, "-preset") == "p7" and _arg(args, "-tune") == "hq"
    assert _arg(args, "-rc") == "vbr" and _arg(args, "-cq") == "19"
    assert _arg(args, "-pix_fmt") == "yuv420p"


def test_nvenc_falls_back_to_libx264_and_says_so(monkeypatch):
    monkeypatch.setattr(encode, "nvenc_works", lambda f: False)
    said = []
    args = encode.video_args({"encode": {"video": "h264_nvenc"}}, "ffmpeg", said.append, x264_preset="veryfast")
    assert _arg(args, "-c:v") == "libx264" and _arg(args, "-preset") == "veryfast"
    assert said and "libx264" in said[0]


def test_probe_is_false_when_ffmpeg_is_missing_or_fails(monkeypatch):
    encode.nvenc_works.cache_clear()
    assert encode.nvenc_works("no-such-ffmpeg-here.exe") is False

    def fails(*a, **k):
        return subprocess.CompletedProcess(a, 1)
    monkeypatch.setattr(encode.subprocess, "run", fails)
    encode.nvenc_works.cache_clear()
    assert encode.nvenc_works("ffmpeg-that-fails") is False
    encode.nvenc_works.cache_clear()


def test_encoder_is_in_the_mix_cache_key():
    assert encode.wanted({"encode": {"video": "h264_nvenc"}}) == "h264_nvenc"
    assert encode.wanted({}) == "libx264"
