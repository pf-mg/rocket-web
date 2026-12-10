"""Audio probing and conversion with PyAV (no ffmpeg program needed)."""
import math
import sys
import wave
from pathlib import Path

import pytest

av = pytest.importorskip("av")

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "backend"))
from open_webui.utils import rocket_audio  # noqa: E402


def _tone(path: Path, fmt: str, codec: str, seconds=1.0, rate=48000):
    with av.open(str(path), "w", format=fmt) as out:
        st = out.add_stream(codec, rate=rate, layout="stereo")
        ctx = st.codec_context
        fmt_name = ctx.format.name if ctx.format else ctx.codec.audio_formats[0].name
        n = int(seconds * rate)
        frame_size = ctx.frame_size or 1024
        import numpy as np

        t = np.arange(n) / rate
        samples = (0.3 * np.sin(2 * math.pi * 440 * t)).astype("float32")
        stereo = np.stack([samples, samples])
        frame = av.AudioFrame.from_ndarray(stereo, format="fltp", layout="stereo")
        frame.sample_rate = rate
        resampler = av.AudioResampler(format=fmt_name, layout="stereo", rate=rate, frame_size=frame_size)
        for rf in resampler.resample(frame) + resampler.resample(None):
            for p in st.encode(rf):
                out.mux(p)
        for p in st.encode(None):
            out.mux(p)
    return path


@pytest.fixture
def samples(tmp_path):
    pytest.importorskip("numpy")
    opus = "libopus" if "libopus" in av.codecs_available else "opus"
    return {
        "wav": _tone(tmp_path / "a.wav", "wav", "pcm_s16le"),
        "mp4": _tone(tmp_path / "a.m4a", "mp4", "aac"),
        "ogg": _tone(tmp_path / "a.ogg", "ogg", opus),
        "webm": _tone(tmp_path / "a.webm", "webm", opus),
    }


@pytest.mark.parametrize("kind,expected", [("wav", None), ("mp4", "mp4"), ("ogg", "ogg"), ("webm", "webm")])
def test_probe_format_matches_upstream_rules(samples, kind, expected):
    assert rocket_audio.probe_format(str(samples[kind])) == expected


def test_probe_format_unreadable_file_is_none(tmp_path):
    bad = tmp_path / "x.wav"
    bad.write_bytes(b"not audio at all")
    assert rocket_audio.probe_format(str(bad)) is None


@pytest.mark.parametrize("kind", ["mp4", "ogg", "webm"])
def test_to_wav_produces_pcm16(samples, tmp_path, kind):
    dst = tmp_path / f"{kind}-out.wav"
    rocket_audio.to_wav(str(samples[kind]), str(dst))
    with wave.open(str(dst)) as w:
        assert w.getsampwidth() == 2
        assert 0.8 < w.getnframes() / w.getframerate() < 1.3


def test_compressed_opus_is_mono_16k(samples, tmp_path):
    dst = tmp_path / "c.opus"
    rocket_audio.to_compressed_opus(str(samples["wav"]), str(dst))
    with av.open(str(dst)) as c:
        st = next(s for s in c.streams if s.type == "audio")
        assert st.codec_context.name == "opus"
        assert st.codec_context.channels == 1
    assert dst.stat().st_size < samples["wav"].stat().st_size


def test_audio_router_does_not_use_pydub():
    src = (Path(__file__).resolve().parents[2] / "backend/open_webui/routers/audio.py").read_text(encoding="utf-8")
    assert "from pydub" not in src and "import pydub" not in src
