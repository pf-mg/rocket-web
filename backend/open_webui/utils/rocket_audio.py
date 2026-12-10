"""Audio probing and conversion with PyAV (Rocket).

Replaces the upstream pydub calls, which shell out to the ``ffmpeg`` and
``ffprobe`` programs. PyAV ships the FFmpeg libraries inside its wheel (it is
already a dependency of faster-whisper), so the image needs no ffmpeg binary.
"""
import logging
from typing import Optional

import av

log = logging.getLogger(__name__)


def _audio_stream(container):
    for stream in container.streams:
        if stream.type == "audio":
            return stream
    raise ValueError("no audio stream")


def probe_format(file_path: str) -> Optional[str]:
    """Return "mp4", "ogg" or "webm" when the file needs conversion, else None.

    Same rules as the upstream ``get_audio_format``: AAC in an mp4 container,
    any Ogg file, any Matroska/WebM file. Unreadable files return None.
    """
    try:
        with av.open(file_path) as container:
            fmt = container.format.name
            stream = _audio_stream(container)
            codec = stream.codec_context.name
            tag = str(getattr(stream, "codec_tag", "") or "")
    except Exception as e:  # unreadable or not audio: nothing to convert
        log.debug(f"probe_format: {e}")
        return None
    if codec == "aac" and tag == "mp4a":
        return "mp4"
    if fmt == "ogg":
        return "ogg"
    if fmt == "matroska,webm":
        return "webm"
    return None


def _transcode(src: str, dst: str, fmt: str, codec: str, rate=None, layout=None, bit_rate=None):
    with av.open(src) as inp:
        ist = _audio_stream(inp)
        with av.open(dst, "w", format=fmt) as out:
            ost = out.add_stream(codec, rate=rate or ist.codec_context.sample_rate or 48000)
            ctx = ost.codec_context
            if layout:
                ctx.layout = layout
            elif ist.codec_context.layout:
                ctx.layout = ist.codec_context.layout
            if bit_rate:
                ctx.bit_rate = bit_rate
            resampler = av.AudioResampler(
                format=ctx.codec.audio_formats[0].name if ctx.format is None else ctx.format.name,
                layout=ctx.layout.name,
                rate=ctx.sample_rate,
            )
            for frame in inp.decode(ist):
                frame.pts = None
                for rf in resampler.resample(frame):
                    for packet in ost.encode(rf):
                        out.mux(packet)
            for rf in resampler.resample(None):
                for packet in ost.encode(rf):
                    out.mux(packet)
            for packet in ost.encode(None):
                out.mux(packet)


def to_wav(src: str, dst: str) -> None:
    """Decode any supported audio file and write 16-bit PCM WAV."""
    _transcode(src, dst, "wav", "pcm_s16le")


def to_compressed_opus(src: str, dst: str) -> None:
    """Mono, 16 kHz, 32 kbit/s Opus in Ogg (same settings as upstream)."""
    codec = "libopus" if "libopus" in av.codecs_available else "opus"
    _transcode(src, dst, "ogg", codec, rate=16000, layout="mono", bit_rate=32000)
