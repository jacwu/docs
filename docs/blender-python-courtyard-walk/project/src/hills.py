from flora import *


def details(w, h):
    # Traditional cream-painted window surrounds, guttering and battered coppi.
    state = R.getstate()
    R.seed(round(w * 118))
    for s in [-1, 1]:
        y0 = s * 2.788
        rod((-w * 0.55, s * 2.829, h + 0.013), (w * 0.55, s * 2.829, h + 0.013), 0.055, M.copper, 9)
        for k in range(16):
            x = w * 1.028 * (k / 15 - 0.5)
            box((x, s * 2.877, h - 0.117), (0.085, 0.385, 0.117), M.beam, 0.004, grain=1)
        box((0, s * 2.723, h - 0.251), (w + 0.069, 0.095, 0.089), M.trim, 0.008)
        for k in range(34):
            x = -w * 0.55 + k * (w * 1.1 / 33)
            for f in (0.312, 0.635):
                rod(
                    (x, s * 2.865 * f, h + 1.018 - 0.906 * f),
                    (x, s * 2.865 * (f + 0.023), h + 1.016 - 0.906 * (f + 0.023)),
                    0.077,
                    M.clay,
                    7,
                )
        for j in [-1, 0, 1]:
            x = j * w * 0.292
            box((x, s * 2.779, h - 1.527), (0.041, 0.043, 1.406), M.wood, 0.002)
            for side in [-1, 1]:
                box((x + side * 0.427, s * 2.786, h - 1.523), (0.047, 0.058, 1.401), M.ivory, 0.003)
                box((x, s * 2.751, h - 1.527 + 0.728 * side), (1.118, 0.168, 0.114), M.trim, 0.008)
                for kk in range(7):
                    box(
                        (x + 0.714 * side, s * 2.776, h - 2.096 + 0.18 * kk),
                        (0.372, 0.037, 0.05),
                        M.green,
                        0.005,
                    )
                for z in [-1.712, -1.192]:
                    box((x, s * 2.782, h + z), (0.915, 0.045, 0.029), M.wood)
            if j and s < 0:
                box((x, s * 2.923, h - 2.148), (0.858, 0.253, 0.172), M.clay, 0.009)
                for ii in range(3):
                    herb((x + ii * 0.234 - 0.234, s * 2.916, h - 2.078), 0.68, 2)
        with Local((s * w * 0.5, 0, 0), -s * pi / 2):
            for j in [-1, 1]:
                x = j * 1.36
                for k in [-1, 1]:
                    box((x + k * 0.425, 0.122, h - 1.422), (0.052, 0.065, 1.279), M.trim, 0.004)
                    box((x, 0.069, h - 1.42 + k * 0.722), (1.107, 0.169, 0.114), M.trim, 0.004)
                box((x, 0.119, h - 1.422), (0.041, 0.051, 1.319), M.wood)
                for z in [-1.71, -1.18]:
                    box((x, 0.111, h + z), (0.938, 0.059, 0.042), M.wood)
            for a in [-1, 1]:
                box(
                    (a * 1.371, 0.056, h + 0.383),
                    (3.151, 0.18, 0.182),
                    M.beam,
                    0.007,
                    (0, 0.314 * a, 0),
                    grain=0,
                )
            box((0, 0.046, h - 0.214), (5.61, 0.174, 0.106), M.trim, 0.009)
            for a in [-0.13, 0, 0.13]:
                box((a, 0.068, h + 0.184), (0.058, 0.112, 0.29), M.iron)
        rod(
            (s * (w * 0.5 - 0.156), s * 2.833, h),
            (s * (w * 0.5 - 0.156), s * 2.833, 0),
            0.044,
            M.copper,
            10,
        )
        for k in range(6):
            box(
                (s * (w * 0.5 - 0.147), s * 2.724, h - 0.437 - 0.531 * k),
                (0.288, 0.078, 0.469),
                M.trim,
                0.005,
            )
    for i in [-1, 1]:
        box((w * 0.263 + 0.342 * i, 0.0, h + 1.771), (0.031, 0.419, 0.131), M.iron)
        box((w * 0.263, 0.349 * i, h + 1.764), (0.428, 0.042, 0.142), M.iron)
        box((w * 0.263, 0.358 * i, h + 1.629), (0.587, 0.072, 0.071), M.trim)
        box((w * 0.263, -0.49 * i, h + 1.117), (0.681, 0.124, 0.172), M.clay, 0.011)
    R.setstate(state)


def swifts():
    group("41 | Swifts over the hillside")
    M.swift = grain("Apus apus • chestnut black", "16150f", "514737", 49, 0.74)
    R.seed(41850)
    for i, (delay, x, y, z, s, d) in enumerate(
        [
            (26.931, -5.38, 31.851, 5.916, 1.0, 1),
            (27.341, -7.978, 42.517, 8.159, 0.931, 1),
            (27.26, -4.33, 38.182, 5.79, 0.966, -1),
        ]
    ):
        root = obj("Swift %02d" % i, None)
        root.empty_display_size = 0.1
        ball((0, 0.011, 0), (0.023, 0.071, 0.026), M.swift, 12)
        ball((0, 0.071, 0.005), (0.0185, 0.021, 0.018), M.swift, 10)
        for sig in [-1, 1]:
            patch(
                [
                    (0, -0.028, 0),
                    (0.026 * sig, -0.023, 0.006),
                    (0.058 * sig, -0.128, 0.007),
                    (0.013 * sig, -0.083, 0.001),
                    (0, -0.068, 0.003),
                ],
                M.swift,
            )
        for b in flush():
            b.parent = root
        wings = []
        for sig in [-1, 1]:
            verts = [
                (0.006, 0.039, 0.006),
                (0.049, 0.056, 0.014),
                (0.122, 0.044, 0.013),
                (0.191, 0.001, 0.016),
                (0.226, -0.066, 0.007),
                (0.159, -0.023, 0.002),
                (0.085, -0.006, -0.001),
                (0.018, -0.054, -0.002),
            ]
            vv = [(sig * x0, y0, z0) for x0, y0, z0 in verts] + [(sig * 0.098, 0.029, 0.034)]
            ff = [(j, (j + 1) % 8, 8) for j in range(8)]
            w = mesh("Scythe wing", vv, ff, M.swift)
            w.parent = root
            wings.append(w)
        for f in range(701, 932):
            t = (f - 1) / 30 - delay
            pt = (
                x + d * t * 11.12,
                y + t * (2.872 + i * 0.482) - 0.478 * t * t,
                z + 0.762 * sin(1.953 * t + i * 2.64) + t * (0.232 - i * 0.097),
            )
            key(root, "location", f, pt)
            key(
                root,
                "rotation_euler",
                f,
                (
                    0.098 * cos(1.953 * t + i * 2.64),
                    0.72 * sin(t * 3.9 + 2 * i) + 0.281,
                    -d * 1.319 + t * 0.103,
                ),
            )
            for j, wg in enumerate(wings):
                stroke = (0.111 + 0.846 * smth(0.479 + 0.781 * sin(t * 4.526 + i * 3.48))) * sin(
                    t * tau * (7.33 + i * 0.541) + i * 1.47
                )
                key(wg, "rotation_euler", f, (0, (1 - 2 * j) * (0.223 + 0.813 * stroke), 0))
        allkeys(root)
        for ob in wings:
            allkeys(ob)
        for f, scale in [(701, 0.0001), (719, s), (911, s), (931, 0.0001)]:
            key(root, "scale", f, (scale,) * 3)
