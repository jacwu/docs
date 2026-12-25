from domestic import *
from hall import stack, bound
from garden import G, FX, FY, TX, TY


def pillows(p, w=0.456, h=0.442, rot0=(-0.246, 0.166, 0.147), mat=None):
    mat = mat or M.stripe
    with Local(p, rot0):

        def spot(x, z, s):
            xx, zz = x * 2 - 1, z * 2 - 1
            prod = max(0, (1 - xx**2) * (1 - zz**2))
            e = prod**0.61
            k = 0.24 * 0.5 * prod**0.39 + 0.003
            wrinkle = 0.006 * (
                exp(-e * 6) * sin(36 * xx + 2 * zz) + exp(-e * 4.5) * sin(32 * zz - 3 * xx)
            )
            return (
                xx * w * 0.5 * (1 - 0.119 * (1 - zz * zz)),
                s * (k + wrinkle) + 0.016 * sin(5 * x) * cos(3 * z),
                zz * h * 0.5 * (1 - 0.063 * (1 - xx * xx)) + 0.02 * (0.5 - x),
            )

        for s in [-1, 1]:
            fabric("Washed cotton • sofa", 54, 43, lambda u, v: spot(u, v, s), mat)
        for i in [0, 1]:
            tube([spot(i, f, 0) for f in seq(0, 1, 51)], 0.0053, M.linen, 6)
            tube([spot(f, i, 0) for f in seq(0, 1, 51)], 0.0053, M.linen, 6)


def seat(p):
    group("34 | Panca • wood and linen")
    with Local(p, 0.021):
        w = 1.684
        for s in [-1, 1]:
            x = s * (w * 0.5 - 0.061)
            for sg in [-1, 1]:
                y = sg * 0.217
                box(
                    (x, y, 0.31 if sg > 0 else 0.447),
                    (0.066, 0.071, 0.623 if sg > 0 else 0.915),
                    M.perg,
                    0.008,
                    (0 if sg > 0 else 0.106, 0, 0),
                    grain=2,
                )
                cyl((x + s * 0.0361, y, 0.365), 0.0135, 0.009, M.iron, 10, 0.001, (0, pi / 2, 0))
            box((x, 0.009, 0.631), (0.104, 0.624, 0.049), M.perg, 0.012, (0.038, 0, 0), grain=1)
            box((x, 0.002, 0.367), (0.109, 0.523, 0.067), M.perg, 0.007, grain=1)
            box((0, s * 0.204, 0.362), (w - 0.144, 0.064, 0.094), M.perg, 0.006, grain=0)
        for j in range(7):
            y = -0.206 + j * 0.0733
            box((0, y, 0.422), (w - 0.053, 0.066, 0.033), M.perg, 0.004, grain=0)
            for s in [-1, 1]:
                cyl((s * 0.706, y, 0.438), 0.004, 0.003, M.iron, 9)
        for j in range(4):
            z = 0.511 + 0.112 * j
            box(
                (0, -0.178 - 0.101 * (z - 0.51), z),
                (w, 0.044, 0.094),
                M.perg,
                0.006,
                (0.104, 0, 0),
                grain=0,
            )
            for s in [-1, 1]:
                ball((s * 0.777, -0.151 - 0.101 * (z - 0.51), z), (0.008, 0.005, 0.008), M.iron, 8)
        pillows((-0.536, -0.044, 0.663), rot0=(-0.281, 0.118, 0.077))
        pillows((-0.114, -0.026, 0.654), 0.441, 0.398, (-0.17, -0.215, -0.122), M.linen)
        # A folded paper guide, not another vase.
        bound((0.346, 0.123, 0.442), 0.292, 0.028, 0.267, M.backing)
        place(
            "postcard_set_01",
            (0.328, 0.118, 0.472),
            (-pi / 2, 0, -0.291),
            1.4,
            idx=3,
            c="mid",
            ground=True,
        )
        place("wicker_basket_01", (0.479, 0.196, 0.002), -0.201, 1.34)
        for j in range(12):
            place(
                "lemon",
                (0.478 + u(-0.154, 0.154), 0.143 + 0.097 * (j % 2), 0.083 + 0.066 * (j // 8)),
                (u(0.345, 1.58), u(-0.96, 0.905), u(-2, 2)),
                u(0.91, 1.24),
            )


def benchpots():
    group("35 | Loggia • spring work")
    place("wooden_broom", (-1.567, 0.26, -0.007), (0.245, 0.147, -0.37), 1.22, c="mid", ground=True)
    place("watering_can_metal_01", (-1.485, 1.328, -0.009), -1.12, 1.276)
    place("wooden_crate_01", (2.181, 0.643, -0.009), 0.254, idx=1, s=0.813)
    place("wooden_stool_01", (2.996, 0.541, -0.007), 0.53, 1.37)
    bottle((3.124, 0.503, 0.593), 0.735, M.bottle, True, False)
    herb(pot((2.925, 0.539, 0.592), 0.116, 0.217, 1), 0.84, 2)
    with Local((2.173, 0.632, 0.016), 0.254):
        for j in range(3):
            base = pot((0.197 * (j - 1), 0, 0.012), 0.096, u(0.128, 0.222), 0)
            herb(base, u(0.692, 0.841), pick([0, 0, 1, 2]))
    for pos, r, h in [((2.13, 1.018, -0.007), 0.165, 0.212), ((2.54, 0.979, -0.008), 0.137, 0.186)]:
        herb(pot(pos, r, h), u(0.67, 0.95), pick([4, 1, 2, 3]))
    place("wooden_crate_01", (4.507, 0.602, -0.008), 0.08, s=0.691)
    # Garden clippers on a hoe, bronze hose bib, and a coil of hose.
    with Local((1.684, 0.069, 0.596)):
        for z, k in [(0, 1), (0.056, 0.93)]:
            cyl((0, 0, z), 0.079 * k, 0.049, M.brass, 20, 0.005, (pi / 2, 0, 0))
        bend([(0, 0, 0), (0, 0.112, 0), (0, 0.197, -0.008), (0, 0.208, -0.061)], 0.018, M.brass, 11)
        rod((0, 0.109, 0), (0, 0.109, 0.091), 0.011, M.brass, 11)
        torus((0, 0.112, 0.095), 0.047, 0.007, M.red, 16)
        for j in range(4):
            rod((0, 0.109, 0.095), xy(j * pi / 2, 0.044, 0.095) + Y * 0.109, 0.004, M.red, 6)
        for z in [-0.048, -0.073]:
            cyl((0, 0.211, z), 0.024, 0.016, M.brass, 12, 0.002)
    group("35 | Door number • ceramic inlay")
    with Local((1.554, 0.02, 1.482)):
        box((0, 0, 0), (0.271, 0.047, 0.19), M.tile, 0.013)
        for s in [-1, 1]:
            for a in [0.004, 0.011]:
                box((0, 0.0245, s * (0.093 - a)), (0.265 - 2 * a, 0.0027, 0.0034), M.blue, 0.0006)
                box((s * (0.132 - a), 0.0245, 0), (0.0034, 0.0027, 0.184 - 2 * a), M.blue, 0.0006)
            ball((s * 0.108, 0.026, 0), (0.006, 0.003, 0.006), M.brass, 9)
        d = bpy.data.curves.new("House number • 17", "FONT")
        d.align_x = "CENTER"
        d.align_y = "CENTER"
        d.body = "17"
        d.size = 0.173
        d.extrude = 0.00056
        d.bevel_depth = 0.00023
        d.materials.append(M.blue)
        obj("17", d, (0.0, 0.025, 0.0), (pi / 2, 0, pi))
        for s in [-1, 1]:
            for k in [0, 1]:
                z = 0.051 if k else -0.051
                ball((s * 0.096, 0.026, z), (0.011, 0.002, 0.007), M.yellow, 12)
                ball((s * 0.089, 0.026, z + 0.012), (0.012, 0.002, 0.004), M.green, 10, (0, -s * 0.49, 0))
    with Local((-1.408, 0.016, 1.273)):
        box((0, 0, 0), (0.072, 0.052, 0.168), M.brass, 0.007)
        for z in [-0.063, 0.063]:
            ball((0, 0.027, z), 0.005, M.iron, 8)
        cyl((0, 0.039, 0), 0.019, 0.024, M.rail, 14, 0.002, (pi / 2, 0, 0))
        cyl((0, 0.052, 0), 0.012, 0.012, M.porcelain, 14, 0.002, (pi / 2, 0, 0))
    # Two old trellis wires on the wall, fastened to porcelain clips.
    for s in [-1, 1]:
        for z in [2.131, 2.69, 3.29, 3.714]:
            cyl((1.768 * s, 0.032, z), 0.021, 0.059, M.tile, 12, 0.004, (pi / 2, 0, 0))
        bend(
            [
                (s * 1.769, 0.048, 2.19),
                (s * 1.772, 0.048, 3.371),
                (s * 1.761, 0.048, 3.651),
                (s * 1.71, 0.048, 3.694),
                (s * 1.671, 0.048, 3.75),
            ],
            0.0087,
            M.iron,
            7,
        )


def matting():
    group("36 | Coir threshold")
    rustic = pbr(
        "Door mat • coir",
        "rough_linen",
        0.188,
        (1.06, 0.721, 0.397),
        0.97,
        0.817,
        0.27,
        weather=0.73,
        desat=0.87,
        bump=0.0016,
    )
    with Local((0.043, 0.523, -0.004), 0.013):
        box((0, 0, 0.006), (1.272, 0.709, 0.014), M.dark, 0.004)
        box((0, 0, 0.015), (1.267, 0.708, 0.02), rustic, 0.007)
        for s in [-1, 1]:
            for k, w in [(0.027, 0.013), (0.047, 0.003), (0.064, 0.007)]:
                box((0, s * (0.354 - k), 0.0251), (1.27 - k * 2, 0.87 * w, 0.0011), M.rail, 0.0004)
                box((s * (0.633 - k), 0, 0.0251), (w, 0.714 - k * 2, 0.0012), M.rail, 0.0004)
        for i in range(2203):
            x = u(-0.642, 0.642)
            y = u(-0.353, 0.353)
            rod(
                (x, y, 0.023),
                (x + u(-0.009, 0.006), y + u(-0.004, 0.003), 0.025 + u(0.001, 0.007)),
                u(0.00059, 0.00197),
                pick([M.straw, M.kitchen, M.door, M.brush, M.green if i % 10 == 0 else M.straw]),
                4,
                0.00022,
            )


def build():
    R.seed(6264)
    seat((-2.86, 0.587, -0.005))
    benchpots()
    matting()
    throw()
    flush()


def throw():
    # A linen towel not quite evenly thrown over the upper railing
    group("34 | High terrace • morning linen")

    def foldtop(t, v):
        t0 = t - 0.5
        x = -0.701 + t0 * (0.923 + 0.026 * v) + 0.013 * cos(v * 11 + t * 5)
        if v < 0.364:
            z = 4.543 + v * 1.395
            y = 2.775 - 0.052 * (1 - v / 0.364)
        elif v < 0.484:
            a = (v - 0.364) / 0.12 * pi
            y = 2.825 - 0.05 * cos(a)
            z = 5.052 + 0.05 * sin(a)
        else:
            d = (v - 0.484) / 0.516
            y = 2.875 + 0.013 * d + 0.021 * sin(4.06 * d)
            z = 5.054 - 0.773 * d
        loose = abs(v - 0.445) * 1.55
        y += (
            (0.0117 + 0.025 * loose)
            * (
                0.46 * sin(43 * t + 0.4 * sin(5 * v))
                + 0.954 * sin(28.45 * t + 1.94 * v)
                + 0.273 * sin(72.18 * t - 0.37 * v)
            )
            * (1 if v > 0.428 else -1)
        )
        z += 0.011 * sin(5.285 * t + v * 2.3) + 0.043 * t0 * (v - 0.45) + 0.017 * loose * sin(21 * t)
        return x, y, z

    ob = fabric("An afternoon swim", 73, 65, foldtop, M.stripe, 0.0021)
    ob.shape_key_add(name="Base")
    key0 = ob.shape_key_add(name="Breeze")
    for i, v in enumerate(key0.data):
        w = (i // 74) / 65
        t = (i % 74) / 73
        d = clamp((w - 0.484) / 0.516)
        v.co.y += d**1.69 * (0.119 + 0.041 * sin(t * 13.032 + w * 2.3))
        v.co.x += d * d * 0.044
        v.co.z += d * d * (0.032 + 0.021 * cos(t * 8.659))
    for f in range(1, 1390, 5):
        t = (f - 1) / 30
        a = (
            0.361
            + 0.133 * sin(t * 2.3)
            + 0.12 * sin(3.104 * t + 1.15)
            + 0.063 * cos(5.844 * t)
            + 0.319 * exp(-(((t - 32.27) * 1.91) ** 2))
        )
        key(key0, "value", f, clamp(a))
