"""Look for unlit animated surfaces in Cycles linear frames before applying the tone curve."""

from pathlib import Path
import numpy as np
import cv2
import OpenEXR as exr
import sys
from watercheck import ranges


def measure(path):
    a = exr.File(str(path)).channels()["RGB"].pixels
    h, w = a.shape[:2]
    if w * 9 != h * 16 or not np.isfinite(a).all():
        return [int(path.stem), w, -1, -1]
    # A failed deforming mesh receives exactly zero radiance over a contiguous area.
    # Ordinary dark areas and deep crevices still receive some indirect light.
    if a.dtype == np.float16:
        dark = np.bitwise_or.reduce(a.view("uint16"), axis=2) == 0
    else:
        dark = np.max(np.abs(a), axis=2) == 0
    count = int(np.count_nonzero(dark))
    peak = 0
    if count > 10:
        _, _, stats, _ = cv2.connectedComponentsWithStats(dark.astype("uint8"))
        peak = int(np.max(stats[1:, cv2.CC_STAT_AREA]))
    return [int(path.stem), w, count, peak]


def suspect(row):
    frame, w, n, cc = row
    return (
        n < 0
        or cc > max(24, round(125 * (w / 1920.0) ** 2))
        or n > max(160, round(675 * (w / 1920.0) ** 2))
    )


def inspect(seq, folder="render", only=None, verbose=False):
    cv2.setNumThreads(1)
    files = Path(folder) / seq
    selected = (
        sorted(files.glob("[0-9]*.exr")) if only is None else [files / ("%04d.exr" % i) for i in only]
    )
    flagged = []
    for path in selected:
        if not path.is_file():
            continue
        try:
            row = measure(path)
        except (RuntimeError, OSError, ValueError, KeyError):
            row = [int(path.stem), 0, -1, -1]
        if verbose:
            print("%04d %4d %7d %7d" % tuple(row), flush=True)
        if suspect(row):
            flagged.append(int(path.stem))
    return flagged


if __name__ == "__main__":
    seq = sys.argv[1]
    only = None if len(sys.argv) < 4 else range(int(sys.argv[2]), int(sys.argv[3]) + 1)
    bad = inspect(seq, only=only, verbose="--verbose" in sys.argv)
    print("Unlit or damaged frames:", len(bad), ranges(bad))
