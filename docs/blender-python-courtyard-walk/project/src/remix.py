"""Garden soundscape. Work only from the three ambient source tracks and the new music master."""

import json, subprocess
from tempfile import TemporaryDirectory
from pathlib import Path
import numpy as np, soundfile as sf
from scipy import signal

HERE = Path(__file__).resolve().parents[1] / "sound"
import mix as m


def loud(path):
    c = subprocess.run(
        [
            "ffmpeg",
            "-nostdin",
            "-hide_banner",
            "-nostats",
            "-i",
            str(path),
            "-af",
            "loudnorm=I=-24:TP=-3:LRA=8:print_format=json",
            "-f",
            "null",
            "-",
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    return json.loads(c.stderr[c.stderr.rfind("{") : c.stderr.rfind("}") + 1])


def dbmov(x, points):
    return x * m.db(m.control(points)[:, None])


def describe(mixname, x):
    print(
        mixname,
        "RMS and peak",
        round(float(m.level(x)), 1),
        round(float(20 * np.log10(abs(x).max())), 1),
        "sec by sec RMS",
    )
    print(
        np.round(10 * np.log10(1e-11 + np.mean(x.reshape(-1, m.S, 2) ** 2, axis=(1, 2))), 0).astype(int)
    )


def ease_chirps(x):
    # Soften conspicuous calls without dimming the garden between them.
    sos = signal.butter(2, [1650, 5900], fs=m.S, btype="bandpass", output="sos")
    hi = signal.sosfiltfilt(sos, x, axis=0).astype("f")
    env = m.smooth_env(hi, 0.094)
    att = np.clip((20 * np.log10(env + 1e-10) + 47.0) * 0.51, 0.0, 6.5)
    att = m.ndimage.uniform_filter1d(att, m.rr(0.079))
    return x + hi * (m.db((-1.1 - att)[:, None]) - 1.0)


def compose():
    m.lib = {k: m.load(k) for k in ("garden", "wind", "fountain")}
    o = m.control(
        [
            (0, 0.0),
            (4.0, 0.091),
            (6.1, 0.206),
            (7.9, 0.431),
            (9.5, 0.85),
            (11.36, 1.0),
            (37.57, 1.0),
            (39.6, 0.71),
            (41.73, 0.25),
            (42.97, 0.046),
            (45.88, 0.071),
        ]
    )
    g = m.tame(m.filt(m.lib["garden"], 78, 8900), 195, 0.46, -6, 2.0)
    g = ease_chirps(m.adjust(m.width(g, 0.83), -32.15))
    wind = m.seq(
        "wind",
        [
            (5.7, 1.6, 13.9, 1.05, True, -4, 3, 2.8),
            (15.7, 2.5, 14.1, 0.95, False, 0, 2.1, 3),
            (27, 1.9, 14, 0.99, True, -5, 3, 3.6),
        ],
    )
    wind = m.tame(m.filt(wind, 97, 5480), 136, 0.63, -12, 0.75)
    wind = m.adjust(m.width(wind, 0.78), -44.2)
    # Remove isolated twig and leaf transients in the breeze near the lemon tree.
    wind = m.limit(wind, peak=-23.9, t=0.006)
    space = g + wind
    lo = m.filt(space, 0, 2820)
    air = (lo + (space - lo) * (0.47 + 0.53 * o[:, None])) * m.db(-3.0 * (1 - o[:, None]))
    air = dbmov(
        air,
        [
            (0, 0.15),
            (5, -0.4),
            (11, -1.55),
            (17, -0.7),
            (22, -0.62),
            (29, -0.15),
            (35, -0.6),
            (40, 0.0),
            (43, 0.35),
            (45.9, 1.1),
        ],
    )
    water = m.filt(m.water(o), 125, 6050)
    water = m.tame(water, 228, 0.18, -3, 1.35) * m.db(-11.35)
    water = m.limit(water, peak=-21.75, t=0.005)
    # Keep natural phrasing and pitch, easing only the opening and the last prominent note.
    score, s = sf.read(HERE / "piano.flac", dtype="float32", always_2d=True)
    assert s == m.S and score.shape == (m.N, 2)
    score = m.width(m.filt(score, 48), 0.94)
    score = m.tame(score, 512, 0.32, -3.0, 2.35)
    score = m.adjust(score, -30.0)
    score = dbmov(
        score,
        [
            (0, -2.8),
            (1.65, -2.5),
            (3.6, -1.05),
            (6, 0.05),
            (11, 0.0),
            (14.7, 0.8),
            (18, 0.05),
            (22, -0.5),
            (26, 0.68),
            (31, 0),
            (35, 0.7),
            (37.6, -0.9),
            (39, 0.0),
            (42, 0.0),
            (43.6, -23.0),
            (46, -90.0),
        ],
    )
    air = m.fade(air, 0.405, 1.34)
    water = m.fade(water, 0.405, 1.62)
    score = m.fade(score, 0.53, 2.4)
    bed = air + water
    mix = score + bed
    with TemporaryDirectory(dir=HERE) as tmp:
        pre = Path(tmp) / "premix.wav"
        sf.write(pre, mix, m.S, subtype="FLOAT")
        gain = -24.6 - float(loud(pre)["input_i"])
    print("master gain", gain)
    mult = m.db(gain)
    for k, x in [("air", air), ("water", water), ("nature", bed), ("music", score), ("final", mix)]:
        x = x * mult
        describe(k, x)
        assert np.isfinite(x).all() and np.abs(x).max() < 0.81
        if k == "final":
            sf.write(HERE / "film.wav", x, m.S, subtype="PCM_24")
    print(loud(HERE / "film.wav"))


if __name__ == "__main__":
    compose()
