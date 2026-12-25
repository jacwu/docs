import numpy as np, cv2, sys, glob
from pathlib import Path
from walk import position
import OpenEXR as exr


def meter(v):
    y = cv2.cvtColor(v, cv2.COLOR_RGB2GRAY)
    # values at five image quantiles
    c = (v.mean((0, 1)) * 255).astype(int)
    r = np.percentile(y, [0.5, 5, 25, 50, 75, 95, 99.7]) * 255
    return f"RGB %3d %3d %3d / " % tuple(c) + " ".join("%3d" % i for i in r)


def reference(p):
    cap = cv2.VideoCapture(p)
    for i in range(1380):
        cap.grab()
        if i % 30 == 0:
            a, frame = cap.retrieve()
            print("ref %3d" % int(i // 30), meter(frame[:, :, ::-1].astype("f") / 255))


def raw(p):
    for f in sorted(Path("render", p).glob("[0-9]*.exr")):
        t = (int(f.stem) - 1) / 30
        ev = position(t)[3]
        a = exr.File(str(f)).channels()["RGB"].pixels.astype("f")
        a *= 2**ev
        y = cv2.cvtColor(a, cv2.COLOR_RGB2GRAY)
        print(
            f.name,
            "ev %.2f" % ev,
            np.round(np.log2(np.percentile(y, [0.5, 5, 25, 50, 75, 95, 99.7, 100]) + 0.0001), 2),
            (y > 6).sum(),
        )


if __name__ == "__main__":
    if sys.argv[1].endswith(".mp4"):
        reference(sys.argv[1])
    else:
        raw(sys.argv[1])
