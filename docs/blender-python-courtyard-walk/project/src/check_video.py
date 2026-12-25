"""Check the encoded track against our own mixed WAV at camera and footstep markers."""

import json, subprocess
from pathlib import Path
import soundfile as sf
import numpy as np
from scipy.signal import correlate
from walk import STEPS
from encode import verify
import argparse

rate = 48000
times = sorted(
    set(
        [0.24, 2.46, 8.10, 14.86, 21.94, 31.9, 38.47, 41.63, 45.79]
        + STEPS
        + [i / 10 for i in range(2, 459)]
    )
)


def view(x, t):
    return x[round(rate * (t - 0.129)) : round(rate * (t + 0.156))]


def align(frame, source):
    # Search through three video frames of possible AAC delay in either direction.
    m = rate // 10
    b = source[m:-m]
    # Compare waveform shape at equal energy. A louder neighbouring piano note
    # can win the raw dot product even if two recordings are perfectly aligned.
    xx = frame.astype("float64")
    bb = b.astype("float64")
    y = correlate(xx, bb, mode="valid", method="fft")
    ec = np.r_[0.0, np.cumsum(xx * xx)]
    norm = np.sqrt(np.maximum(ec[len(bb) :] - ec[: -len(bb)], 1.0e-20) * np.dot(bb, bb))
    k = int((y / norm).argmax())
    u = frame[k : k + len(b)]
    R = np.dot(u, b) / np.sqrt(float(np.dot(u, u) * np.dot(b, b)))
    return k - m, R


def check(path, mix):
    verify(path, 1380)
    reference, fs = sf.read(mix, always_2d=True, dtype="float32")
    assert fs == rate and reference.shape == (46 * rate, 2)
    p = json.loads(
        subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-show_entries",
                "stream=codec_type,start_time,duration,sample_rate,channels",
                "-of",
                "json",
                path,
            ]
        )
    )
    v, a = p["streams"]
    assert (
        float(v["start_time"]) == float(a["start_time"]) == 0
        and float(v["duration"]) == float(a["duration"]) == 46
    )
    assert int(a["sample_rate"]) == rate and a["channels"] == 2
    raw = subprocess.check_output(
        [
            "ffmpeg",
            "-nostdin",
            "-loglevel",
            "error",
            "-xerror",
            "-i",
            path,
            "-map",
            "0:a",
            "-f",
            "f32le",
            "-",
        ]
    )
    s = np.frombuffer(raw, dtype="<f4").reshape(-1, 2)
    pad = len(s) - len(reference)
    assert 0 <= pad < 1024
    s = s[: len(reference)]
    assert np.isfinite(s).all() and abs(s).max() < 1.0
    d = np.array([[align(view(s[:, i], t), view(reference[:, i], t)) for i in (0, 1)] for t in times])
    print(Path(path).name, "time 0–46 s, 2 x 48 kHz, %d AAC padding samples" % pad)
    print(
        "Cue windows",
        len(times),
        "x 2 channels, min/median/max correlation",
        np.round(np.percentile(d[:, :, 1], [0, 50, 100]), 5),
        "range of sample delays",
        int(d[:, :, 0].min()),
        int(d[:, :, 0].max()),
    )
    for f in [0.0, 8.0, 14.0, 16.5, 21.5, 32.0, 36.0, 38.0, 41.0, 43.0, 45.0]:
        r = s[int(f * rate) : int((f + 1) * rate)]
        lv = 10 * np.log10((r * r).mean(axis=0))
        common = 10 * np.log10((r.mean(axis=1) ** 2).mean())
        print("%4.1fs RMS L/R/mono %.2f %.2f %.2f dB" % (f, *lv, common))
    for j in np.where((np.max(abs(d[:, :, 0]), axis=1) >= 8) | (np.min(d[:, :, 1], axis=1) < 0.91))[0][
        :10
    ]:
        print("Investigate", times[j], d[j])
    assert np.max(abs(d[:, :, 0])) < 8 and d[:, :, 1].min() > 0.91
    print("Spatial and timing checks passed.", flush=True)


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description="解码全片，检查帧率、时间戳和 AAC 相对 WAV 的延迟。")
    parser.add_argument("video", type=Path, nargs="?", default=root.parent / "media" / "limonaia.mp4")
    parser.add_argument("--wav", type=Path, default=root / "sound" / "film.wav")
    args = parser.parse_args()
    check(args.video, args.wav)
