from props import *

SPAN = 3.27
CEIL = 3.71
PORCH = 2.75


def arch(cx, y0, y1, zc, r, top, mat, ry=None, n=40):
    # Separate the two haunches and crown for clean planar projection
    ry = r if ry is None else ry
    for sign in (-1, 1):
        pts = [(cx + sign * r * cos(a), zc + ry * sin(a)) for a in seq(0, pi / 2, n // 2)]
        pts += [(cx, top), (cx + sign * r, top)]
        profile(pts, y0, y1, mat)


def archband(x, y, z, r, w, d, mat, count=15, ry=None, b=0.003, reverse=False, keystone=0):
    ry = r if ry is None else ry
    for i in range(count):
        kt = keystone if i == (count // 2) else 0
        a0 = i * pi / count + (0.0007 if count > 1 else 0)
        a1 = (i + 1) * pi / count - (0.0007 if count > 1 else 0)
        ang = seq(a0, a1, max(3, 56 // count))
        pts = [(x + (r - kt * 0.28) * cos(a), z + (ry - kt * 0.28) * sin(a)) for a in ang] + [
            (x + (r + w + kt) * cos(a), z + (ry + w + kt) * sin(a)) for a in reversed(ang)
        ]
        depth = d + kt * 0.5
        profile(pts, y - depth if reverse else y - 0.005, y + 0.005 if reverse else y + depth, mat, b)


def roomwall(cx, width, y0, y1, z0, top, mat, openings, axis=1):
    # Each opening is specified as x, width, sill, lintel, optional arch rise.
    start = cx - 0.5 * width

    def rect(a, b, c, d):
        if b - a < 0.00001 or d - c < 0.00001:
            return
        if axis == 1:
            block((a, y0, c), (b, y1, d), mat)
        else:
            block((y0, a, c), (y1, b, d), mat)

    for op in sorted(openings):
        x, w, bot, lintel = op[:4]
        left = x - w * 0.5
        right = x + w * 0.5
        rect(start, left, z0, top)
        rect(left, right, z0, bot)
        if len(op) > 4:
            arch(x, y0, y1, lintel, w / 2, top, mat, op[4])
        else:
            rect(left, right, lintel, top)
        start = right
    rect(start, cx + 0.5 * width, z0, top)


def house():
    group("01 | Villa • shell")
    lower = [(x, 1.26, 0.87, 2.82) for x in [-6.54, -3.27, 3.27, 6.54]] + [(0, 2.08, -0.02, 2.22, 1.04)]
    upper = [(x, 1.22, 4.93 if abs(x) > 4 else 4.17, 6.86) for x in [-6.54, -3.27, 3.27, 6.54]] + [
        (0, 1.55, 4.17, 6.86)
    ]
    roomwall(0, 16.57, -0.452, -0.382, -0.52, 3.96, M.inner, lower)
    roomwall(0, 16.57, -0.382, 0, -0.52, 3.96, M.wall, lower)
    roomwall(0, 16.57, -0.44, 0, 3.96, 7.69, M.wall, upper)
    block((-8.29, -8.15, -0.53), (-7.91, -0.41, 7.69), M.wall)
    block((7.92, -8.15, 3.75), (8.29, -0.41, 7.69), M.wall)
    block((7.92, -1.26, -0.53), (8.29, -0.41, 3.75), M.wall)
    block((4.94, -1.26, -0.53), (8.29, -0.90, 3.76), M.wall)
    # The east kitchen window is in a recessed bay overlooking a small light well.
    roomwall(-4.08, 7.28, 4.94, 5.31, -0.52, 3.79, M.inner, [(-4.15, 1.82, 1.13, 3.00)], axis=0)
    # Light well surrounded by low tiled walls
    block((5.27, -7.6, -0.38), (13.2, -0.9, -0.09), M.soil)
    roomwall(0.125, 16.15, -7.73, -7.42, -0.63, 7.69, M.inner, [(1.594, 0.902, 0, 1.944, 0.451)])
    block((-5.13, -7.42, -0.54), (-4.87, -0.451, 3.76), M.inner)
    block((-8.15, -7.76, -0.45), (8.13, -0.1, -0.008), M.sand)
    block((-4.89, -7.44, -0.08), (5.02, 0.12, 0), M.floor)
    block((-8.15, -7.76, CEIL), (5.31, -0.395, 4.165), M.ivory)
    block((5.309, -1.25, CEIL), (8.12, -0.395, 4.165), M.ivory)
    block((-8.15, -7.76, 7.54), (8.12, -0.395, 7.79), M.dark)
    for x in (-4.9, -1.64, 1.64, 4.9):
        block((x - 0.1, -5.0, 4.14), (x + 0.1, -0.413, 7.65), M.inner)
    block((-7.95, -4.87, 4.16), (8, -4.58, 7.63), M.inner)
    for x in (-6.55, 6.55):
        block((x - 1.44, -2.37, -0.03), (x + 1.44, -0.45, 0.01), M.floor)
    for level, d, h, m in [
        (3.90, 0.095, 0.14, M.trim),
        (4.04, 0.19, 0.105, M.ivory),
        (4.135, 0.13, 0.08, M.trim),
        (7.32, 0.069, 0.085, M.ivory),
        (7.47, 0.145, 0.15, M.trim),
        (7.615, 0.247, 0.163, M.ivory),
    ]:
        box((0, d / 2 - 0.007, level), (16.58 + 2 * d, d + 0.022, h), m, 0.009)
        for j in (-1, 1):
            box((j * (8.28 + d * 0.45), -4, level), (d + 0.025, 8.2, h), m, 0.009)
    for side in [-1, 1]:
        for k in range(17):
            z = k * 0.452 - 0.28
            if 3.73 < z < 4.31:
                continue
            w = 0.39 + 0.23 * (k % 2)
            box((side * (8.31 - w / 2), 0.023, z), (w, 0.082, 0.431), M.trim, 0.009)
            box((side * 8.309, -0.21, z), (0.079, 0.51, 0.431), M.trim, 0.009)
        box((side * 4.72, 0.028, 0.022), (7.34, 0.082, 0.43), M.foot, 0.005)
        box((side * 4.72, 0.079, 0.264), (7.34, 0.115, 0.055), M.trim, 0.006)
    for tx in [-4.85, 4.94]:
        box((tx + (0.03 if tx < 0 else -0.03), -3.94, 0.095), (0.062, 6.96, 0.19), M.door, 0.007, grain=1)
    for x in [-2.94, 2.94]:
        box((x, -0.471, 0.09), (3.76, 0.063, 0.19), M.door, 0.006, grain=0)
    box((-1.867, -7.386, 0.09), (5.998, 0.066, 0.19), M.door, 0.008, grain=0)
    box((3.482, -7.386, 0.09), (2.855, 0.066, 0.19), M.door, 0.008, grain=0)
    group("02 | Villa • roof & eaves")
    for i in range(-22, 23):
        x = i * 0.39
        box((x, -0.012, 7.705), (0.124, 1.024, 0.16), M.beam, 0.009, grain=1)
        box((x, 0.325, 7.59), (0.078, 0.24, 0.15), M.beam, 0.006, (0.43, 0, 0), grain=1)
    # Hipped roof with individual, gently irregular overlapping clay half-rounds
    ex = 8.88
    ey = 0.66
    rz = 7.829
    end = -8.45
    half = (ey - end) * 0.5
    pitch = 0.308
    for sign in [-1, 1]:
        yy = ey if sign == 1 else end
        a = yy - sign * half
        patch(
            [
                (-ex, yy, rz),
                (ex, yy, rz),
                (ex - half, a, rz + pitch * half),
                (-ex + half, a, rz + pitch * half),
            ],
            M.clay,
        )
        edge = sign * ex
        patch([(edge, ey, rz), (edge, end, rz), (sign * (ex - half), a, rz + half * pitch)], M.clay)
        box((0, yy, rz - 0.041), (17.78, 0.102, 0.112), M.beam, 0.007, grain=0)
    for i in range(-46, 47):
        x = i * 0.189
        enddist = min(ex - abs(x), half)
        if enddist < 0.03:
            continue
        for n in range(ceil(enddist / 0.411)):
            f = n * 0.411
            L = min(0.471, enddist - f + 0.09)
            if f > 1.9 and not Q:
                break
            z = rz + pitch * f + u(0.013, 0.027)
            a = rad(90) - atan2(pitch, 1)
            # roll cover, hollow end
            r0 = u(0.084, 0.095)
            rr = r0 * 0.86
            lathe(
                (x + u(-0.004, 0.004), ey + 0.045 - f + u(-0.015, 0.012), z),
                [(r0 - 0.015, 0), (r0, 0), (rr, L), (rr - 0.014, L), (r0 - 0.015, 0)],
                pick(M.roof),
                8,
                (a, 0, 0),
                pi,
                smooth=True,
            )
            if n == 0:
                box((x, ey + 0.041, z - 0.003), (0.18, 0.05, 0.023), M.clay, 0.004)
    for x, y, h in [(-5.77, -0.89, 1.39), (5.36, -1.66, 1.78), (-2.56, -4.69, 1.45)]:
        z = rz + h
        box((x, y, (z + rz) / 2), (0.68, 0.66, h), M.wall, 0.02)
        for dz, w, hh in [(0, 0.77, 0.12), (0.11, 0.82, 0.09), (0.38, 0.86, 0.097)]:
            box((x, y, z + dz), (w, w, hh), M.trim, 0.013)
        for i in [-1, 1]:
            for j in [-1, 1]:
                box((x + i * 0.255, y + j * 0.255, z + 0.238), (0.11, 0.104, 0.245), M.rough, 0.006)
        box((x, y, z + 0.424), (0.96, 0.96, 0.078), M.clay, 0.014)
    # Metal water collectors and down pipes
    rod((-8.85, 0.662, 7.794), (8.85, 0.662, 7.794), 0.083, M.copper, 14)
    for x in [-7.77, 7.81]:
        bend(
            [(x, 0.67, 7.79), (x, 0.64, 7.59), (x, 0.18, 7.33), (x, 0.141, 7.16), (x, 0.14, 6.95)],
            0.064,
            M.copper,
            12,
            4,
        )
        rod((x, 0.14, 7), (x, 0.14, -0.19), 0.064, M.copper, 16)
        for z in [-0.05, 0.48, 1.76, 3.28, 4.67, 5.88, 6.94]:
            cyl((x, 0.14, z), 0.072, 0.05, M.iron, 16, 0.004)
            box((x, 0.056, z), (0.198, 0.082, 0.043), M.rail, 0.006)


def loggia():
    group("03 | Loggia • arcade")
    # Lower steps are integral with the portico.
    block((-5.36, -0.025, -0.56), (5.36, 3.092, -0.062), M.foot, 0.014)
    block((-5.247, -0.016, -0.064), (5.247, 2.88, -0.007), M.floor)
    for i, (ya, yb, zz, l) in enumerate(
        [(2.894, 3.19, -0.009, 5.36), (3.157, 3.544, -0.151, 5.57), (3.506, 3.914, -0.291, 5.79)]
    ):
        box((0, (ya + yb) / 2, zz - 0.139), (l * 2 - 0.12, yb - ya + 0.005, 0.19), M.foot, 0.009)
        pieces = [-l] + [k + 0.3 * i for k in range(-5, 6) if abs(k + 0.3 * i) < l - 0.26] + [l]
        for a, b in zip(pieces, pieces[1:]):
            box(
                ((a + b) / 2, (ya + yb) / 2 - 0.015, zz - 0.046),
                ((b - a) - 0.004, yb - ya + 0.043, 0.091),
                M.trim,
                0.011,
            )
            box(((a + b) / 2, yb - 0.015, zz - 0.097), (b - a - 0.004, 0.075, 0.033), M.cut, 0.006)
        for side in [-1, 1]:
            x = side * (l - 0.127)
            box((x, (ya - 0.01) * 0.5, zz - 0.14), (0.256, ya + 0.04, 0.279), M.trim, 0.012)
    for i in (-1.5, -0.5, 0.5, 1.5):
        x = SPAN * i
        for z, w, h, m in [
            (0.064, 0.735, 0.146, M.cut),
            (0.196, 0.663, 0.118, M.trim),
            (0.429, 0.579, 0.385, M.foot),
            (0.637, 0.642, 0.085, M.trim),
            (0.711, 0.563, 0.077, M.cut),
            (1.47, 0.471, 1.46, M.ivory),
            (2.194, 0.51, 0.086, M.trim),
            (2.277, 0.592, 0.092, M.ivory),
            (2.375, 0.714, 0.118, M.trim),
        ]:
            box((x, PORCH, z), (w, w, h), m, 0.012)
        for z, w in [
            (0.26, 0.64),
            (0.351, 0.588),
            (0.583, 0.599),
            (0.698, 0.615),
            (0.769, 0.504),
            (2.103, 0.504),
            (2.233, 0.556),
            (2.327, 0.657),
            (2.427, 0.743),
        ]:
            box((x, PORCH, z), (w, w, 0.034), M.cut if z < 1 else M.trim, 0.006)
    for i in (-1, 0, 1):
        x = SPAN * i
        r = SPAN / 2 - 0.24
        arch(x, 2.5, 3.00, 2.43, r, 3.961, M.wall, 1.185)
        for sign in (-1, 1):
            box((x + sign * (SPAN * 0.5 - 0.12), 2.75, 3.195), (0.241, 0.50, 1.53), M.wall)
        archband(x, 3, 2.43, r, 0.163, 0.036, M.trim, 17, 1.185, 0.004, keystone=0.076)
        archband(x, 3.035, 2.43, r + 0.154, 0.041, 0.042, M.ivory, 1, 1.337, 0.003)
        archband(x, 2.504, 2.43, r, 0.098, 0.023, M.trim, 1, 1.185, 0.001, True)
        archband(x, 2.514, 2.43, r - 0.011, 0.024, 0.502, M.cut, 21, 1.174, 0.001)
    block((-5.16, -0.04, 3.75), (5.16, 2.524, 4.133), M.ivory)
    for z, w, d, h, m in [
        (3.871, 10.37, 0.586, 0.093, M.ivory),
        (3.966, 10.58, 0.73, 0.115, M.trim),
        (4.072, 10.63, 0.788, 0.093, M.ivory),
        (4.148, 10.6, 0.759, 0.066, M.cut),
    ]:
        box((0, 2.78, z), (w, d, h), m, 0.01)
        for s in [-1, 1]:
            box((s * (w / 2 - 0.109), 1.296, z), (0.216, 2.65, h), m, 0.009)
    block((-5.12, -0.008, 4.136), (5.12, 2.594, 4.168), M.floor, 0.004)
    for i in range(-11, 12):
        box((i * 0.45, 1.256, 3.671), (0.121, 2.614, 0.192), M.beam, 0.007, grain=1)
    # Upper wrought balustrade
    group("04 | Balcony • ironwork")
    for x in (-4.905, -1.635, 1.635, 4.905):
        box((x, 2.827, 4.605), (0.419, 0.424, 1.02), M.ivory, 0.014)
        for z, w, h in [
            (4.198, 0.509, 0.125),
            (4.294, 0.461, 0.061),
            (5.02, 0.477, 0.066),
            (5.103, 0.544, 0.099),
            (5.17, 0.504, 0.052),
        ]:
            box((x, 2.827, z), (w, w, h), M.trim, 0.01)

    def railing(l):
        for h, w in [(4.271, 0.052), (4.955, 0.04), (5.055, 0.064)]:
            box((0, 0, h), (l, w, w * 0.71), M.rail, 0.005, grain=0)
        for j, x in enumerate(seq(-l / 2 + 0.038, l / 2 - 0.038, 20)):
            rod((x, 0, 4.267), (x, 0, 5.062), 0.011, M.rail, 8)
            if j % 4 == 2:
                for s in (-1, 1):
                    bend(
                        [
                            (x, 0, 4.39),
                            (x + 0.076 * s, 0, 4.496),
                            (x + 0.097 * s, 0, 4.64),
                            (x + 0.084 * s, 0, 4.79),
                            (x + 0.031 * s, 0, 4.773),
                            (x + 0.049 * s, 0, 4.719),
                        ],
                        0.008,
                        M.rail,
                        6,
                        3,
                    )
                for z in [4.375, 4.866]:
                    cyl((x, 0, z), 0.032, 0.041, M.iron, 10, 0.005)

    for j in (-1, 0, 1):
        with Local((j * SPAN, 2.823, 0)):
            railing(2.865)
    for s in (-1, 1):
        with Local((4.905 * s, 1.312, 0), pi * 0.5):
            railing(2.64)


def shutter(w, h, s, tilt=0):
    # hinge axis is the local origin
    w = w * s
    ww = abs(w)
    with Local((0, 0, 0), s * tilt):
        for x in (0.053 * s, w - 0.053 * s):
            box((x, 0, h / 2), (0.102, 0.071, h), M.green, 0.005, grain=2)
        for z in (0.073, h * 0.499, h - 0.06):
            box((w / 2, 0, z), (ww - 0.19, 0.068, 0.122), M.green, 0.004, grain=0)
        for a, b in [(0.142, h * 0.499 - 0.068), (h * 0.499 + 0.068, h - 0.13)]:
            for z in seq(a, b, round((b - a) / 0.058)):
                box((w * 0.5, 0, z), (ww - 0.179, 0.023, 0.074), M.green, 0.0016, (rad(33), 0, 0), 0)
        for z in (0.178, h - 0.177):
            cyl((0.023 * s, 0.018, z), 0.017, 0.16, M.iron, 10)
            box((0.142 * s, 0.04, z), (0.271, 0.012, 0.034), M.iron, 0.004)
            for x in (0.082, 0.219):
                ball((x * s, 0.049, z), 0.009, M.rail, 7)
        torus((w * 0.8, 0.074, 0.56), 0.039, 0.006, M.iron, 16, 6, (pi / 2, 0, 0))


def window(w, h, shutters=True, angle=(0.084, 0.12), interior=False, upper=False, border=True):
    framewood = M.wood if not upper else M.door
    if border:
        for s in (-1, 1):
            box(((w / 2 + 0.081) * s, 0.019, h / 2), (0.17, 0.089, h), M.ivory, 0.01)
            box(((w / 2 + 0.014) * s, 0.066, h / 2), (0.039, 0.032, h + 0.001), M.trim, 0.004)
        for z, b, th, dep in [
            (-0.061, 0.244, 0.123, 0.252),
            (h + 0.083, 0.204, 0.17, 0.09),
            (h + 0.185, 0.263, 0.059, 0.169),
        ]:
            box((0, 0.021, z), (w + b * 2, dep, th), M.trim if z < 0 else M.ivory, 0.011)
        box((0, -0.182, -0.025), (w + 0.12, 0.72, 0.064), M.trim, 0.006)
    for s in (-1, 1):
        box((s * (w / 2 - 0.047), -0.194, h / 2), (0.098, 0.171, h + 0.018), framewood, 0.008, grain=2)
        box((s * (w / 2 - 0.095), -0.191, h / 2), (0.026, 0.143, h), M.door, 0.003, grain=2)
        if shutters:
            with Local(((w / 2 + 0.028) * s, 0.144, 0.01)):
                shutter(w * 0.51, h - 0.015, s, angle[0 if s < 0 else 1])
        for side in (-1, 1):
            box(
                (s * (w / 4 - 0.037) + side * (w / 4 - 0.076), -0.177, h * 0.5),
                (0.055, 0.076, h - 0.08),
                framewood,
                0.0032,
                grain=2,
            )
        for z in seq(0.061, h - 0.061, 4 if h > 2 else 3):
            box(
                (s * (w / 4 - 0.037), -0.182, z),
                (w * 0.5 - 0.078, 0.061, 0.043 if 0.13 < z < h - 0.1 else 0.098),
                framewood,
                0.003,
                grain=0,
            )
        box((0.082 * s, -0.255, 0.938), (0.032, 0.039, 0.18), M.brass, 0.006)
        rod((0.087 * s, -0.279, 0.956), (0.185 * s, -0.32, 0.956), 0.014, M.brass)
        if h > 2:
            box((s * w / 4, -0.18, 0.239), (w / 2 - 0.1, 0.079, 0.345), M.door, 0.009, grain=2)
    patch(
        [
            (-w * 0.49, -0.174, 0.01),
            (w * 0.49, -0.174, 0.01),
            (w * 0.49, -0.174, h),
            (-w * 0.49, -0.174, h),
        ],
        M.glassD if upper else M.glass,
    )
    if upper:
        for s in [-1, 1]:
            for i in range(9):
                xx = s * (w / 2 - 0.043 - i * 0.039)
                dep = -0.47 + 0.048 * sin(i * 2.05 + s * 1.9)
                box((xx, dep, h / 2), (0.052, 0.07, h - 0.07), M.beige, 0.008, grain=2)


def entrance():
    group("05 | Entrance • chestnut")
    w = 2.08
    z = 2.22
    for sign in (-1, 1):
        for j in range(6):
            box(
                (sign * (1.04 + 0.104), 0.041, (j + 0.5) * z / 6),
                (0.214, 0.134, z / 6 - 0.004),
                M.trim,
                0.005,
            )
        for zz, ww, hh in [
            (0.076, 0.28, 0.155),
            (0.182, 0.246, 0.052),
            (2.135, 0.237, 0.046),
            (2.208, 0.288, 0.084),
        ]:
            box((sign * 1.142, 0.064, zz), (ww, 0.191, hh), M.cut, 0.006)
        box((sign * 1.014, -0.209, 1.11), (0.087, 0.267, 2.23), M.door, 0.009, grain=2)
        box((sign * 0.956, -0.209, 1.11), (0.041, 0.198, 2.23), M.wood, 0.006, grain=2)
        # Double doors opened out towards porch
        with Local((sign * 0.993, -0.095, 0.02), sign * rad(u(8, 13))):
            # local Y runs from the hinge to the nose of the door
            box((0, 0.489, 1.056), (0.064, 0.975, 2.105), M.door, 0.005, grain=2)
            for x in [-0.039, 0.039]:
                for y in (0.068, 0.909):
                    box((x, y, 1.069), (0.036, 0.131, 2.137), M.wood, 0.007, grain=2)
                for zz, h in [(2.064, 0.138), (1.035, 0.142), (0.112, 0.222)]:
                    box((x, 0.49, zz), (0.033, 0.726, h), M.wood, 0.006, grain=1)
                for y in (0.313, 0.666):
                    for z0, h in [(0.584, 0.66), (1.548, 0.814)]:
                        box((x, y, z0), (0.039, 0.291, h - 0.053), M.door, 0.009, grain=2)
                        for sg in (-1, 1):
                            box((x * 1.44, y + sg * 0.149, z0), (0.027, 0.028, h), M.wood, 0.005, grain=2)
                            box(
                                (x * 1.44, y, z0 + sg * h * 0.49),
                                (0.026, 0.31, 0.034),
                                M.wood,
                                0.006,
                                grain=1,
                            )
                box((x * 1.62, 0.813, 0.974), (0.017, 0.089, 0.354), M.brass, 0.006, grain=2)
                s1 = 1 if x > 0 else -1
                rod((x, 0.81, 1.023), (x + s1 * 0.089, 0.81, 1.023), 0.023, M.brass, 16)
                ball((x + s1 * 0.106, 0.81, 1.023), (0.048, 0.052, 0.052), M.brass, 20)
                cyl((x + s1 * 0.052, 0.81, 0.91), 0.012, 0.032, M.iron, 10, rot=(0, pi / 2, 0))
            for zh in (0.32, 1.1, 1.943):
                cyl((0.016, 0.018, zh), 0.026, 0.181, M.iron, 12, 0.004)
                box((-0.072 * sign, 0.15, zh), (0.018, 0.332, 0.052), M.iron, 0.004)
    archband(0, 0, z, 1.04, 0.205, 0.115, M.trim, 15, b=0.005, keystone=0.078)
    archband(0, 0.08, z, 1.248, 0.048, 0.058, M.cut, 1, b=0.002)
    archband(0, -0.346, z, 0.941, 0.114, 0.228, M.wood, 1, b=0.003)
    box((0, -0.214, 2.184), (1.956, 0.196, 0.126), M.door, 0.009, grain=0)
    patch([(0.988 * cos(a), -0.192, z + 0.988 * sin(a)) for a in seq(0, pi, 40)], M.glass)
    for a in seq(0, pi, 8)[1:-1]:
        rod(
            (0.208 * cos(a), -0.178, z + 0.208 * sin(a)),
            (0.944 * cos(a), -0.178, z + 0.944 * sin(a)),
            0.02,
            M.door,
            10,
        )
    archband(0, -0.207, z, 0.194, 0.046, 0.073, M.door, 1, b=0.002)
    archband(0, -0.189, z, 0.623, 0.025, 0.039, M.iron, 1, b=0.001)
    box((0, -0.252, 0.021), (2.09, 0.742, 0.059), M.trim, 0.009)
    for s in (-1, 1):
        box((s * 1.101, -0.488, 1.1), (0.154, 0.102, 2.21), M.wood, 0.007, grain=2)
    archband(0, -0.445, z, 1.024, 0.161, 0.081, M.wood, 1, b=0.003, reverse=True)


def lamps(x, y, z):
    with Local((x, y, z)):
        cyl((0, 0, 0.194), 0.123, 0.066, M.rail, 16, 0.007, (pi / 2, 0, 0))
        bend(
            [(0, 0, 0.229), (0, 0.143, 0.34), (0, 0.31, 0.38), (0, 0.36, 0.33), (0, 0.36, 0.231)],
            0.022,
            M.rail,
            10,
        )
        with Local((0, 0.36, 0)):
            lathe(
                O,
                [
                    (0, -0.272),
                    (0.042, -0.245),
                    (0.053, -0.209),
                    (0.127, -0.19),
                    (0.131, -0.159),
                    (0.105, -0.14),
                ],
                M.rail,
                6,
                smooth=False,
            )
            lathe(
                O,
                [
                    (0.167, 0.137),
                    (0.172, 0.15),
                    (0.172, 0.17),
                    (0.148, 0.175),
                    (0.061, 0.259),
                    (0.046, 0.269),
                    (0.034, 0.292),
                    (0, 0.303),
                ],
                M.rail,
                6,
                smooth=False,
            )
            for i in range(6):
                rod(xy(i * pi / 3, 0.115, -0.16), xy(i * pi / 3, 0.148, 0.15), 0.008, M.rail, 6)
            lathe(O, [(0.111, -0.16), (0.146, 0.15)], M.glass, 6, smooth=False)
            cyl((0, 0, -0.105), 0.038, 0.078, M.brass, 16)
            ball(O, (0.046, 0.046, 0.073), M.porcelain)


def build():
    log("Villa")
    house()
    loggia()
    group("05 | Joinery • louvres")
    for i in (-2, -1, 0, 1, 2):
        x = i * SPAN
        if i:
            with Local((x, 0, 0.87)):
                window(
                    1.26,
                    1.95,
                    True,
                    [(0.34, 0.12), (0.08, 0.16), (0.1, 0.1), (0.13, 0.11), (0.13, 0.66)][i + 2],
                )
        low = 4.93 if abs(i) > 1 else 4.17
        with Local((x, 0, low)):
            window(
                1.22 if i else 1.55,
                6.86 - low,
                True,
                [(0.132, 0.16), (0.34, 0.166), (0.087, 0.143), (0.1, 0.53), (0.097, 0.12)][i + 2],
                upper=True,
            )
    entrance()
    for s in [-1, 1]:
        lamps(s * 1.767, 0.012, 2.161)
    # Clear opening for the kitchen's cross-light
    with Local((5.338, -4.15, 1.13), -pi / 2):
        window(1.82, 1.87, False)
    flush()
    log("Villa built")
