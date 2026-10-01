from __future__ import annotations

import wave
from functools import lru_cache
from pathlib import Path

import numpy as np


def waveform(path: Path) -> dict:
    stat = path.stat()
    return _read_peaks(str(path.resolve()), stat.st_mtime_ns, stat.st_size)


@lru_cache(maxsize=8)
def _read_peaks(path: str, modified: int, size: int) -> dict:
    """Small full-song overview; never send the full PCM recording to draw a waveform."""
    with wave.open(path, "rb") as reader:
        if reader.getsampwidth() != 2:
            raise ValueError("波形需要 16-bit PCM 音频。")
        frames, rate = reader.getnframes(), reader.getframerate()
        bins = min(800, frames)
        peaks = []
        for index in range(bins):
            count = (index + 1) * frames // bins - index * frames // bins
            samples = np.frombuffer(reader.readframes(count), dtype="<i2").astype(np.float32)
            peaks.append(round(float(np.max(np.abs(samples))) / 32768, 4) if samples.size else 0.0)
        return {"duration_sec": frames / rate, "peaks": peaks}
