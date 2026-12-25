"""Inspect the projected centre lines of the ten water jets for transmission errors."""

import sys, math
import numpy as np
from pathlib import Path
from walk import position
import OpenEXR as exr


def read(path):
    return exr.File(str(path)).channels()["RGB"].pixels


G, FX, FY = -0.43, -2.65, 7.22


def arcs():
    pts = []
    for j in range(4):
        a = j * math.pi * 0.5 + 0.33
        for t in np.linspace(0.09, 0.985, 31):
            h = 1.179 + 0.008 * t - 0.78 * t * t
            r = 0.486 + 0.379 * t
            pts.append(
                (
                    FX + r * math.cos(a) + 0.008 * math.sin(a),
                    FY + r * math.sin(a) - 0.008 * math.cos(a),
                    G + h,
                )
            )
    for j in range(6):
        a = math.tau * j / 6 + 0.193
        for t in np.linspace(0.22, 0.96, 19):
            h = 1.698 + 0.581 * t - 1.14 * t * t
            r = 0.026 + 0.34 * t
            pts.append((FX + r * math.cos(a), FY + r * math.sin(a), G + h))
    return np.array(pts)


PTS = arcs()


def project(t, pts, margin=0.0):
    p, (a, b, roll), _, ev = position(t)
    a, b, r = np.deg2rad([a, b, roll])
    dx, dy, dz = (pts - np.array(p)).T
    x = dx * np.cos(a) - dy * np.sin(a)
    y = dx * np.sin(a) + dy * np.cos(a)
    z = y * np.cos(b) + dz * np.sin(b)
    yr = dz * np.cos(b) - y * np.sin(b)
    u = (x * np.cos(r) + yr * np.sin(r)) * 0.60555556 / (z + 1.0e-8) + 0.5
    v = (x * np.sin(r) - yr * np.cos(r)) * 0.60555556 / (z + 1.0e-8) + 0.28125
    mask = (z > 0.11) & (u > margin) & (u < 1 - margin) & (v > margin) & (v < 0.5625 - margin)
    return u[mask], v[mask]


def probe(im, u, v):
    h, w = im.shape[:2]
    if not len(u):
        return np.zeros((0, 4))
    x = np.clip((u * w).astype("i"), 2, w - 3)
    y = np.clip((v * w).astype("i"), 2, h - 3)
    yx = im[y, x].astype("f")
    vals = np.einsum("ik,k->i", yx, [0.22, 0.70, 0.08])
    k = min(2, max(1, round(w / 934)))
    q = np.stack(
        [np.mean(im[y + dy, x + dx].astype("f"), 1) for dx in range(-k, k + 1) for dy in range(-k, k + 1)]
    )
    return np.stack([vals, q.min(0), q.max(0), np.median(q, axis=0)], axis=1)


def window(seq, start, last, wd="render", log=True):
    records = []
    for f in range(start, last + 1):
        t = (f - 1) / 30
        u, v = project(t, PTS)
        if len(u) < 4:
            continue
        path = Path(wd, seq, "%.4d.exr" % f)
        if not path.is_file():
            continue
        a = read(path)
        probes = probe(a, u, v)
        d = probes[:, 0]
        m = probes[:, 1]
        vals = [
            f,
            len(d),
            sum(d < 0.002) / len(d),
            sum(m < 0.0015) / len(d),
            sum(d < 0.006) / len(d),
            *np.percentile(d, [15, 50, 85]),
        ]
        records.append(vals)
        if log:
            print("%4d %3d %.3f %.3f %.3f %.5f %.5f %.5f" % tuple(vals), flush=True)
    return np.array(records)


# The fountain is visible only in these windows. The first glimpse through
# the door is too small and partly hidden by the jamb to drive a repair.
def suspect(measure):
    f, n, dark, near, low, lo, mid, high = measure
    if n < 12:
        return False
    return bool(
        (dark > 0.06 and lo < 0.0059 and mid < 0.019)
        or (low > 0.29 and mid < 0.015 and lo < 0.005)
        or (dark > 0.28 and lo < 0.0015)
    )


def inspect(seq, folder="render", intervals=((208, 362), (402, 478), (900, 1026)), only=None):
    bad = []
    for a, b in intervals:
        if only is not None:
            batches = [(f, f) for f in only if a <= f <= b]
        else:
            batches = [(a, b)]
        for start, last in batches:
            for r in window(seq, start, last, folder, False):
                if suspect(r):
                    bad.append(int(r[0]))
    return bad


def ranges(frames):
    spans = []
    for f in sorted(set(frames)):
        if spans and f == spans[-1][1] + 1:
            spans[-1][1] = f
        else:
            spans.append([f, f])
    return ",".join("%d:%d" % (a, b) for a, b in spans)


if __name__ == "__main__":
    seq = sys.argv[1]
    if len(sys.argv) > 2:
        rows = window(seq, int(sys.argv[2]), int(sys.argv[3]), log=False)
        bad = [int(r[0]) for r in rows if suspect(r)]
        print("Inspected", len(rows), "frames")
    else:
        bad = inspect(seq)
    print("Flagged", len(bad), ranges(bad))
