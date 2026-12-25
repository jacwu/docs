"""Scene-referred phone-camera finish: exposure metering, local contrast, lens PSF, grain."""

import numpy as np, cv2
import OpenEXR as exr, time, os, sys, json, math
from scipy.interpolate import PchipInterpolator
from pathlib import Path
from functools import lru_cache
from walk import make, position, smooth
from meters import meter

cv2.setNumThreads(4)
# Signed stops after iris, picture luminance at each stop.
knot = [-16, -12, -10, -9, -8, -7, -6, -5, -4, -3, -2, -1, 0, 1, 2, 3, 5, 8]
out = [5, 6, 7.5, 10, 14, 21, 31.4, 46.1, 68.1, 99, 138, 184, 220, 240, 250, 254, 255, 255]
slope = PchipInterpolator(knot, np.array(out) / 255.0)
lut = slope(np.linspace(-16, 8, 24577)).astype("f")
trim = make(
    [
        (0, 1.655),
        (1.55, 1.66),
        (2.17, 1.56),
        (2.62, 1.05),
        (3.39, 0.524),
        (4.92, 0.56),
        (6.49, 0.873),
        (7.55, 0.754),
        (8.22, 0.761),
        (9.61, 0.364),
        (10.5, 0.195),
        (12.45, -0.063),
        (13.46, 0.294),
        (14.79, 1.01),
        (15.46, 0.97),
        (16.26, 0.46),
        (17.08, 0.157),
        (18.02, 0.407),
        (18.88, -0.019),
        (19.81, 0.186),
        (20.78, -0.095),
        (21.9, -0.345),
        (23.2, -0.397),
        (24.69, -0.488),
        (25.54, -0.462),
        (26.36, 0.186),
        (27, 0.527),
        (28, 0.786),
        (29.38, 1.117),
        (30.51, 1.168),
        (31.8, 1.233),
        (33.5, 1.074),
        (34.91, 0.8),
        (36.9, 0.669),
        (38.6, 0.753),
        (39.74, 0.79),
        (40.57, 0.863),
        (41.68, 1.109),
        (42.6, 1.048),
        (43.61, 0.907),
        (45.4, 0.808),
        (46, 0.796),
    ]
)
within = make(
    [
        (0, 1.0),
        (5.8, 0.945),
        (7.96, 0.321),
        (9.03, 0.0),
        (36, 0.0),
        (40.6, 0.285),
        (42.2, 0.91),
        (43.7, 1.0),
        (46, 1.0),
    ]
)


def sun_xy(t):
    # Project the solar direction through the camera's rotation, including its roll.
    a, b, r = np.deg2rad(position(t)[1])
    d, e = np.deg2rad([31.75, 28.03711])
    x = np.sin(d - a) * np.cos(e)
    y = np.cos(b) * np.sin(e) - np.sin(b) * np.cos(d - a) * np.cos(e)
    z = np.cos(b) * np.cos(d - a) * np.cos(e) + np.sin(b) * np.sin(e)
    if z <= 0:
        return 4.0, 4.0
    return float((x * np.cos(r) + y * np.sin(r)) * 21.8 / 18 / z), float(
        (x * np.sin(r) - y * np.cos(r)) * 21.8 / 18 / z
    )


def read(path):
    a = exr.File(str(path)).channels()["RGB"].pixels
    return a.astype("f")


def gray(a):
    return cv2.transform(a, np.array([[0.224, 0.692, 0.084]], "f"))


def col(v):
    return v[:, :, None]


def smblur(x, sigma, down=8):
    h, w = x.shape[:2]
    a = cv2.resize(x, ((w + down // 2) // down, (h + down // 2) // down), interpolation=cv2.INTER_AREA)
    a = cv2.GaussianBlur(a, (0, 0), max(0.6, sigma / down))
    return cv2.resize(a, (w, h), interpolation=cv2.INTER_LINEAR)


@lru_cache(None)
def imageplane(h, w):
    x, y = np.meshgrid(np.linspace(-1, 1, w, dtype="f"), np.linspace(-h / w, h / w, h, dtype="f"))
    r = x**2 + y**2
    return x, y, r, 1 - r * (0.089 + r * 0.044)


def glint(raw, t):
    h, w = raw.shape[:2]
    x, y = sun_xy(t)
    if abs(x) > 1.044 or abs(y) > h / w + 0.045:
        return (x, y, 0.0)
    s = w / 1920
    cx, cy = (x + 1) * w * 0.5, (y * w + h) * 0.5
    zone = 0.024 * w
    l = max(0, int(cx - zone))
    r = min(w, int(cx + zone + 1))
    u = max(0, int(cy - zone))
    d = min(h, int(cy + zone + 1))
    if l >= r or u >= d:
        return (x, y, 0.0)
    # Ignore bright cloud and high-contrast sunlit stone. Use the true irradiance
    # of the tiny visible portion of sky, weighted toward the disc centre.
    g = gray(raw[u:d, l:r])
    xx, yy = np.meshgrid(np.arange(l, r, dtype="f") + 0.5 - cx, np.arange(u, d, dtype="f") + 0.5 - cy)
    q = np.maximum(0.0, g - 3.66) * np.exp((-1.0 / (0.0138 * w) ** 2) * (xx * xx + yy * yy))
    L = float(q.sum())
    if L < 1e-6:
        return (x, y, 0.0)
    xx0 = x + 0.61 * float((xx * q).sum() / L) * 2 / w
    yy0 = y + 0.61 * float((yy * q).sum() / L) * 2 / w
    amount = (1 - math.exp(-L / (2838 * s * s))) ** 0.705
    return (xx0, yy0, amount)


def flare(a, src):
    x, y, amp = src
    if amp < 0.001:
        return a
    h, w = a.shape[:2]
    xs, ys, r, _ = imageplane(h, w)
    lobe = np.sqrt((xs - x) ** 2 + (ys - y) ** 2)
    v = amp * (0.177 * np.exp(-lobe * 4.19) + 0.70 * np.exp(-lobe * 11.2) + 1.714 * np.exp(-lobe * 31))
    a = a + col(v) * np.array([1, 0.863, 0.578], "f")
    if amp > 0.04:
        rr = (xs + x * 0.793) ** 2 + (ys + y * 0.793) ** 2
        a += (
            col(np.exp(-rr * 3420))
            * (amp * smooth((amp - 0.04) / 0.159))
            * np.array([0.0056, 0.032, 0.026], "f")
        )
    return a


def expose(raw, t, offset=0, debug=False, src=None):
    h, w = raw.shape[:2]
    s = w / 1920.0
    x, y, r, vig = imageplane(h, w)
    ev = position(t)[3] + trim(t)[0] + offset
    wi = within(t)[0]
    wb = np.array([0.974 - 0.033 * wi, 1.021, 1.03 + 0.092 * wi], "f")
    a = np.maximum(raw, 0) * col(vig) * wb * 2**ev
    a = flare(a, glint(raw, t) if src is None else src)
    yy = gray(a)
    # Lens scatter from windows and the bright sky.
    source = np.minimum(np.maximum(0.0, yy - 1.06), 6.4)
    gl = (
        0.069 * smblur(source, 16 * s, 4)
        + 0.049 * smblur(source, 67 * s, 12)
        + 0.022 * smblur(source, 178 * s, 24)
    )
    a += col(gl) * np.array([1, 0.94, 0.859], "f")
    Y = gray(a)
    ly = np.log2(Y + 0.00009)
    # Soft local highlight compression. Exposure is a smooth function of the walk, never set per frame.
    small = smblur(ly, 19.0 * s, 5)
    large = smblur(ly, 112.0 * s, 16)
    grey = ly + np.clip(-0.157 * (large + 2.51), -0.44, 0.91) + np.clip((ly - small) * 0.066, -0.17, 0.16)
    z = lut[np.clip((grey * 1024 + 16384).astype(np.int32), 0, 24576)]
    z1 = np.maximum(z, 0.002)
    chroma = np.clip(a / col(Y + 0.000033), 0, 6.8)
    # Apply a film-like partial hue-preserving shoulder, with warm whites and a cooler toe.
    sat = 0.889 - 0.32 * np.maximum(z1 - 0.68, 0) * 2.8 - 0.027 * wi
    # Blue skies and fired tiles are prone to phone oversaturation.
    sat -= np.clip((chroma[:, :, 2] - chroma[:, :, 1]) * 0.116, 0.0, 0.118)
    sat -= np.clip((chroma[:, :, 0] - chroma[:, :, 1]) * 0.038, 0.0, 0.079)
    rgb0 = np.sqrt(chroma + 0.001)
    rgb = 1 + col(sat) * (rgb0 - 1)
    rgb += col(1 - gray(rgb))
    result = rgb * col(z1)
    peak = result.max(2)
    compress = (
        1.0
        - np.clip((peak - 0.907) / (peak - z1 + 0.0002), 0, 1)
        * np.clip((peak - 0.923) * 3.4, 0, 1)
        * 0.86
    )
    result = col(z1) + col(compress) * (result - col(z1))
    result += col(np.maximum(0.0, 0.46 - z1)) * np.array([0.002, 0.004, 0.012], "f")
    return np.clip(result, 0, 1)


def finish(a, f, grain=True):
    h, w = a.shape[:2]
    s = w / 1920.0
    # MTF and in-camera edge contrast
    fine = cv2.GaussianBlur(a, (0, 0), max(0.35, 0.527 * s))
    broad = cv2.GaussianBlur(fine, (0, 0), max(0.66, 1.39 * s))
    crisp = fine + 0.41 * (fine - broad) + 0.12 * (fine - smblur(fine, 4.2 * s, 2))
    if grain:
        rng = np.random.default_rng(71574 + int(f))
        z = gray(crisp)
        strength = (1.12 + 0.92 * (1 - z) + 0.65 * np.sin(np.pi * z)) / 255.0
        noise = rng.standard_normal((h, w), dtype="f")
        crisp += col((0.52 * noise + 0.82 * cv2.GaussianBlur(noise, (0, 0), 0.57)) * strength)
        dims = (h // 3, w // 3, 3)
        crisp += cv2.resize(
            rng.standard_normal(dims, dtype="f"), (w, h), interpolation=cv2.INTER_LINEAR
        ) * col(strength * 0.381)
    return np.clip(crisp, 0, 1)


def write(path, rgb):
    a = np.clip(rgb * 255 + 0.5, 0, 255).astype("uint8")
    cv2.imwrite(
        str(path),
        a[:, :, ::-1],
        [cv2.IMWRITE_PNG_COMPRESSION, 1] if str(path).endswith("png") else [cv2.IMWRITE_JPEG_QUALITY, 96],
    )


def test(seq, off=0):
    out = Path("preview", seq + "-post")
    out.mkdir(exist_ok=True)
    for path in sorted(Path("render", seq).glob("[0-9]*.exr")):
        f = int(path.stem)
        t = (f - 1) / 30
        raw = read(path)
        a = expose(raw, t, off)
        b = finish(a, f)
        print(f, "t %.1f" % t, meter(b), flush=True)
        write(out / ("%04d.png" % f), b)


if __name__ == "__main__":
    test(sys.argv[1], float(sys.argv[2]) if len(sys.argv) > 2 else 0)
