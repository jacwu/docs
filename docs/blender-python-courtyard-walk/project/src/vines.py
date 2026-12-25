from flora import *
from garden import G, FX, FY, TX, TY


def vine(points, summer=1.0, weight=1.0, count=1.0, droop=1.0, fullness=1.0, flower="rose"):
    # Winding woody stems carrying clusters of papery coloured bracts.
    leaves = Spray()
    flowers = Spray()
    pts = spline(points, 5)
    p = np.array(pts)
    seg = np.linalg.norm(p[1:] - p[:-1], axis=1)
    arc = np.r_[0, np.cumsum(seg)]
    length = arc[-1]
    ds = [(0.026 * (1.0 - j / (len(pts) - 1)) ** 0.76 + 0.0036) * weight for j in range(len(pts))]
    tube(pts, ds, M.bark if weight > 1.08 else M.branch, 8, offset=u(0, 2.0), rough=0.107)
    if weight > 1.26:
        tube(
            [q + xy(i * 0.72, ds[i] * 1.17) for i, q in enumerate(pts)],
            [w * 0.451 for w in ds],
            M.branch,
            7,
        )
    tones = {
        "rose": [
            "910e38",
            "ba1d38",
            "dc3160",
            "be2050",
            "b21939",
            "e74f6f",
            "ec6c6c",
            "ce3151",
            "c71d4d",
            "a21245",
        ],
        "pink": ["b03c57", "cc5471", "ff9897", "e55a78", "d45361", "e0837e", "ffd1b4", "ef867d"],
        "plum": ["842053", "b3206a", "a41659", "d7458b", "d2508b", "c63272", "b6216b"],
        "white": ["f5ead1", "efe0ca", "fff6dd", "d6c595", "f1ebdb"],
    }[flower]
    hues = [
        "273812",
        "3e5b19",
        "4b6120",
        "536c2b",
        "597429",
        "455f27",
        "354d18",
        "354313",
        "4c6527",
        "273915",
    ]
    for j in range(round(10 * length * count)):
        t = u(0.06, 1.0) ** 0.829
        s = length * t
        idx = min(len(pts) - 2, max(0, np.searchsorted(arc, s) - 1))
        base = pts[idx].lerp(pts[idx + 1], (s - arc[idx]) / max(0.001, seg[idx]))
        tangent = (pts[idx + 1] - pts[idx]).normalized()
        a = u(0, tau)
        b = xy(a, u(0.05, 0.348), u(-0.284 * droop, 0.194))
        if rnd() < 0.15:
            b.z -= u(0.16, 0.358) * droop
        up = Z * u(0.024, 0.153)
        b = (b + tangent * u(0.007, 0.226)) * fullness
        line = [
            base + b * f + up * sin(pi * f) + xy(a + pi * 0.5, 0.04 * sin(pi * f)) for f in seq(0, 1, 4)
        ]
        tube(line, [0.0049, 0.004, 0.003, 0.0024, 0.00113], M.branch, 4)
        blush = pick(tones)
        blooming = rnd() < summer * (0.54 + 0.31 * sin(s * 4) + 0.11 * sin(s * 11.4))
        for k in range(8):
            ang = a + k * 2.405
            rr = (k + 0.99) * 0.122
            start = line[int(rr * 4)].lerp(line[int(rr * 4) + 1], (rr * 4) % 1)
            d = xy(ang, 0.54, u(-0.45, 0.865)) + b
            d.normalize()
            end = start + d * u(0.057, 0.164)
            if k % 2:
                tube([start, end], [0.0021, 0.00124], M.branch, 4)
            for z in range(4):
                ori = xy(ang + u(-2.399, 2.399), 1, u(-0.61, 1.274)) + d * 0.71
                ori.normalize()
                L = u(0.065, 0.135)
                C = pick(hues)
                leaves.blade(
                    start.lerp(end, z * 0.24),
                    ori * L,
                    L * u(0.249, 0.408),
                    C,
                    u(-1.226, 1.226),
                    u(-0.048, 0.158),
                )
            if blooming and k >= 3:
                hub = end
                for kk in range(R.randint(3, 8)):
                    pos = hub + xy(2.4 * kk, u(0.004, 0.079), u(-0.063, 0.055))
                    ab = u(-pi, pi)
                    l = u(0.021, 0.056)
                    for jj in range(3):
                        aa = ab + jj * tau / 3
                        d0 = xy(aa, 1, u(-0.568, 0.824)) + d * 0.799
                        d0.normalize()
                        flowers.blade(
                            pos,
                            d0 * l,
                            l * u(0.271, 0.516),
                            blush if rnd() < 0.69 else pick(tones),
                            u(-1.13, 1.16),
                            u(-0.202, 0.132),
                        )
                    if rnd() < 0.22:
                        flowers.blade(pos, d * 0.013, 0.004, "f2dba2")
    leaves.build("Cascading leaves", M.vine, 4)
    flowers.build("Paper bracts", M.bloom, 2)


def pergola():
    group("17 | Arbor • flowering vines")
    # rambling pink bougainvillea over the pergola
    for j, y in enumerate([3.15, 7.0, 10.859]):
        x = -4.97
        trunk = [
            (x + 0.266, y - 0.281, G),
            (x + 0.223, y - 0.326, 0.12),
            (x + 0.185, y - 0.30, 0.751),
            (x + 0.176, y - 0.194, 1.32),
            (x + 0.237, y - 0.08, 1.816),
            (x + 0.301, y + 0.122, 2.35),
            (x + 0.276, y + 0.1, 2.811),
        ]
        vine(trunk, 0.43, 1.857, 0.49, 0.65, 0.82, "rose")
        for d in [-1, 1]:
            pts = [
                trunk[-2],
                (x + 0.362, y + d * 0.55, 2.718),
                (x + 0.466, y + d * 1.13, 2.81),
                (x + 0.491, y + d * 1.43, 2.66),
                (x + 0.388, y + d * 2.02, 2.54),
            ]
            if 11 < pts[-1][1] or pts[-1][1] < 2.41:
                pts = [
                    trunk[-3],
                    trunk[-1],
                    (x - 0.74, y + d * 0.343, 2.962),
                    (x - 1.612, y + 0.114, 2.847),
                    (x - 2.118, y - 0.2, 2.516),
                ]
            vine(pts, 0.822, 0.94, 1.09, 1.33, 1.09, "plum" if j == 1 else "rose")
        for i in range(3):
            yy = y + 0.27 * i
            pts = [
                trunk[-2],
                (x - 0.065, y - 0.302, 2.927),
                (x - 0.71, yy + 0.21, 2.978),
                (x - 1.57, yy - 0.19, 2.834),
                (x - 2.64, yy + 0.136, 2.96),
                (x - 3.547, yy - 0.09, 2.938),
            ]
            if i == 1:
                pts.reverse()
            vine(pts, 0.434, 0.821, 0.65, 1.13, 1.0, "pink")
    for k in [3.3, 4.18, 5.1, 5.47, 6.23, 6.8, 7.13, 7.552, 8.21, 9.237, 9.828, 10.488, 10.965]:
        x = u(-6.92, -4.984)
        z = u(1.63, 2.355)
        vine(
            [
                (x, k, 2.915),
                (x + 0.07, k - 0.159, 2.663),
                (x - 0.02, k - 0.046, 2.346),
                (x + 0.18, k - 0.128, z),
            ],
            0.591,
            0.377,
            0.601,
            0.78,
            0.677,
            "plum",
        )
    for k in range(6):
        y = 2 + k * 2.06
        vine(
            [
                (-8.835, y, G),
                (-8.648, y + 0.132, 0.246),
                (-8.66, y - 0.244, 1.106),
                (-8.43, y + 0.221, 1.626),
                (-8.466, y + 0.951, 1.463),
                (-8.448, y + 1.889, 1.212),
            ],
            0.39,
            1.438,
            0.786,
            1.164,
            1.146,
            "white",
        )


def loggia():
    group("18 | Villa • rose vines")
    # dominant climber to the east of the portico
    for s in (1, -1):
        x = 4.905 * s
        center = [
            (x + s * 0.506, 2.818, G + 0.041),
            (x + s * 0.395, 2.977, 0.31),
            (x + s * 0.31, 2.882, 1.032),
            (x + s * 0.255, 2.817, 1.721),
            (x + s * 0.27, 2.938, 2.183),
            (x + s * 0.313, 3.127, 2.581),
            (x + s * 0.253, 3.136, 3.228),
            (x + s * 0.351, 3.184, 3.76),
        ]
        vine(center, 0.593, 1.732, 0.781, 1.19, 0.96, "rose" if s > 0 else "pink")
        vine(
            [
                center[3],
                center[5],
                (x - s * 0.387, 3.114, 3.387),
                (x - s * 0.967, 3.058, 3.723),
                (x - s * 1.44, 3.237, 3.805),
                (x - s * 2.32, 3.283, 3.941),
                (x - s * 2.916, 3.143, 3.457),
            ],
            0.998 if s > 0 else 0.371,
            1.133,
            0.975,
            1.154,
            0.912,
            "rose" if s > 0 else "pink",
        )
        vine(
            [
                center[6],
                (x + s * 0.378, 3.163, 3.987),
                (x + s * 0.146, 3.184, 4.364),
                (x - s * 0.422, 3.09, 4.704),
                (x - s * 1.183, 3.013, 4.311),
            ],
            0.938,
            1.07,
            0.94,
            1.114,
            0.853,
            "rose",
        )
        if s > 0:
            vine(
                [
                    center[-1],
                    (x - 0.739, 3.168, 4.283),
                    (x - 1.628, 3.244, 4.116),
                    (x - 2.566, 3.28, 4.279),
                    (x - 3.185, 3.223, 4.006),
                    (x - 3.95, 3.117, 3.634),
                ],
                0.91,
                0.922,
                0.921,
                1.091,
                1.106,
                "rose",
            )
            vine(
                [
                    center[4],
                    (x + 0.341, 2.465, 3.05),
                    (x + 0.337, 1.78, 3.568),
                    (x + 0.46, 0.915, 3.763),
                    (x + 0.12, 0.218, 4.42),
                ],
                0.43,
                0.893,
                0.78,
                1.17,
                0.974,
                "rose",
            )
            vine(
                [
                    (x + 0.03, 0.185, 4.091),
                    (x + 0.136, 0.348, 4.79),
                    (x + 0.024, 0.25, 5.861),
                    (x - 0.243, 0.087, 6.38),
                    (x - 0.076, 0.106, 7.101),
                    (x - 0.89, 0.17, 7.123),
                ],
                0.53,
                1.04,
                0.69,
                0.964,
                0.838,
                "rose",
            )
        else:
            vine(
                [
                    center[5],
                    (x - 0.333, 2.49, 3.287),
                    (x - 0.28, 1.904, 3.284),
                    (x - 0.103, 0.968, 3.984),
                ],
                0.21,
                1.023,
                0.52,
                1.49,
                0.813,
                "pink",
            )
    for a, l in [(-1.425, 0.613), (1.063, 0.97), (-2.871, 0.882), (2.41, 0.601)]:
        vine(
            [
                (a, 2.762, 4.782),
                (a + 0.079, 3.203, 4.555),
                (a - 0.024, 3.236, 4.31),
                (a - 0.029, 3.225, 4.307 - l),
            ],
            0.11,
            0.418,
            0.623,
            0.651,
            0.641,
            "pink",
        )


def wallflowers():
    group("19 | Flowering walls")
    for j, x in enumerate([-8.44, -6.691, 4.885, 6.299, 8.57]):
        pts = [
            (x, 14.047, G + 0.04),
            (x + 0.249, 14.236, 0.05),
            (x - 0.039, 14.301, 0.571),
            (x - 0.487, 14.318, 0.93),
            (x - 0.957, 14.367, 0.698),
            (x - 1.59, 14.368, 0.808),
        ]
        vine(
            pts, 0.868 if j != 1 else 0.494, 0.987, 0.928, 1.39, 0.753, "pink" if j % 2 == 0 else "white"
        )
    for j in [1.7, 5.31, 7.177, 9.253, 11.373]:
        vine(
            [
                (8.84, j, G),
                (8.675, j - 0.098, 0.268),
                (8.686, j + 0.462, 1.118),
                (8.703, j + 0.814, 1.374),
                (8.793, j + 1.349, 1.108),
                (8.787, j + 2.02, 1.273),
            ],
            0.87,
            1.193,
            1.084,
            1.25,
            1.28,
            "pink",
        )


def build():
    R.seed(42)
    log("Flowering vines")
    pergola()
    loggia()
    wallflowers()
    flush()
    log("Vines finished")
