from domestic import *


def knob(x, y, z, m=None, r=0.022):
    m = m or M.brass
    rod((x, y, z), (x, y + 0.032, z), r * 0.431, m, 12)
    cyl((x, y + 0.004, z), r * 0.884, 0.008, m, 18, 0.001, (pi / 2, 0, 0))
    ball((x, y + 0.039, z), (r, r * 0.742, r), m, 16)


def panel(x, y, z, w, h, mat=None, kn=0, drawer=False, glazed=False):
    mat = mat or M.kitchen
    s = min(0.078, h * 0.243, w * 0.184)
    if glazed:
        patch(
            [
                (x - w / 2, y, z - h / 2),
                (x - w / 2, y, z + h / 2),
                (x + w / 2, y, z + h / 2),
                (x + w / 2, y, z - h / 2),
            ],
            M.glass,
        )
    else:
        box((x, y - 0.006, z), (w, 0.026, h), mat, 0.002, grain=0 if drawer else 2)
        box((x, y + 0.008, z), (w - s * 2.62, 0.018, h - s * 2.59), mat, 0.005, grain=0 if drawer else 2)
    for j in [-1, 1]:
        box((x + j * (w - s) * 0.5, y + 0.01, z), (s, 0.041, h), mat, 0.0034, grain=2)
        box((x, y + 0.011, z + j * (h - s) * 0.5), (w - s * 2, 0.041, s), mat, 0.0034, grain=0)
        box(
            (x + j * (w / 2 - s * 1.116), y + 0.017, z),
            (s * 0.254, 0.022, h - s * 2),
            mat,
            0.0029,
            grain=2,
        )
        box(
            (x, y + 0.017, z + j * (h / 2 - s * 1.116)),
            (w - s * 2, 0.022, 0.234 * s),
            mat,
            0.0029,
            grain=0,
        )
    if drawer:
        knob(x, y + 0.019, z)
    elif kn:
        knob(x + kn * (w / 2 - 0.065), y + 0.024, z + h * 0.276)
        for k in [-1, 1]:
            cyl((x - kn * (w / 2 - 0.006), y + 0.037, z + k * h * 0.3), 0.0083, 0.071, M.iron, 10, 0.002)
    if glazed:
        box((x, y + 0.012, z), (0.025, 0.031, h - 0.133), mat, 0.002, grain=2)
        for j in [-1, 1]:
            box((x, y + 0.013, z + j * h * 0.152), (w - 0.154, 0.03, 0.027), mat, 0.002, grain=0)


def bank(a, b, doors=3, m=None, h=0.868, drawers=True):
    mid = (a + b) / 2
    w = b - a
    m = m or M.kitchen
    box((mid, 0.313, 0.068), (w - 0.041, 0.521, 0.128), M.door, 0.006, grain=0)
    box((mid, 0.29, h / 2 + 0.032), (w, 0.577, h - 0.09), m, 0.006, grain=0)
    box((mid, 0.553, 0.12), (w + 0.016, 0.081, 0.061), m, 0.007, grain=0)
    for i in range(doors):
        W = w / doors
        x = a + W * (i + 0.5)
        if drawers:
            panel(x, 0.591, h - 0.11, W - 0.012, 0.178, m, drawer=True)
        hh = h - (0.346 if drawers else 0.172)
        panel(x, 0.592, 0.147 + hh / 2, W - 0.012, hh, m, 1 if i % 2 == 0 else -1)


def shelf(x, y, z, w, d=0.283, m=None):
    m = m or M.wood
    box((x, y + d * 0.47, z), (w, d, 0.049), m, 0.006, grain=0)
    box((x, y + d * 0.954, z - 0.018), (w + 0.018, 0.026, 0.047), m, 0.004, grain=0)
    for s in [-1, 1]:
        q = x + s * w * 0.381
        box((q, y + 0.039, z - 0.129), (0.054, 0.072, 0.241), m, 0.006, grain=2)
        plank((q, y + 0.063, z - 0.211), (q, y + d * 0.811, z - 0.038), 0.044, 0.046, m, 0.004)
        box((q, y + d * 0.447, z - 0.054), (0.067, d * 0.83, 0.064), m, 0.006, grain=1)


def majolica(x0, x1, wall, z0, z1, size=0.172, decor=True):
    # tile by tile, with a slightly irregular bed and 2 mm lime joints
    box(((x0 + x1) * 0.5, wall + 0.004, (z0 + z1) * 0.5), (x1 - x0, 0.014, z1 - z0), M.sand, 0.003)
    n = round((x1 - x0) / size)
    k = round((z1 - z0) / size)
    w = (x1 - x0) / n
    h = (z1 - z0) / k
    for j in range(k):
        for i in range(n):
            x = x0 + (i + 0.5) * w
            z = z0 + (j + 0.5) * h
            b = wall + 0.014 + u(0, 0.00115)
            q = u(-0.007, 0.007)
            box((x, b, z), (w - 0.002, 0.018, h - 0.002), M.tile, 0.0025, (0, q, 0))
            if (decor and ((i + j) % 2 == 1 or j == k - 1)) or (not decor and i % 4 == 0 and j == 0):
                with Local((x, b + 0.0092, z), (0, q + pick([0, pi]), 0)):
                    patch(
                        [
                            (-w * 0.482, 0, -h * 0.481),
                            (-w * 0.482, 0, h * 0.481),
                            (w * 0.482, 0, h * 0.481),
                            (w * 0.482, 0, -h * 0.481),
                        ],
                        M.faience,
                        uv=[(0.012, 0.012), (0.012, 0.988), (0.988, 0.988), (0.988, 0.012)],
                    )


def jar(p, r=0.062, h=0.16, m=None, label=True):
    m = m or M.white
    pf = [
        (0, 0.007),
        (0.84, 0),
        (0.97, 0.06),
        (1, 0.15),
        (0.97, 0.733),
        (0.892, 0.815),
        (0.838, 0.846),
        (0.937, 0.882),
        (0.937, 0.93),
        (0.91, 0.95),
        (0.79, 0.95),
        (0.79, 0.84),
    ]
    with Local(p):
        lathe(O, [(a * r, b * h) for a, b in pf], m, 36)
        lathe(
            O,
            [
                (0, 0.929 * h),
                (0.89 * r, 0.925 * h),
                (0.98 * r, 0.947 * h),
                (0.938 * r, 0.98 * h),
                (0.419 * r, 1.007 * h),
                (0, 1.014 * h),
            ],
            M.kitchen if rnd() > 0.449 else m,
            32,
        )
        ball((0, 0, h * 1.049), (0.24 * r, 0.24 * r, 0.081 * h), M.wood if rnd() > 0.334 else M.brass, 12)
        if label:
            for b in [0.185, 0.739]:
                torus((0, 0, h * b), r * 0.995, 0.00167, M.blue, 34)
            for j in range(14):
                a = j * tau / 14
                ball(xy(a, r * 0.991, h * 0.631), (0.0037, 0.0057, 0.009), M.blue, 7, (0.71, 0.0, a))


def dishes(p, r=0.1, count=6, style=0):
    for j in range(count):
        plate(
            V(p) + V((u(-0.005, 0.005), u(-0.004, 0.004), j * 0.012)),
            r,
            M.white if style != 1 else M.tile,
            0.0175,
            ring=(j % 3 == 0 and style != 2),
        )


def dishes_bowls(p, r=0.084, count=3):
    for j in range(count):
        bowl(
            V(p) + V((u(-0.004, 0.004), u(-0.003, 0.003), j * 0.019)),
            r,
            M.porcelain,
            1 if j == 0 else None,
        )


def hook(x, y, z):
    bend(
        [
            (x, y, z + 0.024),
            (x, y - 0.029, z + 0.012),
            (x, y - 0.031, z - 0.013),
            (x, y, z - 0.029),
            (x, y + 0.01, z - 0.066),
            (x, y + 0.04, z - 0.086),
            (x, y + 0.062, z - 0.071),
            (x, y + 0.056, z - 0.05),
        ],
        0.0042,
        M.iron,
        6,
        4,
    )


def pots(x, y, z, r, h, m):
    with Local((x, y, z)):
        lathe(
            O,
            [
                (0, 0.0),
                (0.76 * r, 0),
                (0.894 * r, 0.014),
                (0.97 * r, 0.034),
                (r, h - 0.006),
                (0.997 * r, h),
                (0.966 * r, h),
                (0.894 * r, 0.043),
                (0.85 * r, 0.022),
                (0, 0.022),
            ],
            m,
            32,
        )
        torus((0, 0, h * 0.95), r, 0.007, M.brass, 28)
        for s in [-1, 1]:
            bend(
                [
                    (s * r * 0.94, -0.042, h - 0.042),
                    (s * (r + 0.033), -0.042, h - 0.036),
                    (s * (r + 0.039), 0, h - 0.032),
                    (s * (r + 0.032), 0.042, h - 0.036),
                    (s * r * 0.94, 0.042, h - 0.042),
                ],
                0.0052,
                M.iron,
            )


def cooker():
    group("25 | Range • copper and iron")
    with Local((-1.072, 0, 0)):
        box((0, 0.34, 0.431), (1.058, 0.693, 0.808), M.iron, 0.022)
        for x in [-0.482, 0.482]:
            for y in [0.119, 0.616]:
                cyl((x, y, 0.075), 0.03, 0.15, M.iron, 13)
            box((x, 0.681, 0.416), (0.061, 0.039, 0.691), M.steel, 0.007)
        box((0, 0.678, 0.387), (0.911, 0.063, 0.568), M.rail, 0.034)
        box((0, 0.702, 0.407), (0.809, 0.044, 0.375), M.black, 0.021)
        box((0, 0.714, 0.395), (0.776, 0.029, 0.327), M.glassD, 0.012)
        box((0, 0.69, 0.774), (1.04, 0.054, 0.127), M.steel, 0.011, grain=0)
        for x in seq(-0.428, 0.428, 6):
            cyl((x, 0.732, 0.776), 0.037, 0.057, M.black, 24, 0.007, (pi / 2, 0, 0))
            cyl((x, 0.764, 0.776), 0.026, 0.016, M.brass, 24, 0.002, (pi / 2, 0, 0))
            box((x, 0.775, 0.784), (0.003, 0.005, 0.02), M.iron, 0.001)
        for x in [-0.363, 0.363]:
            rod((x, 0.70, 0.619), (x, 0.774, 0.619), 0.023, M.brass)
        rod((-0.45, 0.772, 0.619), (0.45, 0.772, 0.619), 0.018, M.brass, 14)
        dishtowel(True)
        box((0, 0.34, 0.871), (1.067, 0.707, 0.072), M.chrome, 0.012)
        box((0, 0.34, 0.901), (1.022, 0.639, 0.029), M.iron, 0.005)
        for x in [-0.331, 0, 0.327]:
            for y in [0.182, 0.49]:
                cyl((x, y, 0.928), 0.091, 0.024, M.rail, 21, 0.005)
                cyl((x, y, 0.944), 0.064, 0.02, M.iron, 28, 0.003)
                torus((x, y, 0.955), 0.11, 0.005, M.black, 24, 6)
                for i in range(4):
                    v = xy(i * pi / 2 + 0.2)
                    plank(
                        V((x, y, 0.956)) + v * 0.044,
                        V((x, y, 0.959)) + v * 0.135,
                        0.012,
                        0.013,
                        M.rail,
                        0.001,
                    )
        place("pot_enamel_01", (-0.279, 0.38, 0.965), -0.203, 1.183)
        place("brass_pan_01", (0.169, 0.444, 0.965), -0.57, 1.203)
        moka((0.286, 0.184, 0.962), 0.18, 0.95)
        # Old lime-plastered canopy
        box((0, 0.367, 2.102), (1.695, 0.838, 0.191), M.inner, 0.017)
        box((0, 0.367, 2.016), (1.724, 0.862, 0.101), M.beam, 0.012, grain=0)
        box((0, 0.391, 1.969), (1.615, 0.779, 0.025), M.iron, 0.005)
        box((0, 0.193, 3.057), (0.856, 0.462, 1.379), M.inner, 0.012)
        vv = []
        for z, w, y in [
            (2.161, 0.838, 0.786),
            (2.276, 0.778, 0.756),
            (2.387, 0.683, 0.688),
            (2.579, 0.57, 0.59),
            (2.764, 0.486, 0.492),
            (2.955, 0.431, 0.427),
            (3.223, 0.407, 0.412),
        ]:
            vv += [(-w, -0.017, z), (w, -0.017, z), (w, y, z), (-w, y, z)]
        ff = []
        for j in range(6):
            for i in range(1, 4):
                k = (i + 1) % 4
                ff.append((j * 4 + i, j * 4 + k, (j + 1) * 4 + k, (j + 1) * 4 + i))
        batch(M.inner, 0.005).add(vv, ff)
        for x in [-0.762, 0.762]:
            box((x, 0.146, 1.806), (0.094, 0.219, 0.399), M.beam, 0.008, grain=2)
            plank((x, 0.19, 1.668), (x, 0.612, 1.991), 0.104, 0.093, M.beam, 0.007)
        # Utensil rail and pans
        rod((-0.761, 0.13, 1.79), (0.761, 0.13, 1.79), 0.012, M.brass, 12)
        for i in [-0.667, 0.667]:
            rod((i, 0.013, 1.79), (i, 0.141, 1.79), 0.016, M.brass)
        for j, x in enumerate([-0.519, -0.208, 0.024, 0.139, 0.293, 0.528]):
            hook(x, 0.132, 1.79)
            a = u(-0.103, 0.117)
            with Local((x, 0.17, 1.713), (0, a, 0)):
                if j in (0, 1, 5):
                    rad0 = [0.159, 0.126, 0, 0, 0, 0.141][j]
                    mat = M.copper if j != 1 else M.iron
                    rod(O, (0, 0, -0.321), 0.013, M.iron, 10)
                    torus((0, 0, -0.005), 0.014, 0.004, M.iron, 14, 6, (pi / 2, 0, 0))
                    lathe(
                        (0, 0.082, -0.363),
                        [
                            (0, 0.0),
                            (rad0 * 0.807, 0),
                            (rad0 * 0.938, 0.013),
                            (rad0, 0.063),
                            (rad0, 0.071),
                            (rad0 - 0.006, 0.071),
                            (rad0 - 0.019, 0.014),
                            (0, 0.011),
                        ],
                        mat,
                        40,
                        (pi / 2, 0, 0),
                    )
                    torus((0, 0.083, -0.363), rad0 * 0.776, 0.003, M.iron, 42, 6, (pi / 2, 0, 0))
                else:
                    ll = u(0.292, 0.419)
                    rod(O, (0, 0, -ll), 0.0089, M.kitchen if j == 3 else M.chrome, 9)
                    ball(
                        (0, 0.007, -ll),
                        (0.037, 0.027, 0.05 if j == 2 else 0.069),
                        M.kitchen if j == 3 else M.chrome,
                        16,
                    )


def sink():
    group("26 | Sink • window")
    with Local((0.938, 0, 0)):
        # Stone apron sink and wall-mounted bridge tap
        box((0, 0.666, 0.771), (0.822, 0.156, 0.279), M.white, 0.032)
        for x in [-0.367, 0.367]:
            box((x, 0.37, 0.786), (0.089, 0.556, 0.249), M.white, 0.02)
        box((0, 0.14, 0.792), (0.838, 0.131, 0.247), M.tile, 0.01)
        box((0, 0.41, 0.68), (0.69, 0.42, 0.031), M.porcelain, 0.014)
        cyl((0.04, 0.331, 0.695), 0.052, 0.007, M.chrome, 23)
        for x in [-0.171, 0.171]:
            cyl((x, 0.151, 1.0), 0.029, 0.194, M.brass, 21, 0.004)
            cyl((x, 0.151, 0.929), 0.048, 0.029, M.brass, 24, 0.005)
            cyl((x, 0.151, 1.116), 0.014, 0.079, M.brass, 14)
            cyl((x, 0.151, 1.147), 0.026, 0.024, M.porcelain, 16, 0.006)
            for a in [0, pi / 2]:
                v = xy(a, 0.059)
                rod(V((x, 0.15, 1.144)) - v, V((x, 0.15, 1.144)) + v, 0.009, M.brass, 10)
        rod((-0.178, 0.151, 1.058), (0.178, 0.151, 1.058), 0.016, M.brass, 10)
        bend(
            [
                (0, 0.151, 1.046),
                (0, 0.151, 1.22),
                (0, 0.205, 1.301),
                (0, 0.285, 1.317),
                (0, 0.399, 1.282),
                (0, 0.439, 1.185),
            ],
            0.015,
            M.brass,
            12,
            6,
        )
        cyl((0, 0.438, 1.184), 0.02, 0.051, M.brass, 16, 0.004)
        dishtowel()
        for i in [-1, 1]:
            panel(i * 0.195, 0.592, 0.399, 0.383, 0.492, M.dresser, -i)
        for x in [-0.731, 0.706]:
            base = pot_scan((x, 0.05, 1.121), 0.104)
            if x < 0:
                herb(base, 0.59, 0)
            else:
                # Keep the same random sequence for surrounding objects.
                u(0, tau)
                R.randrange(3)
                windowsill_geranium(base)
        bottle((0.446, 0.016, 1.126), 0.784, M.bottle, True, False)
        # Sheer cotton at the east window
        rod((-1.038, 0.136, 3.032), (1.038, 0.136, 3.032), 0.016, M.door, 14)
        # Keep the lower edge of the cotton clear of the plants on the sill.
        for s in [-1, 1]:
            hanging_cloth(
                (s * 0.803, 0.132, 3.016),
                0.378 if s > 0 else 0.323,
                1.365 if s > 0 else 1.378,
                mat=M.curtain,
                fall=0.088,
                tip=-s * 0.088,
            )
            for i in range(6):
                torus(
                    (s * 0.803 + (i - 2.5) * 0.059, 0.132, 3.031),
                    0.026,
                    0.0039,
                    M.brass,
                    12,
                    5,
                    (0, pi / 2, 0),
                )


def upper_cupboard(x, y, z, w=1.3):
    box((x, y + 0.013, z), (w, 0.045, 1.414), M.door, 0.003, grain=0)
    for s in [-1, 1]:
        box((x + s * (w / 2 - 0.028), y + 0.156, z), (0.061, 0.343, 1.454), M.door, 0.006, grain=2)
        panel(x + s * (w / 4 - 0.023), y + 0.339, z, w * 0.5 - 0.074, 1.326, M.door, -s, glazed=True)
    for a in [-0.682, -0.24, 0.211, 0.687]:
        box((x, y + 0.148, z + a), (w, 0.336, 0.05), M.wood, 0.004, grain=0)
    for zz in [z - 0.731, z + 0.748]:
        box((x, y + 0.175, zz), (w + 0.082, 0.413, 0.076), M.door, 0.008, grain=0)
    for s in [-1, 1]:
        dishes((x + s * 0.314, y + 0.157, z - 0.654), 0.119, 9)
        jar((x + s * 0.401, y + 0.158, z - 0.214), 0.096, 0.273, M.blue)
        dishes_bowls((x + s * 0.174, y + 0.166, z - 0.215), 0.101, 5)
        for j in range(3):
            bottle(
                (x + s * (0.126 + 0.129 * j), y + 0.176, z + 0.248),
                u(0.736, 1.2),
                M.bottle,
                cap=True,
                label=True,
            )


def build():
    R.seed(924)
    group("24 | Kitchen • cabinetry")
    with Local((4.935, -5.08, 0), pi / 2):
        bank(-2.329, -1.606, 1, M.dresser)
        bank(-0.538, 0.524, 2, M.dresser)
        bank(1.355, 2.824, 3, M.dresser)
        box((0.94, 0.316, 0.408), (0.856, 0.539, 0.769), M.dresser, 0.012)
        for a, b in [(-2.326, -1.607), (-0.545, 0.549), (1.328, 2.852)]:
            box(((a + b) * 0.5, 0.317, 0.883), (b - a, 0.714, 0.078), M.counter, 0.009)
            box(((a + b) * 0.5, 0.648, 0.869), (b - a, 0.081, 0.061), M.trim, 0.01)
        majolica(-2.31, 0.014, 0.01, 0.921, 1.976, 0.163)
        majolica(0.011, 1.853, 0.01, 0.923, 1.113, 0.17, False)
        majolica(1.858, 2.859, 0.01, 0.922, 1.579, 0.841 / 5, False)
        cooker()
        sink()
        group("27 | Kitchen • small wares")
        place("wooden_cutting_board", (-0.049, 0.432, 0.922), 0.22)
        place("wooden_spoon", (0.112, 0.45, 0.964), -0.39, s=0.854)
        for j in range(3):
            place("yellow_onion", (-0.174 + 0.113 * j, 0.396, 0.966), u(0, tau), 0.942)
        with Local((0.334, 0.241, 0.93)):
            jar(O, 0.059, 0.186, M.blue)
            for j in range(6):
                v = xy(u(0, tau), u(0.067, 0.339), 1).normalized()
                base = Z * 0.124 + v * 0.051
                rod(base, base + v * 0.201, 0.0055, M.kitchen, 8)
                ball(base + v * 0.235, (0.024, 0.009, 0.039), M.wood, 11, (0.171, 0.054, u(0, pi)))
        for j in range(3):
            place("wine_bottles_01", (-0.317 + j * 0.114, 0.111, 0.926), u(0, tau), 1.023, idx=j)
        place("brass_pot_01", (-1.954, 0.358, 0.924), 1.374, 0.871)
        for i in range(3):
            bottle((-2.208 + 0.109 * i, 0.121, 0.926), u(0.714, 1.176), M.bottle, label=True)
        shelf(2.342, 0.008, 1.712, 0.961, 0.246)
        shelf(2.342, 0.008, 2.247, 0.972, 0.246)
        for j in range(5):
            jar(
                (1.981 + j * 0.182, 0.132, 1.74),
                u(0.058, 0.081),
                u(0.16, 0.259),
                pick([M.white, M.blue, M.claret]),
            )
        dishes((2.141, 0.127, 2.277), 0.094, 9)
        place("jug_01", (2.543, 0.132, 2.274), -1.953, 0.944)
        plate((1.632, 0.361, 0.922), 0.196, M.tile, 0.026)
        bowl((1.646, 0.362, 0.933), 0.171, M.blue)
        state = R.getstate()
        bowlfruit()
        soap()
        R.setstate(state)
        place(
            "wooden_cutting_board", (2.309, 0.197, 0.922), (1.301, 0.0, 0.269), 1.16, c="mid", ground=True
        )
        place("wicker_basket_01", (2.401, 0.419, 0.924), 0.06)
        for j in range(5):
            place(
                "food_pomegranate_01",
                (2.261 + j * 0.074, 0.471 + (-1) ** j * 0.033, 0.963 + j * 0.011),
                u(0, tau),
                0.793,
            )
    with Local((0, -7.416, 0)):
        bank(2.09, 4.278, 4, M.dresser)
        box((3.18, 0.341, 0.887), (2.266, 0.708, 0.089), M.counter, 0.011)
        majolica(2.076, 4.285, 0.015, 0.931, 1.412, 0.17, False)
        upper_cupboard(3.022, 0, 2.28, 1.678)
        for x in [2.382, 2.714]:
            dishes((x, 0.308, 0.933), 0.137, R.randint(4, 9), 1)
        for j in range(5):
            jar(
                (3.14 + j * 0.181, 0.178, 0.936),
                u(0.068, 0.086),
                u(0.164, 0.307),
                pick([M.white, M.blue, M.clay]),
            )
        place("wooden_bowl_01", (3.69, 0.474, 0.932), 0.157, s=1.168)
        for j in range(4):
            place(
                "food_pomegranate_01",
                (3.547 + j * 0.089, 0.471 + (0.036 if j % 2 else -0.028), 0.982 + j * 0.008),
                u(-1, 1),
                0.87,
            )
        place("wooden_stool_01", (3.777, 1.132, 0.0), -0.573)
    # Warm directional sunlight admitted by east window
    area(
        "East opening • reflected sunlight",
        (9.451, -0.99, 4.59),
        (3.569, -5.575, 0.61),
        168.0,
        0.145,
        0.145,
        (1.0, 0.802, 0.547),
        spread=rad(56),
    )


def bowlfruit():
    # A low inner fruit supports a ring of five. Check against the inner curvature.
    with Local((1.646, 0.362, 0.938)):
        place("lemon", (0.003, -0.008, 0.058), (1.14, 0.124, -0.01), 1.068, c="mid")
        for j in range(5):
            a = tau * j / 5 + 0.161
            p = xy(a, 0.088, 0.093 + 0.0053 * cos(a * 3.09))
            place(
                "lemon",
                p,
                (0.97 + 0.459 * sin(a * 2), 0.064, a + 0.148),
                1.013 + 0.051 * cos(a * 5.108),
                c="mid",
            )
        place("lemon", (-0.046, 0.008, 0.151), (1.026, -0.156, 0.62), 1.081, c="mid")
        place("lemon", (0.052, 0.01, 0.156), (0.851, 0.178, -0.613), 1.112, c="mid")
        leaves = Leaves()
        leaves.add((0.041, -0.019, 0.189), (0.977, 0.286, -0.319), 0.103, texture=0)
        leaves.add((0.019, -0.021, 0.183), (0.185, -0.971, -0.146), 0.079, texture=1)
        leaves.create("Kitchen • leaves", M.citrus, 12)


def dishtowel(oven=False):
    if oven:
        mat = pbr(
            "Flax • faded brick",
            "rough_linen",
            0.348,
            (1.721, 0.59, 0.336),
            0.61,
            0.752,
            weather=0.24,
            desat=0.68,
        )
        x = -0.201
        w = 0.289

        def profile(v):
            if v < 0.257:
                return (0.749, 0.463 + 0.153 * (v / 0.257))
            if v < 0.36:
                a = (v - 0.257) * pi / 0.103
                return (0.772 - 0.023 * cos(a), 0.616 + 0.024 * sin(a))
            return (0.795 + 0.023 * sin(pi * (v - 0.36) / 1.11), 0.616 - (v - 0.36) * 0.665)
    else:
        mat = M.stripe
        x = -0.139
        w = 0.299

        def profile(v):
            if v < 0.109:
                return (0.579, 0.826 + 0.057 * v / 0.109)
            if v < 0.168:
                a = pi * 0.5 * (v - 0.109) / 0.059
                return (0.612 - 0.033 * cos(a), 0.883 + 0.034 * sin(a))
            if v < 0.34:
                return (0.612 + 0.103 * (v - 0.168) / 0.172, 0.917)
            if v < 0.403:
                a = pi * 0.5 * (v - 0.34) / 0.063
                return (0.715 + 0.037 * sin(a), 0.88 + 0.037 * cos(a))
            t = (v - 0.403) / 0.597
            return (0.752 + 0.012 * t + 0.038 * t * t + 0.014 * sin(pi * t), 0.88 - 0.415 * t)

    def weave(a, b):
        y, z = profile(b)
        fall = smth((b - 0.335) / 0.665)
        s = a - 0.5
        amp = (
            0.584 * sin(a * 26.22 + 0.3 * sin(b * 5.653) + 1.37 * oven)
            + 0.21 * cos(a * 71.91 + 0.58 * sin(b * 5.66 + a))
            + 0.176 * sin(a * 9.93 + 3 * b)
        )
        wrinkle = (
            0.94 * sin(a * 10.2 + 3.39 * b)
            + 0.35 * sin(a * 5.53 + 7.54 * b)
            + 0.32 * sin(13.26 * b + a * 12.31)
        )
        xx = x + (s * (0.887 + 0.132 * b) + 0.087 * fall * (1 if oven else -1)) * w + 0.0062 * wrinkle
        if b < 0.36 and not oven:
            z += 0.006 * amp + 0.0039
        else:
            if b > 0.341:
                y += 0.0045 * (amp + 1.0) + fall * (0.032 * amp + 0.014 * wrinkle)
            z += 0.013 * fall * wrinkle + fall * (0.022 * s + 0.037 * s * s)
        return (xx, y, z)

    fabric("Tea towel • over the rail" if oven else "Tea towel • wet cotton", 78, 97, weave, mat, 0.0029)
    if oven:
        for v in [0.871, 0.884, 0.919, 0.959]:
            a = [V(weave(k, v)) + Y * 0.0021 for k in seq(0, 1, 65)]
            tube(a, 0.00164, M.beige, 5)


def soap():
    # Saucer and half a cake of olive-oil soap at the edge of the old sink.
    with Local((1.466, 0.147, 0.922), -0.121):
        plate(O, 0.073, M.tile, 0.017)
        box((0, 0, 0.020), (0.087, 0.056, 0.027), M.wax, 0.012, r=0.044)
    with Local((1.274, 0.196, 0.925)):
        for i in range(7):
            p = xy(u(0, tau), u(0.006, 0.041), -0.0026)
            r = u(0.00191, 0.00451)
            ball(p, (r, r, 0.00078), M.glass, 9)


def windowsill_geranium(at):
    # A zonal geranium in the final shot. Petioles and inflorescences have
    # circular cross sections to stay readable against the overexposed window.
    rng = random.Random(81077)
    U = rng.uniform
    vv = []
    ff = []
    cc = []

    def vertex(p, color, f=1.0):
        vv.append(tuple(p))
        cc.append((*[max(0.0004, c * f) for c in color[:3]], 1.0))
        return len(vv) - 1

    def stem(points, radii):
        bend(points, radii, M.stem, 7, 3, n="Pelargonium • stems")

    def emit(name, m):
        mesh("Pelargonium • " + name, vv, ff, m, smooth=True, colors=cc)
        vv.clear()
        ff.clear()
        cc.clear()

    def leaf(root, a, r, tilt):
        # Round scalloped blade with a raised vein fan and a dark zonal mark.
        L = xy(a, cos(tilt), sin(tilt))
        B = xy(a + pi * 0.5)
        roll = U(-0.36, 0.44)
        N = L.cross(B)
        B = B * cos(roll) + N * sin(roll)
        N = L.cross(B)
        v = rng.choice(
            ["557335", "668247", "527031", "587537", "76904c", "45632d", "537431", "61803c", "486930"]
        )
        color = COL(v)[:3]
        phase = U(-0.07, 0.07)
        wave = U(0.16, 0.29)
        middle = vertex(root, color, 1.53)
        n = 56
        begin = len(vv)
        rings = (0.167, 0.389, 0.57, 0.66, 0.745, 0.862, 1.0)
        for j, x in enumerate(rings):
            for k in range(n):
                th = tau * k / n
                ph = th + phase
                teeth = (
                    0.933
                    + 0.061 * cos(ph * 7)
                    + 0.022 * cos(ph * 28 + 0.44)
                    + 0.017 * sin(th * 3 + phase * 9)
                )
                R = r * x * teeth * (0.715 + 0.265 * cos(th)) * (1.0 - 0.7 * max(0.0, -cos(th)) ** 21)
                vein = max(0.0, cos(7 * ph)) ** 8
                h = r * (
                    0.115 * x
                    - 0.103 * x * x
                    - 0.084 * x**6
                    + (0.042 * sin(ph * 5) + 0.028 * sin(9 * th) + 0.051 * cos(7 * ph)) * x**1.15
                    + 0.066 * sin(ph * 2) * x * x
                )
                h += r * (0.014 * vein * x - 0.045 * max(0.0, cos(ph)) * x * x)
                weight = 1 + 0.059 * sin(5 * ph) + U(-0.045, 0.045) + 0.22 * vein
                weight *= [1.11, 1, 0.884, 1.0 - wave, 0.728 + wave * 0.24, 1.012, 1.147][j]
                vertex(root + L * (cos(th) * R) + B * (sin(th) * R) + N * h, color, weight)
                i = begin + j * n + k
                l = begin + j * n + (k + 1) % n
                if j:
                    ff.append((i - n, i, l, l - n))
                else:
                    ff.append((middle, i, l))

    with Local(at):
        axes = []
        for j in range(7):
            a = j * 2.399 + 0.479
            r = 0.023 + 0.065 * (j / 6) ** 0.75
            start = xy(a, 0.019 + j * 0.0046, -0.017)
            end = xy(a, r, 0.165 - 0.011 * j + U(-0.012, 0.016))
            mid = start.lerp(end, 0.48) + xy(a + 0.65, 0.014, 0.003)
            stem([start, mid, end], [0.0062, 0.0046, 0.0027])
            axes.append((start, mid, end))
            for k in range(7):
                f = 0.284 + 0.106 * k + U(-0.037, 0.028)
                point = start.lerp(mid, 2 * f) if f < 0.5 else mid.lerp(end, 2 * f - 1.0)
                angle = a + k * 2.399 + U(-0.25, 0.22)
                length = U(0.024, 0.064) * (1.07 - 0.39 * f)
                head = point + xy(angle, length, U(0.012, 0.053))
                if head.length > 0.198:
                    head.z -= 0.014
                stem([point, point.lerp(head, 0.63) + Z * 0.004, head], [0.0021, 0.00168, 0.00131])
                tilt = U(-1.24, 0.09) + f * 0.312
                leaf(head, angle, U(0.035, 0.062) * (1.148 - 0.27 * f), tilt)
        emit("scalloped leaves", M.rosemary)

        def blossom(p, N, r):
            A = N.orthogonal().normalized()
            B = N.cross(A)
            turn = U(0.0, tau)
            shade = rng.choice(
                ["c72632", "d93841", "fa5c59", "e14742", "df3544", "ed4950", "f55758", "c82f3d"]
            )
            flower = COL(shade)[:3]
            for j in range(5):
                k = tau * j / 5 + turn + U(-0.07, 0.07)
                ex = A * cos(k) + B * sin(k)
                ey = N.cross(ex)
                length = r * U(0.852, 1.113)
                top = U(0.063, 0.353)
                begin = len(vv)
                for i, (x, w) in enumerate(
                    ((0.0, 0.049), (0.334, 0.223), (0.647, 0.348), (0.872, 0.307), (0.972, 0.158))
                ):
                    for b in [-1, 0, 1]:
                        z = (
                            top * x
                            + 0.039 * sin(pi * x)
                            + 0.064 * abs(b) * x
                            + 0.056 * b * x
                            - 0.147 * x**4
                        ) * length
                        pt = p + (ex * (x - 0.119 * b * b * x**3) + ey * (b * w)) * length + N * z
                        v = vertex(pt, flower, [0.48, 0.81, 0.994, 1.148, 1.221][i] * (1 + 0.041 * b))
                        if i and b != -1:
                            ff.append((v - 4, v - 1, v, v - 3))
            ball(p, 0.00172, M.stem, 6, n="Pelargonium • stems")
            core = COL("f5b174")
            l = vertex(p + N * 0.0022, core)
            for i in range(6):
                k = i * tau / 6
                vertex(p + N * 0.00065 + (A * cos(k) + B * sin(k)) * 0.0021, core, 0.825)
                ff.append((l, l + 1 + i, l + 1 + (i + 1) % 6))

        # A few heads at different stages with a fan of fine stalks for each.
        for j, (x, y, z, rad0, num) in enumerate(
            [
                (-0.046, -0.021, 0.246, 0.041, 17),
                (0.094, 0.018, 0.202, 0.033, 13),
                (0.014, 0.091, 0.198, 0.036, 16),
                (-0.087, 0.068, 0.147, 0.029, 10),
                (0.043, -0.048, 0.161, 0.026, 9),
            ]
        ):
            base = axes[j][1]
            c = V((x, y, z))
            top = c - Z * 0.019
            stem([base, base.lerp(top, 0.53) + xy(j, 0.012, 0.011), top], [0.00362, 0.00291, 0.00236])
            for k in range(num):
                a = k * 2.399 + 0.39 * j + U(-0.21, 0.21)
                rr = sqrt((k + 0.38) / num)
                t = xy(a, rr, sqrt(1.0 - rr * rr))
                head = c + t * rad0 * U(0.78, 1.055)
                normal = (t + xy(a + 1.22, 0.18, U(-0.16, 0.11)) + 0.22 * Y).normalized()
                stem([top, top.lerp(head, 0.57) + Z * 0.0054, head], [0.0014, 0.00126, 0.00088])
                blossom(head, normal, U(0.0101, 0.0158) * (1.0 if j < 3 else 0.776))
        emit("coral flowers", M.bloom)
