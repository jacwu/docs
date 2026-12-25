"""Reproject nearby samples for low-noise video. Every output uses its own Cycles frame."""

from __future__ import annotations
from grade import expose, glint, gray, col, finish, read, write, sun_xy, smooth
import argparse, time, math, os
import numpy as np, cv2
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def plane(h, w):
    y, x = np.indices((h, w), dtype=np.float32)
    return np.stack([x, y], axis=2)


def blur(x, k):
    return cv2.GaussianBlur(x, (0, 0), k)


def cv8(x):
    return np.clip(255 * x + 0.5, 0, 255).astype("uint8")


class Develop:
    def __init__(self, label, output, w=1920, window=2, mix=1.0, grain=True, linear_offset=0.0):
        self.root = ROOT / "render" / label
        self.out = ROOT / "preview" / output
        self.out.mkdir(parents=True, exist_ok=True)
        self.w = w
        self.h = round(w * 9 / 16)
        self.window = window
        self.mix = mix
        self.grain = grain
        self.offset = linear_offset
        self.flow = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
        self.flow.setGradientDescentIterations(16)
        self.flow.setVariationalRefinementIterations(3)
        self.grid = None

    def path(self, f):
        return self.root / ("%04d.exr" % f)

    @lru_cache(maxsize=5)
    def load(self, f):
        a = read(self.path(f))
        if not np.isfinite(a).all():
            raise ValueError("Bad EXR pixels at %04d" % f)
        return a, glint(a, (f - 1) / 30)

    @lru_cache(maxsize=8)
    def light_sample(self, f):
        return self.load(f)[1]

    @lru_cache(maxsize=7)
    def source(self, f):
        # The entrance pupil still sees the sun just outside the recorded frame.
        # Use the nearest measured unobstructed fraction at this edge. Keep the
        # source in its true projected direction as it crosses the sensor boundary.
        u, v, light = self.light_sample(f)
        x, y = sun_xy((f - 1) / 30)
        trim = max(abs(x) - 1.0, abs(y) - 0.5625)
        if not (0.0 < trim < 0.134):
            return (u, v, light)
        for k in range(1, 13):
            for m in (f - k, f + k):
                if m < 1 or m > 1380:
                    continue
                bx, by = sun_xy((m - 1) / 30)
                if abs(bx) > 1 or abs(by) > 0.5625 or not self.path(m).exists():
                    continue
                edge = 0.961 * self.light_sample(m)[2] * smooth(1.0 - trim / 0.134)
                vweight = smooth(trim / 0.042)
                return (u + (x - u) * vweight, v + (y - v) * vweight, max(light, edge))
        return (u, v, light)

    def lens(self, f):
        if not self.window:
            return self.light_sample(f)
        x, y = sun_xy((f - 1) / 30)
        if abs(x) > 1.145 or abs(y) > 0.7075:
            return self.light_sample(f)
        u, v, energy = self.source(f)
        if f > 1 and f < 1380 and self.path(f - 1).exists() and self.path(f + 1).exists():
            energy = 0.742 * energy + 0.129 * (self.source(f - 1)[2] + self.source(f + 1)[2])
        return u, v, energy

    @lru_cache(maxsize=7)
    def graded(self, f):
        a, src = self.load(f)
        h, w = a.shape[:2]
        if self.grid is None:
            self.grid = plane(h, w)
            self.native = (w, h)
            self.proxy = w < 1344
            self.scale = min(1.0, (544 if self.proxy else 768) / w)
            self.small = (round(w * self.scale), round(h * self.scale))
        full = expose(a, (f - 1) / 30, self.offset, src=self.lens(f))
        lum = gray(full)
        guide = cv8(cv2.resize(lum, self.small, interpolation=cv2.INTER_AREA))
        return full, guide

    def warp(self, a, b, nb):
        flow = self.flow.calc(a, b, None)
        flow *= self.native[0] / self.small[0]
        p = self.grid + cv2.resize(flow, self.native, interpolation=cv2.INTER_LINEAR)
        return cv2.remap(
            nb, p, None, cv2.INTER_CUBIC, borderMode=cv2.BORDER_CONSTANT, borderValue=(-5.0, -5.0, -5.0)
        )

    def process(self, f):
        rgb, g = self.graded(f)
        h, w = rgb.shape[:2]
        accum = np.zeros_like(rgb)
        weights = np.ones((h, w), "f")
        y = gray(rgb)
        shoulder = np.minimum(y, 1 - y)
        # Dark indoor blotches are larger. Gate against both coarse and fine residuals.
        tol = (
            (0.029 + 0.043 * (1 - y) + 0.025 * shoulder)
            if self.proxy
            else (0.019 + 0.026 * (1 - y) + 0.013 * shoulder)
        )
        for k in range(1, self.window + 1):
            for j in [f - k, f + k]:
                if j < 1 or j > 1380:
                    continue
                nb, guide = self.graded(j)
                delta = self.warp(g, guide, nb) - rgb
                e = gray(delta)
                error = (0.57 * e * e + 0.43 * gray(delta * delta)) / (tol * tol)
                weight = (0.905 if k == 1 else 0.605) if self.proxy else (0.73 if k == 1 else 0.44)
                weight = weight / (1.0 + error * error + 0.53 * np.minimum(blur(error, 1.12), 5.0))
                weights += weight
                accum += delta * col(weight)
        # Retain the current frame at disocclusions, leaves, edges and moving droplets.
        correction = accum / col(weights)
        a = rgb + (0.35 * correction + 0.65 * blur(correction, 0.74)) * self.mix
        if w != self.w:
            if w < self.w:
                a = cv2.resize(a, (self.w, self.h), interpolation=cv2.INTER_LANCZOS4)
                diff = a - blur(a, max(0.74, 0.625 * self.w / w))
                a += 0.334 * diff / (1.0 + (diff / 0.096) ** 2)
            else:
                a = cv2.resize(a, (self.w, self.h), interpolation=cv2.INTER_AREA)
        return finish(a, f, self.grain)

    def frame(self, f, skip=True):
        out = self.out / ("%04d.png" % f)
        if skip and out.exists() and out.stat().st_size > 16000:
            return False
        im = self.process(f)
        temp = self.out / ("tmp_" + out.name)
        write(temp, im)
        temp.replace(out)
        return True


def main():
    p = argparse.ArgumentParser()
    p.add_argument("label")
    p.add_argument("output")
    p.add_argument("--start", type=int, default=1)
    p.add_argument("--last", type=int, default=1380)
    p.add_argument("--step", type=int, default=1)
    p.add_argument("--w", type=int, default=1920)
    p.add_argument("--window", type=int, default=2)
    p.add_argument("--mix", type=float, default=1.0)
    p.add_argument("--offset", type=float, default=0.0)
    p.add_argument("--threads", type=int, default=2)
    p.add_argument("--no-grain", action="store_true")
    p.add_argument("--skip", action="store_true")
    opt = p.parse_args()
    cv2.setNumThreads(opt.threads)
    dev = Develop(opt.label, opt.output, opt.w, opt.window, opt.mix, not opt.no_grain, opt.offset)
    total = 0
    t0 = time.monotonic()
    for f in range(opt.start, opt.last + 1, opt.step):
        if (ROOT / "cache" / ("stop_post_" + opt.output)).exists():
            break
        if dev.frame(f, skip=opt.skip):
            total += 1
            if total <= 3 or total % 15 == 0 or f == opt.last:
                dur = time.monotonic() - t0
                print(
                    "Frame",
                    f,
                    "written",
                    total,
                    "seconds",
                    round(dur, 2),
                    "s/frame",
                    round(dur / total, 3),
                    flush=True,
                )


if __name__ == "__main__":
    main()
