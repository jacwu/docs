from domestic import *

desk = V((-0.474, -3.803, 0.786))


def oak_table():
    group("20 | The breakfast table")
    with Local(desk):
        box((0, 0, -0.041), (1.949, 1.047, 0.079), M.desk, 0.011)
        box((0, 0, -0.084), (1.863, 0.987, 0.024), M.door, 0.004, grain=0)
        for s in (-1, 1):
            box((s * 0.827, 0, -0.144), (0.055, 0.84, 0.144), M.wood, 0.008, grain=1)
            box((0, s * 0.394, -0.144), (1.629, 0.061, 0.14), M.wood, 0.008, grain=0)
            box((0, s * 0.413, -0.207), (1.624, 0.049, 0.036), M.door, 0.004, grain=0)
            for q in (-1, 1):
                x = s * 0.811
                y = q * 0.387
                box((x, y, -0.152), (0.117, 0.117, 0.158), M.wood, 0.006, grain=2)
                lathe(
                    (x, y, -0.788),
                    [
                        (0.054, 0),
                        (0.055, 0.023),
                        (0.061, 0.036),
                        (0.057, 0.047),
                        (0.043, 0.066),
                        (0.032, 0.112),
                        (0.036, 0.285),
                        (0.043, 0.333),
                        (0.049, 0.353),
                        (0.046, 0.371),
                        (0.056, 0.409),
                        (0.064, 0.439),
                        (0.061, 0.459),
                        (0.049, 0.481),
                        (0.057, 0.507),
                        (0.048, 0.552),
                        (0.061, 0.575),
                    ],
                    M.wood,
                    24,
                )
                for z in [-0.241, -0.285, -0.424, -0.727]:
                    torus((x, y, z), 0.055, 0.006, M.door, 22, 6)
        for i in range(3):
            x = (i - 1) * 0.454
            box((x, 0.433, -0.141), (0.437, 0.023, 0.091), M.door, 0.005, grain=0)
            rod((x, 0.443, -0.141), (x, 0.476, -0.141), 0.012, M.brass)
            ball((x, 0.471, -0.141), 0.016, M.brass)
        # fine marks on the near edge
        for j in range(43):
            x = u(-0.956, 0.944)
            y = -0.52
            z = -0.0095
            tube([(x, y, z), (x + u(0.001, 0.019), y + 0.003, z + 0.001)], 0.0007, M.kitchen, 4)
    for x, y, rot0 in [(-1.124, -3.048, 0.077), (-1.606, -3.689, 1.34), (0.105, -3.072, -0.18)]:
        place("painted_wooden_chair_01", (x, y, -0.001), rot0)
    # Seat just pushed back, behind the departing camera
    stool = place("wooden_stool_01", (-0.595, -5.227, 0.001), -0.43)
    for t, s in [(0, 0), (2.16, 0), (2.32, 0.04), (2.47, 0.51), (2.71, 0.77), (2.96, 1.0)]:
        key(stool, "location", 1 + 30 * t, (-0.433 - 0.162 * s, -4.968 - 0.259 * s, 0.001))
        key(stool, "rotation_euler", 1 + 30 * t, (0, 0, -0.232 - 0.198 * s))


def notebook():
    group("21 | Limoni • sketchbook")
    with Local(desk + V((-0.028, -0.287, 0.001)), rad(-7.8)):
        width = 0.498
        depth = 0.326
        for side in (-1, 1):
            box(
                (side * (width / 4 + 0.002), 0, 0.0042),
                (width * 0.505, depth + 0.009, 0.008),
                M.backing,
                0.0038,
                grain=1,
            )
            # Curved spine and spreading paper blocks
            for j in range(7):
                z = 0.0084 + j * 0.00159
                box(
                    (side * (width * 0.248 + 0.0038), u(-0.00089, 0.00089), z),
                    (width * 0.49 + u(-0.0023, 0.0007), depth + u(-0.001, 0.0013), 0.00159),
                    M.paper if j % 3 else M.cream,
                    0.00043,
                    r=u(-0.006, 0.006),
                )
            for j in range(4):

                def paper(a, b):
                    q = 1 - a if side < 0 else a
                    dist = q * width * 0.5
                    x = side * (dist * (1 - 0.005 * j) + 0.00022)
                    y = (b - 0.5) * (depth - 0.0014 * j)
                    z = (
                        0.018755
                        + j * 0.000866
                        + (0.0124 + 0.00121 * j) * math.sin(q**0.42 * pi) * math.exp(-2.21 * q)
                    )
                    z += (
                        0.00162 * q * math.cos(7 * b + j * 0.43)
                        + 0.0018 * math.sin(q * 8 + b * 7) * q
                        + 0.0049 * math.exp(-((b - 0.052) ** 2 + (q - 0.94) ** 2) / 0.012)
                    )
                    z += 0.00253 * (abs(b - 0.5) * 2) ** 5 * (1.0 - q)
                    return (x, y, z)

                n = 47 if j == 3 else 18
                K = 27 if j == 3 else 9
                vv = []
                ff = []
                uv = []
                for k in range(K + 1):
                    for i in range(n + 1):
                        a = i / n
                        b = k / K
                        vv.append(paper(a, b))
                        A = (0.5 if side > 0 else 0) + a * 0.5
                        if i * k:
                            ix = k * (n + 1) + i
                            ff.append((ix - n - 2, ix - n - 1, ix, ix - 1))
                            uv.extend(
                                [(A - 0.5 / n, b - 1 / K), (A, b - 1 / K), (A, b), (A - 0.5 / n, b)]
                            )
                mesh("Leaf of paper", vv, ff, M.pages if j == 3 else M.paper, uv, True)
        box((0, 0, 0.009), (0.0096, 0.328, 0.014), M.backing, 0.003)
        bend(
            [
                (-0.015, 0.021, 0.019),
                (-0.007, -0.11, 0.02),
                (-0.012, -0.163, 0.017),
                (-0.014, -0.17, 0.009),
                (-0.013, -0.186, 0.002),
                (-0.005, -0.205, 0.001),
            ],
            0.00198,
            M.red,
            6,
        )
        # charcoal & graphite pencils
        with Local((0.219, -0.074, 0.028), 0.605):
            pencil(0.175)
        with Local((-0.202, 0.134, 0.03), 0.139):
            pencil(0.151, M.rail)


def pencil(L=0.176, mat=None):
    mat = mat or M.pencil
    rod((-L * 0.408, 0, 0), (L * 0.384, 0, 0), 0.00463, mat, 6)
    rod((L * 0.364, 0, 0), (L * 0.484, 0, 0), 0.00464, M.kitchen, 12, 0.00051)
    rod((L * 0.466, 0, 0), (L * 0.501, 0, 0), 0.00144, M.iron, 10, 0.00019)
    rod((-L * 0.463, 0, 0), (-L * 0.367, 0, 0), 0.004774, M.chrome, 14)
    rod((-L * 0.492, 0, 0), (-L * 0.46, 0, 0), 0.00433, M.red, 12)
    for j in range(4):
        rod((-0.068 + j * 0.002, 0, 0), (-0.067 + j * 0.002, 0, 0), 0.00488, M.rail, 12)


def watercolors():
    with Local(desk + V((-0.438, -0.279, 0.001)), rad(16)):
        # Tin box with hinges and used pans of watercolor
        sx = 0.178
        sy = 0.094
        box((0, 0, 0.009), (sx, sy, 0.018), M.backing, 0.004)
        box((0, 0, 0.019), (sx - 0.006, sy - 0.006, 0.005), M.porcelain, 0.002)
        paints = [
            "674a35",
            "a05221",
            "b35837",
            "af2325",
            "822b18",
            "443a2f",
            "251b1e",
            "372426",
            "cda642",
            "daa137",
            "607233",
            "1e453b",
            "245363",
            "26375c",
            "212537",
            "373437",
        ]
        for j, v in enumerate(paints):
            x = (j % 8 - 3.5) * 0.0204
            y = (j // 8 - 0.5) * 0.0386
            box((x, y, 0.0209), (0.01895, 0.032, 0.005), M.cream, 0.002)
            pigment = grain("Paint " + v, v, "231e18", 235, 0.442, amp=0.00051)
            box((x, y, 0.0226), (0.0166, 0.028, 0.0035), pigment, 0.0016)
            ball(
                (x + u(-0.001, 0.001), y, 0.0243),
                (0.0042, 0.0093, 0.00115),
                simple("Pigment " + v, v, 0.465),
                10,
                (0, 0, u(-0.24, 0.24)),
            )
        with Local((0, 0.097, 0.007), (0.082, 0, 0.0)):
            box((0, 0, 0), (0.181, 0.097, 0.008), M.backing, 0.004)
            box((0, 0, 0.0041), (0.176, 0.091, 0.005), M.white, 0.002)
            for j in [-1, 0, 1]:
                x = j * 0.056
                box((x, 0, 0.0071), (0.051, 0.081, 0.005), M.porcelain, 0.002)
                c = grain("Puddle", pick(["475b4b", "947343", "40667e", "995441"]), "d8caab", 53, 0.67)
                for i in range(9):
                    ball(
                        (x + u(-0.011, 0.011), u(-0.025, 0.019), 0.0097),
                        (u(0.004, 0.012), u(0.007, 0.016), 0.00024),
                        c,
                        15,
                        (0, 0, u(0, tau)),
                    )
        rod((-0.079, 0.047, 0.014), (0.079, 0.047, 0.014), 0.0029, M.brass)
    with Local(desk + V((-0.454, -0.057, 0.001))):
        lathe(
            O,
            [
                (0.0, 0),
                (0.037, 0.0),
                (0.039, 0.005),
                (0.041, 0.03),
                (0.042, 0.104),
                (0.043, 0.115),
                (0.041, 0.117),
                (0.039, 0.117),
                (0.038, 0.11),
                (0.035, 0.006),
                (0, 0.006),
            ],
            M.porcelain,
            37,
        )
        for z in [0.092, 0.098, 0.102, 0.014]:
            torus((0, 0, z), 0.04126, 0.00083, M.blue, 32)
        for j in range(8):
            a = j * 2.36
            d = u(0.117, 0.292)
            v = xy(a, d, 1).normalized()
            start = xy(a, 0.008, 0.007)
            L = u(0.138, 0.21)
            rod(
                start,
                start + v * L,
                0.00416,
                pick([M.red, M.green, M.wood, M.pencil, M.rail]),
                10,
                0.00361,
            )
            rod(start + v * (L - 0.002), start + v * (L + 0.024), 0.00422, M.chrome, 12, 0.00353)
            rod(start + v * (L + 0.024), start + v * (L + 0.051), 0.00413, M.brush, 9, 0.00042)


def breakfast():
    group("22 | Espresso • colazione")
    with Local(desk):
        # folded towel extending over the left edge of the table
        with Local((-0.743, 0.125, 0.003), rad(-11.2)):

            def linen(u0, v):
                q = (v - 0.5) * 0.494
                x = (u0 - 0.5) * 0.31
                z = (
                    0.0003
                    + 0.0037 * (1 + sin(18 * u0 + 2.4 * v) * 0.38 + 0.31 * cos(51 * v + 9.8 * u0))
                    + 0.002 * u0
                )
                z += 0.00042 * sin(v * 67 + u0 * 28) + 0.003 * exp(-((u0 - 0.07) ** 2) / 0.019)
                return (x + 0.0024 * sin(v * 16), q + 0.001 * sin(15 * u0), z)

            fabric("Folded kitchen cloth", 55, 77, linen, M.stripe, 0.0021)
        place("jug_01", (-0.735, 0.287, 0.0086), -0.764, 0.946)
        bouquet((-0.737, 0.30, 0.188), 0.228, 0, 0.844)
        plate((-0.707, 0.006, 0.011), 0.087, M.white, 0.021)
        place("lemon", (-0.696, 0.0, 0.019), (0.23, 1.28, 1.359), 1.03, c="mid", ground=True)
        # A chipped milk pitcher and a carafe
        bottle((-0.493, 0.253, -0.001), 0.985, M.glass, True, False)
        lathe(
            (-0.492, 0.253, 0.002),
            [(0.054, 0.022), (0.056, 0.037), (0.055, 0.058), (0.052, 0.102), (0.051, 0.104), (0, 0.104)],
            M.glassD,
            44,
        )
        place("wooden_bowl_01", (0.101, 0.286, -0.0023), 0.37, s=1.156)
        fruits = lemons((0.101, 0.286, 0.016), 0.173, n=6, s=1.12)
        l = Leaves()
        for j in range(4):
            start = V(fruits[3 + j])
            v = xy(u(0, tau), 1, u(-0.421, 0.741)).normalized()
            l.add(start + Z * 0.016, v, u(0.099, 0.149), texture=0 if j % 2 else 2)
        l.create("Freshly picked", M.citrus, 12)
        place("lemon", (-0.121, 0.236, -0.0031), (0.694, 1.361, 1.413), 1.03, c="mid", ground=True)
        place("lemon", (-0.219, 0.201, -0.0028), (0.48, 1.445, 2.4), 0.926, c="mid", ground=True)
        with Local((0.420, 0.028, -0.001), -0.07):
            plate(O, 0.144, M.porcelain, 0.025)
            place("croissant", (0.0, 0.008, 0.0058), (0.0, 0.0, -0.126), 1.019)
            for j in range(37):
                v = xy(u(0, tau), u(0.04, 0.118))
                z = 0.0094 + 0.012 * smth((v.length - 0.066) / 0.058)
                rr = u(0.00073, 0.0029)
                ball(
                    (v.x, v.y, z),
                    (rr * 1.452, rr, rr * 0.71),
                    M.bisque,
                    6,
                    (u(-0.75, 0.75), 0, u(-1.23, 1.23)),
                )
        # Dried coffee traces under cup
        stain = simple("Tea stain", "58331e", 0.53)
        for j in range(4):
            lathe(
                (0.348, -0.311, 0.001),
                [(0.0272 + j * 0.00087, 0.00012), (0.028 + j * 0.00087, 0.00012)],
                stain,
                47,
                angle=u(2.0, 5.0),
                start=u(0, tau),
            )
        espresso((0.352, -0.222, -0.0015), 0.28, True, 1.166)
        with Local((0.400, 0.309, 0.0), -0.35):
            cyl(O + Z * 0.005, 0.087, 0.01, M.kitchen, 48, 0.002)
            moka((0, 0, 0.011), -0.047, 1.17)
        # spare teaspoon, folded spectacles and notebook supplies
        place(
            "round_spectacles",
            (0.681, -0.237, 0.0035),
            (0.007, -0.03, 0.437),
            0.993,
            c="mid",
            ground=True,
        )
        place(
            "postcard_set_01",
            (0.703, -0.251, 0.001),
            (-pi / 2, 0, -0.15),
            1.32,
            idx=2,
            c="mid",
            ground=True,
        )
        place(
            "postcard_set_01",
            (0.701, -0.233, 0.00182),
            (-pi / 2, 0, -0.388),
            1.26,
            idx=4,
            c="mid",
            ground=True,
        )
        place("wicker_basket_01", (0.731, 0.219, -0.001), -0.41, 0.908)
        for q in range(3):
            place(
                "croissant",
                (0.705 + 0.016 * q, 0.137 + 0.067 * q, 0.034 + q * 0.016),
                (0.164 * u(-1, 1), u(-0.39, 0.02), -0.331 + u(-0.08, 0.41)),
                0.959,
            )
        # pocket watercolor box, casual smudges
        for a in range(8):
            ball((u(0.194, 0.272), u(-0.154, -0.073), 0.00077), (0.0016, 0.002, 0.00087), M.bisque, 8)
    watercolors()


def build():
    R.seed(6461)
    oak_table()
    notebook()
    breakfast()
    flush()
