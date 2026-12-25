"""Mix the provided location effects to the path in walk.py. No synthesized track."""

from pathlib import Path
import numpy as np, soundfile as sf
from scipy import signal, ndimage
from scipy.interpolate import PchipInterpolator
from walk import STEPS, position, DURATION
from math import atan2, sin, cos, radians, hypot, log10

ROOT = Path(__file__).resolve().parent.parent
S = 48000
N = round(S * DURATION)


def rr(x):
    return round(x * S)


def db(r):
    return 10.0 ** (r / 20.0)


def level(x):
    return 10.0 * np.log10(1e-11 + (x * x).mean())


def adjust(x, to):
    return x * db(float(to - level(x)))


def filt(x, lo, hi=None, n=2):
    for f, ty in [(lo, "highpass"), (hi, "lowpass")]:
        if f:
            x = signal.sosfilt(signal.butter(n, f, ty, fs=S, output="sos").astype("f"), x, axis=0)
    return x


def fade(x, start=0.01, end=0.04):
    i = min(len(x), rr(start))
    j = min(len(x), rr(end))
    if i:
        x[:i] *= np.linspace(0.0, 1.0, i, dtype="f")[:, None] ** 2
    if j:
        x[-j:] *= np.linspace(1.0, 0.0, j, dtype="f")[:, None] ** 2
    return x


def pan(x, v):
    return x * np.sqrt(np.stack([1.0 - v, 1.0 + v], axis=-1).astype("f"))


def width(x, k):
    return (1 - k) * x.mean(1, keepdims=True) + k * x


def retime(x, speed):
    if speed == 1.0:
        return x.copy()
    return signal.resample(x, round(len(x) / speed), axis=0).astype("f")


def control(knots, length=N):
    t, g = zip(*knots)
    env = PchipInterpolator(t, g, extrapolate=False)
    return env(np.clip(np.arange(length) / S, t[0], t[-1])).astype("f")


def smooth_env(x, window, mode="rms"):
    if mode == "rms":
        env = ndimage.uniform_filter1d((x * x).mean(1), rr(window))
        return np.sqrt(np.maximum(0, env))
    return ndimage.maximum_filter1d(np.abs(x).max(1), rr(window))


def tame(x, ms=62, ratio=0.4, floor=-6, ceil=4):
    rms = smooth_env(x, ms * 0.001)
    return x * db(np.clip(ratio * (level(x) - 20 * np.log10(rms + 1.0e-7)), floor, ceil))[:, None]


def limit(x, peak=-1.93, t=0.004):
    p = smooth_env(x, t * 2, mode="pk")
    c = np.minimum(1.0, db(peak) / (p + 1.0e-6))
    g = ndimage.uniform_filter1d(c, rr(0.94 * t * 2))
    h = ndimage.minimum_filter1d(g, rr(0.017), origin=rr(0.008))
    h = ndimage.uniform_filter1d(h, rr(0.029), origin=rr(0.014))
    return x * np.minimum(g, h)[:, None]


def seq(k, schedule):
    x = lib[k]
    out = np.zeros((N, 2), "f")
    for t, start, end, speed, swap, gain, attack, release in schedule:
        cut = retime(x[rr(start) : rr(end)], speed)
        cut = fade(cut, attack, release) * db(gain)
        if swap:
            cut = cut[:, ::-1]
        left = max(0, -rr(t))
        a = max(0, rr(t))
        L = min(N - a, len(cut) - left)
        if L > 0:
            out[a : a + L] += cut[left : left + L]
    return out


def put(x, ts, pan0=0):
    i = rr(ts)
    a = max(0, i)
    L = min(N, i + len(x)) - a
    if L > 0:
        body[a : a + L] += pan(x[a - i : a - i + L], pan0)


def cue(k, ts, start, end, gain, speed=1.0, p=0, hp=70, lp=13000, fa=0.02, fo=0.048, spread=0.88):
    cut = filt(retime(lib[k][rr(start) : rr(end)], speed), hp, lp)
    cut = adjust(fade(width(cut, spread), fa, fo), gain)
    put(cut, ts, p)


def event_score(seed=486):
    rng = np.random.default_rng(seed)

    def rand(a, b):
        return float(rng.uniform(a, b))

    # Coffee saucer, sketchbook and the displacement of the chair.
    cue("china", 0.197, 0.082, 1.39, -40.0, 0.933, -0.176, 320, 8560, 0.021, 0.132)
    cue("cloth", 0.757, 0.365, 1.401, -39.4, 1.04, 0.062, 180, 8740, 0.087, 0.054)
    cue("seat", 2.095, 3.52, 4.532, -30.6, 0.947, -0.23, 69, 7010, 0.048, 0.071)
    cue("seat", 2.331, 2.02, 2.684, -36.1, 0.742, -0.1, 66, 3510)
    cue("cloth", 1.903, 5.964, 7.263, -32.8, 1.105, 0.11, 160, 9470, 0.07, 0.066)
    cue("cloth", 5.712, 2.454, 3.77, -40.1, 1.03, 0.29, 121, 7010)
    cue("cloth", 7.314, 4.58, 5.67, -37.6, 0.83, -0.192, 109, 9320)
    cue("cloth", 10.37, 0.437, 1.472, -40.3, 1.18, -0.27, 178, 6500)
    cue("cloth", 15.3, 6.1, 6.92, -36.8, 1.12, -0.16, 165, 7230)
    cue("cloth", 17.27, 2.623, 3.76, -35.7, 0.975, 0.15, 115, 8480)
    cue("cloth", 20.919, 8.186, 9.057, -38.9, 0.982, 0.32, 109, 7000)
    cue("cloth", 25.55, 4.69, 5.43, -38.5, 1.03, 0.09)
    cue("cloth", 28.924, 0.53, 1.48, -37.8, 1.07, -0.167)
    cue("cloth", 31.812, 6.0, 7.39, -36.8, 0.846, 0.076)
    cue("cloth", 37.706, 2.42, 3.71, -36.7, 1.09, -0.22)
    cue("cloth", 40.932, 4.78, 5.58, -37.0, 0.924, 0.171)
    cue("cloth", 44.652, 0.42, 1.416, -35.2, 0.846, 0.128)
    cue("china", 43.333, 3.214, 3.884, -40.0, 1.02, 0.293, 142, 4560)
    cue("china", 44.225, 4.03, 5.34, -38.9, 1.105, 0.235, 289, 4592)
    strike = [
        1.39,
        2.47,
        3.495,
        4.57,
        5.61,
        6.625,
        7.59,
        8.59,
        9.69,
        10.735,
        11.82,
        12.905,
        13.97,
        15.02,
        15.99,
        17.07,
        18.085,
    ]
    stones = [0.96, 1.93, 2.96, 3.91, 4.91, 5.78, 6.55, 7.33, 8.33, 9.14, 9.96, 10.76, 11.99, 12.59]

    def shuffled(group):
        last = -1
        while True:
            deck = list(rng.permutation(group))
            if last == deck[0]:
                deck = deck[1:] + deck[:1]
            for item in deck:
                yield float(item)
            last = deck[-1]

    heel = shuffled(strike)
    scuff = shuffled(stones)
    for i, t in enumerate(STEPS):
        indoor = t < 8.14 or t > 41.6
        stair = 10.72 < t < 12.51 or 37.97 < t < 39.47
        turning = 18.76 < t < 24.4 or 26.83 < t < 32.24
        p = (-1 if i % 2 == 0 else 1) * rand(0.076, 0.175)
        sp = rand(0.876, 1.085) * (1 if not stair else 0.915)
        rms = (-27.86 if indoor else -27.60) + rand(-2.1, 1.38) + 1.8 * stair - 0.62 * (i % 2)
        rms += -4.51 * turning - 4.12 * (t in [20.03, 21.48, 23.58]) - 2.0 * (t < 3.18 or t >= 44.41)
        ts = t + rand(-0.017, 0.015)
        strike_t = next(heel)
        if t not in [20.03, 21.48, 27.18, 29.54, 31.59]:
            cue(
                "walk",
                ts - 0.041 / sp,
                strike_t - 0.052,
                strike_t + 0.279,
                rms,
                sp,
                p,
                rand(55, 82),
                rand(4980, 8840) if indoor else rand(7100, 12500),
                0.012,
                0.058,
                0.56,
            )
        if rand(0, 1) < (0.48 if indoor else 0.77) or turning or stair:
            g = next(scuff)
            ss = rand(0.756, 1.07)
            offset = rand(0.031, 0.121) if rng.random() > 0.269 else rand(-0.147, -0.037)
            sc = rms + rand(-9.95, -4.5) + 4.6 * turning - 1.6 * indoor
            cue(
                "grit",
                ts + offset - 0.154 / ss,
                g - 0.153,
                g + 0.172,
                sc,
                ss,
                p * 1.3,
                rand(177, 370),
                rand(6950, 12750),
                0.031,
                0.051,
                0.85,
            )


def room(x, o):
    # Early returns from plaster and stone. All returns are copies of actual cues.
    ref = filt(x, 124, 5180)
    out = x.copy()
    for i, (ms, l, r, level0) in enumerate(
        [
            (11, 0, 1, 0.129),
            (17, 1, 0, 0.165),
            (27, 1, 0, 0.081),
            (34, 0, 1, 0.084),
            (43, 1, 0, 0.052),
            (67, 0, 1, 0.052),
            (88, 0, 1, 0.036),
            (109, 1, 0, 0.028),
            (131, 0, 1, 0.012),
        ]
    ):
        k = rr(ms * 0.001)
        out[k:] += (ref[:-k] if l == 0 else ref[:-k, ::-1]) * (level0 * (1.0 - o[:-k, None] * 0.69))
    return out


def air(o):
    # Outside sounds travel through the open door, then become unobstructed.
    g = filt(lib["garden"], 37, 13100)
    g = tame(g, 188, 0.64, -8.0, 2.4)
    birds = seq(
        "songbirds",
        [
            (-3.41, 0, 21.6, 1.03, False, -2.0, 0.26, 1.7),
            (13.34, 0, 21.77, 0.93, True, 0, 1.59, 1.56),
            (32.22, 3.14, 21.8, 1.073, False, -2.0, 1.54, 1.6),
        ],
    )
    birds = tame(filt(birds, 341, 12780), 140, 0.306, -4.0, 2.53)
    wind = seq(
        "wind",
        [
            (-0.89, 1.0, 14.8, 0.988, False, -2, 0.28, 1.44),
            (8.15, 0.71, 14.41, 1.073, True, -0.91, 1.6, 1.07),
            (12.747, 0, 14.08, 1.068, False, -5.5, 2.22, 1.21),
            (19.85, 0.13, 14.921, 0.912, True, 0.0, 1.34, 1.43),
            (32.01, 0.71, 14.74, 1.02, False, 0.0, 1.61, 1.6),
            (43.51, 3.16, 8.0, 0.933, True, -1.2, 1.5, 0.16),
        ],
    )
    wind = tame(filt(wind, 117, 14320), 89, 0.32, -4.4, 2.7)
    wa = control(
        [
            (0, -9.0),
            (7, -3.0),
            (12, 1.0),
            (14, -3.0),
            (18, 0.124),
            (20, 3.43),
            (22.84, 8.36),
            (24.3, 4.88),
            (26.5, 0.24),
            (30, 2.0),
            (33, -1.1),
            (37, 2.1),
            (43, -7.3),
        ]
    )
    ba = control(
        [
            (0, 0.6),
            (4.0, -0.21),
            (8.5, -1.0),
            (12.76, 1.3),
            (16, -0.72),
            (18, -0.4),
            (20, 1.0),
            (22, -0.68),
            (24.66, 0.42),
            (27.88, 2.3),
            (30.0, 2.86),
            (32.1, 2.74),
            (34.5, -0.35),
            (38, -1.64),
            (44.0, -1.0),
        ]
    )
    a = (
        adjust(width(g, 0.815), -26.35)
        + adjust(width(birds, 0.80), -29.67) * db(ba[:, None])
        + adjust(width(wind, 0.78), -33.67) * db(wa[:, None])
    )
    lo = filt(a, 0, 3325)
    shell = lo + (a - lo) * (0.334 + 0.666 * o[:, None])
    # Sheltered lows of the trees and the soft rumble that surrounds a phone mic.
    shell += (
        0.73
        * signal.sosfilt(signal.butter(2, 168, fs=S, output="sos").astype("f"), shell[::-1], axis=0)[::-1]
    )
    return shell * db(-5.33 * (1 - o[:, None]))


def water(o):
    w = seq(
        "fountain",
        [
            (-7.83, 0, 22.9, 0.89, True, 0.0, 0.2, 1.04),
            (14.8, 0, 22.9, 1.038, False, 0.0, 1.42, 1.03),
            (35.23, 0.31, 16.0, 0.934, True, 0.0, 1.27, 1.0),
        ],
    )
    close = adjust(width(tame(filt(w, 119, 11840), 67, 0.535), 0.71), -25.43)
    mids = filt(close, 0, 5348)
    far = filt(mids, 0, 2640)
    pts = []
    for j in range(461):
        t = 0.1 * j
        (x, y, z), ang, _, _ = position(t)
        dx, dy = -2.65 - x, 7.22 - y
        az = atan2(dx, dy) - radians(ang[0])
        d = hypot(dx, dy)
        pts.append(
            (
                t,
                0.614 * sin(az) * min(1.0, 5.0 / d),
                -16.5 * log10(d / 1.96) - 1.3 * (1.0 - cos(az)),
                min(1, max(0.0, (6.1 - d) / 4.25)),
            )
        )
    pp, gg, near = [control([(row[0], row[i]) for row in pts]) for i in (1, 2, 3)]
    signal0 = far + (mids - far) * o[:, None] + (close - mids) * near[:, None]
    return pan(signal0, pp) * db((gg - 3.0 * (1 - o))[:, None])


def load(k):
    x, fs = sf.read(ROOT / "sound" / (k + ".flac"), dtype="float32", always_2d=True)
    assert fs == S
    return x


if __name__ == "__main__":
    lib = {
        k: load(k)
        for k in ["garden", "fountain", "songbirds", "wind", "seat", "china", "cloth", "walk", "grit"]
    }
    body = np.zeros((N, 2), "f")
    o = control(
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
    event_score()
    direct = room(body, o)
    breeze = air(o)
    spring = water(o)
    mix = direct + breeze + spring
    for a in [direct, breeze, spring, mix]:
        print("dB RMS %.2f, peak %.2f dBFS" % (level(a), 20 * np.log10(abs(a).max())))
    mix = fade(limit(filt(mix, 38) * db(1.13)), 0.032, 0.138)
    sf.write(ROOT / "sound" / "foley.wav", mix, S, subtype="PCM_24")
