from flora import *
from film import area


def imagematerial(name, file, r=0.68, mul=1, spec=0.24, bump=0.00009, key=None):
    m, t, p, o = basic(name, 0.41, r, 0, spec)
    v = uvcoord(t)
    c = tex(t, AS / "limonaia" / file, v)
    if mul != 1:
        c = multiply(t, c, mul)
    put(t, p.inputs["Base Color"], c)
    if bump:
        put(
            t,
            p.inputs["Normal"],
            node(
                t,
                "ShaderNodeBump",
                {"Height": noise(t, worldpos(t), 214, 3, 0.616), "Distance": bump, "Strength": 0.407},
            ).outputs[0],
        )
    layout(t)
    return m


def finishes():
    M.pages = imagematerial("PL 01 • Limoni, 17 giugno", "quaderno.png", 0.82, (0.945, 0.991, 1.024))
    M.canvas = imagematerial("PL 02 • Summer studies", "quadri.png", 0.55, 1.0, 0.29, 0.0011)
    M.faience = imagematerial(
        "PL 03 • Majolica", "maiolica.png", 0.268, (1.13, 1.14, 1.18), 0.442, 0.00027
    )
    M.pencil = glaze("Leadholder • ochre", "db922d")
    M.red = glaze("Oxide • Rosso", "963a2c")
    M.backing = grain("Clothbound • navy", "12232a", "385560", 66, 0.61, amp=0.00015)
    M.cream = grain("Handmade folios", "c5ab7e", "f5e8c8", 48, 0.78, amp=0.00005)
    M.brush = grain("Kolinsky", "442810", "9b6036", 161, 0.647)
    M.bisque = grain("Crumb", "9d5120", "eeb868", 132, 0.79)
    M.steel = grain("Pot • cast aluminium", "686b6e", "c8c5bf", 52, 0.317, 0.819, 0.00008)
    M.coffee = grain("Caffè", "180a06", "472414", 32, 0.202, 0, 0, spec=0.51)
    M.crema = grain("Crema", "603112", "a87036", 51, 0.36)
    M.wax = grain("Wax • unbleached", "d8c49d", "f5eacf", 21, 0.42, amp=0.00039)
    M.oldgold = grain("Gilt wood", "4c2c13", "a58448", 52, 0.49, 0.54, 0.00027)
    M.tile = glaze("White crackle", "eee8d4", 0.283)
    M.bottle = glass("Dark blown glass", "637144", 0.086)
    M.claret = glass("Amber blown glass", "ad7641", 0.045)
    M.kitchen = pbr(
        "Cabinet • worn pine",
        "kitchen_wood",
        1.35,
        (0.624, 0.525, 0.451),
        0.771,
        0.44,
        0.36,
        turn=True,
        weather=0.33,
        desat=0.929,
    )
    M.dresser = pbr(
        "Cabinet • painted sage",
        "green_rough_planks",
        4.13,
        (1.164, 1.134, 0.927),
        0.397,
        0.55,
        0.31,
        weather=0.28,
        desat=0.622,
    )
    M.counter = pbr(
        "White travertine • honed",
        "plastered_wall_03",
        1.693,
        (2.121, 2.184, 2.144),
        0.182,
        0.37,
        0.45,
        weather=0.22,
        bump=0.00018,
    )
    M.stripe = linenstripes()
    M.curtain = curtainmat()
    M.citrus = leafshade()


def linenstripes():
    m, t, p, o = basic("Woven napkin | double selvedge", "d9ccb4", 0.82, 0.0, 0.28)
    v = uvcoord(t)
    x = node(t, "ShaderNodeSeparateXYZ", {0: v}).outputs[0]
    pat = ramp(
        t,
        x,
        [
            (0, "efeee2"),
            (0.046, "dcd6c2"),
            (0.049, "2a4c62"),
            (0.054, "2a4c62"),
            (0.058, "ece4cf"),
            (0.069, "ece4cf"),
            (0.074, "25465a"),
            (0.088, "25465a"),
            (0.093, "e2dbc8"),
            (0.114, "e2dbc8"),
            (0.117, "426379"),
            (0.119, "426379"),
            (0.123, "f2edda"),
            (0.82, "e4e1d7"),
            (0.93, "e8dfcf"),
            (0.936, "394a5c"),
            (0.952, "394a5c"),
            (0.956, "e8dec7"),
            (1, "e8dec7"),
        ],
    )
    put(
        t,
        p.inputs["Base Color"],
        multiply(t, pat, ramp(t, noise(t, v, 79.0, 4, 0.72), [(0.31, 0.73), (0.67, 0.992)])),
    )
    tu = vec(t, "MULTIPLY", v, (0.48, 0.9, 1))
    put(
        t,
        p.inputs["Normal"],
        node(
            t,
            "ShaderNodeNormalMap",
            {"Color": tex(t, findtex("rough_linen", "nor_gl"), tu, True), "Strength": 0.53},
        ).outputs[0],
    )
    layout(t)
    return m


def curtainmat():
    m, t, p, o = basic("Muslin • gauze", "eee5d9", 0.758, 0.0, 0.19)
    s = node(t, "ShaderNodeBsdfTranslucent", {"Color": COL("f1e8db")}).outputs[0]
    clr = node(t, "ShaderNodeBsdfTransparent", {"Color": COL("f5f2ed")}).outputs[0]
    put(
        t,
        o.inputs[0],
        node(
            t,
            "ShaderNodeMixShader",
            {
                0: 0.174,
                1: node(t, "ShaderNodeMixShader", {0: 0.42, 1: p.outputs[0], 2: s}).outputs[0],
                2: clr,
            },
        ).outputs[0],
    )
    layout(t)
    return m


def fabric(n, N, K, fn, mat, thick=0):
    vv = []
    uv = []
    ff = []
    for i in range(K + 1):
        for j in range(N + 1):
            u, v = j / N, i / K
            vv.append(fn(u, v))
            if i and j:
                a = i * (N + 1) + j
                ff.append([a - N - 2, a - N - 1, a, a - 1])
                uv.extend([(u - 1 / N, v - 1 / K), (u, v - 1 / K), (u, v), (u - 1 / N, v)])
    o = mesh(n, vv, ff, mat, uv, True)
    if thick:
        mod = o.modifiers.new("Hem", "SOLIDIFY")
        mod.thickness = thick
    return o


def plate(p, r, mat=None, H=None, ring=True):
    h = H or r * 0.186
    mat = mat or M.porcelain
    pf = [
        (0, 0.086),
        (0.394, 0.082),
        (0.412, 0.0),
        (0.45, 0.002),
        (0.464, 0.119),
        (0.609, 0.15),
        (0.73, 0.269),
        (0.844, 0.489),
        (0.984, 0.798),
        (1.0, 0.88),
        (1.0, 0.928),
        (0.993, 0.991),
        (0.974, 1),
        (0.924, 0.917),
        (0.796, 0.648),
        (0.713, 0.456),
        (0.636, 0.323),
        (0.536, 0.306),
        (0.0, 0.27),
    ]
    lathe(p, [(rr * r, z * h) for rr, z in pf], mat, 58)
    if ring:
        for rr, zh, th in [(0.947, 0.956, 0.0081), (0.84, 0.758, 0.0046)]:
            torus(V(p) + Z * (zh * h), r * rr, th * r, M.blue, 56, 6)
    return V(p) + Z * h * 0.283


def bowl(p, r, mat=None, ring=0):
    mat = mat or M.white
    h = r * 0.772
    pf = [
        (0, 0.058),
        (0.381, 0.05),
        (0.399, 0.0),
        (0.453, 0.0),
        (0.475, 0.06),
        (0.46, 0.132),
        (0.602, 0.21),
        (0.73, 0.357),
        (0.875, 0.603),
        (0.983, 0.901),
        (0.999, 0.976),
        (0.997, 1.0),
        (0.975, 1.0),
        (0.956, 0.971),
        (0.919, 0.829),
        (0.817, 0.578),
        (0.689, 0.383),
        (0.514, 0.231),
        (0.361, 0.174),
        (0.185, 0.154),
        (0, 0.151),
    ]
    lathe(p, [(a * r, b * h) for a, b in pf], mat, 56)
    if ring:
        for k in [0, 1]:
            torus(V(p) + Z * r * (0.748 - k * 0.069), r * (0.992 - 0.026 * k), 0.013 * r, M.blue, 54, 6)
    return V(p) + Z * h * 0.153


def espresso(p, th=0, withcoffee=True, s=1):
    with Local(p, th):
        base = plate(O, 0.072 * s, M.porcelain, 0.014 * s, True)
        with Local(base, 0):
            pf = [
                (0, 0.002),
                (0.018, 0.002),
                (0.019, 0),
                (0.023, 0),
                (0.023, 0.005),
                (0.028, 0.008),
                (0.0325, 0.014),
                (0.037, 0.025),
                (0.04, 0.045),
                (0.0411, 0.057),
                (0.041, 0.059),
                (0.0402, 0.060),
                (0.0386, 0.060),
                (0.0376, 0.059),
                (0.0365, 0.054),
                (0.034, 0.036),
                (0.029, 0.021),
                (0.025, 0.014),
                (0.015, 0.012),
                (0, 0.012),
            ]
            lathe(O, [(a * s, b * s) for a, b in pf], M.porcelain, 56)
            torus((0, 0, 0.0575 * s), 0.04079 * s, 0.00088 * s, M.blue, 62, 7)
            torus((0, 0, 0.05361 * s), 0.04055 * s, 0.00042 * s, M.blue, 62, 6)
            bend(
                [
                    V((x, 0, z)) * s
                    for x, z in [
                        (0.038, 0.049),
                        (0.048, 0.052),
                        (0.059, 0.048),
                        (0.0625, 0.037),
                        (0.055, 0.025),
                        (0.037, 0.017),
                    ]
                ],
                0.00413 * s,
                M.porcelain,
                11,
                5,
            )
            if withcoffee:
                cyl((0, 0, 0.04216 * s), 0.0358 * s, 0.0031 * s, M.coffee, 62, 0.00034)
                torus((0, 0, 0.04368 * s), 0.0334 * s, 0.00142 * s, M.crema, 56, 7)
                for i in range(116):
                    a = u(0, tau)
                    rad0 = (0.032 + 0.004 * sin(3 * a + 0.91) * rnd()) * s
                    r = u(0.00017, 0.00091) * s
                    ball(
                        xy(a, rad0, 0.04385 * s), (r, r, r * 0.479), pick([M.coffee, M.crema, M.crema]), 6
                    )
        with Local(V((-0.023, -0.045, 0.012)) * s, -0.317):
            ball(O, (0.0175 * s, 0.0106 * s, 0.0027 * s), M.chrome, 23, (0, 0.17, 0))
            bend(
                [
                    V((x, 0, z)) * s
                    for x, z in [(0.013, -0.002), (0.025, -0.003), (0.063, 0.001), (0.105, 0.005)]
                ],
                0.00245 * s,
                M.chrome,
                8,
                5,
            )
            ball(
                V((0.1, 0, 0.0045)) * s, (0.016 * s, 0.0043 * s, 0.0013 * s), M.chrome, 14, (0, -0.09, 0)
            )


def moka(p, r=0, s=1):
    with Local(p, r):

        def build(pf, mat, n=8, smooth=False):
            lathe(O, [(rr * s, z * s) for rr, z in pf], mat, n, smooth=smooth, start=pi / 8)

        build(
            [
                (0, 0.004),
                (0.052, 0.002),
                (0.057, 0),
                (0.059, 0.004),
                (0.058, 0.014),
                (0.044, 0.076),
                (0.044, 0.081),
                (0.042, 0.086),
                (0.038, 0.088),
                (0.038, 0.092),
            ],
            M.steel,
        )
        build(
            [
                (0.038, 0.083),
                (0.042, 0.084),
                (0.042, 0.087),
                (0.039, 0.089),
                (0.039, 0.096),
                (0.042, 0.097),
            ],
            M.iron,
            40,
            True,
        )
        build(
            [
                (0.037, 0.091),
                (0.041, 0.094),
                (0.042, 0.097),
                (0.048, 0.108),
                (0.058, 0.182),
                (0.058, 0.188),
                (0.051, 0.189),
                (0.048, 0.163),
            ],
            M.steel,
        )
        build([(0.0585, 0.189), (0.0575, 0.192), (0.043, 0.201), (0.019, 0.21), (0, 0.211)], M.steel)
        build(
            [
                (0.012, 0.208),
                (0.012, 0.213),
                (0.008, 0.215),
                (0.009, 0.219),
                (0.015, 0.233),
                (0.014, 0.236),
                (0, 0.236),
            ],
            M.black,
            8,
            True,
        )
        cyl((0, 0, 0.211 * s), 0.018 * s, 0.004 * s, M.iron, 16)
        profile(
            [
                (x * s, z * s)
                for x, z in [
                    (-0.038, 0.133),
                    (-0.071, 0.179),
                    (-0.075, 0.192),
                    (-0.054, 0.188),
                    (-0.045, 0.179),
                ]
            ],
            -0.01 * s,
            0.01 * s,
            M.steel,
            0.001,
        )
        profile(
            [
                (x * s, z * s)
                for x, z in [(0.051, 0.19), (0.065, 0.19), (0.071, 0.18), (0.071, 0.163), (0.055, 0.16)]
            ],
            -0.011 * s,
            0.011 * s,
            M.steel,
            0.001,
        )
        pts = [
            (0.058, 0.18),
            (0.074, 0.189),
            (0.11, 0.184),
            (0.119, 0.177),
            (0.112, 0.151),
            (0.09, 0.104),
            (0.084, 0.082),
            (0.07, 0.084),
            (0.072, 0.106),
            (0.083, 0.132),
            (0.09, 0.166),
            (0.068, 0.169),
            (0.061, 0.166),
        ]
        profile([(x * s, z * s) for x, z in pts], -0.01 * s, 0.01 * s, M.black, 0.0021)
        rod(
            (0.065 * s, -0.016 * s, 0.184 * s), (0.065 * s, 0.016 * s, 0.184 * s), 0.004 * s, M.chrome, 12
        )
        for i in range(8):
            a = (i + 0.5) * pi / 4
            rod(xy(a, 0.0586 * s, 0.004 * s), xy(a, 0.0442 * s, 0.079 * s), 0.00082 * s, M.chrome, 6)
            rod(xy(a, 0.0478 * s, 0.108 * s), xy(a, 0.0581 * s, 0.188 * s), 0.0007 * s, M.chrome, 6)
        rod((0, -0.046 * s, 0.06 * s), (0, -0.051 * s, 0.06 * s), 0.0067 * s, M.brass, 8)


def bottle(p, s=1, m=None, flask=False, cap=True, label=False):
    m = m or M.bottle
    pf = [
        (0, 0.006),
        (0.027, 0.006),
        (0.033, 0.0),
        (0.038, 0.002),
        (0.04, 0.01),
        (0.04, 0.169),
        (0.039, 0.192),
        (0.035, 0.199),
        (0.027, 0.21),
        (0.018, 0.222),
        (0.014, 0.235),
        (0.013, 0.289),
        (0.015, 0.293),
        (0.015, 0.307),
        (0.014, 0.309),
        (0.009, 0.309),
        (0.009, 0.282),
    ]
    if flask:
        pf = [
            (0, 0.005),
            (0.041, 0.0),
            (0.052, 0.004),
            (0.061, 0.027),
            (0.062, 0.067),
            (0.057, 0.12),
            (0.042, 0.166),
            (0.026, 0.189),
            (0.024, 0.222),
            (0.028, 0.232),
            (0.027, 0.24),
            (0.022, 0.24),
            (0.02, 0.228),
            (0.021, 0.21),
        ]
    with Local(p):
        lathe(O, [(a * s, b * s) for a, b in pf], m, 32)
        if cap:
            cyl(
                (0, 0, (0.249 if flask else 0.315) * s),
                (0.019 if flask else 0.013) * s,
                0.03 * s,
                M.kitchen,
                18,
                0.001,
            )
        if label and not flask:
            lathe(
                O,
                [(0.0403 * s, 0.049 * s), (0.0403 * s, 0.146 * s)],
                M.cream,
                32,
                angle=tau * 0.719,
                start=-2.23,
            )
            for z in [0.061, 0.066, 0.134]:
                lathe(
                    O,
                    [(0.0405 * s, z * s), (0.0405 * s, (z + 0.002) * s)],
                    M.iron,
                    32,
                    angle=tau * 0.65,
                    start=-1.97,
                )


def picture(p, w, idx=0, r=0, fr=0.057):
    h = w * 0.67
    with Local(p, r):
        box((0, 0.032, 0), (w + 0.062, 0.055, h + 0.053), M.door, 0.004, grain=0)
        a = (idx % 2) * 0.5 + 0.009
        b = (1 - idx // 2) * 0.5 + 0.009
        patch(
            [
                (-w / 2, 0.063, -h / 2),
                (w / 2, 0.063, -h / 2),
                (w / 2, 0.063, h / 2),
                (-w / 2, 0.063, h / 2),
            ],
            M.canvas,
            uv=[(a + 0.482, b), (a, b), (a, b + 0.482), (a + 0.482, b + 0.482)],
        )
        for side in [-1, 1]:
            for off, scale, d, mm in [
                (0.45, 0.96, 0.077, M.door),
                (0.09, 0.20, 0.101, M.oldgold),
                (0.726, 0.281, 0.105, M.wood),
                (0.926, 0.131, 0.086, M.oldgold),
            ]:
                box(
                    (0, d * 0.65, side * (h / 2 + off * fr)),
                    (w + 2 * fr * (off + scale * 0.51), d, fr * scale),
                    mm,
                    0.0028,
                    grain=0,
                )
                box(
                    (side * (w / 2 + off * fr), d * 0.65, 0),
                    (fr * scale, d, h + 2 * fr * off - fr * scale),
                    mm,
                    0.0028,
                    grain=2,
                )


def hanging_cloth(p, w, h, ang=0, mat=None, fall=0.03, tip=0):
    with Local(p, ang):

        def drape(u0, v):
            x = (u0 - 0.5) * w
            z = -h * v + 0.008 * cos(13 * u0) * v
            f = 0.4 + 0.66 * v
            fold = (
                0.56 * sin(5 * tau * u0 + 0.48 * sin(4 * v))
                + 0.316 * sin(7.83 * tau * u0 - 0.35 * v)
                + 0.21 * sin(9.18 * tau * u0 + 0.47)
                + 0.106 * cos(13.3 * tau * u0 - 0.33 * v)
            )
            return (
                x * (1 + 0.086 * v) + 0.011 * sin(1.96 * v) + tip * (v - 0.5) * v,
                fold * fall * f + 0.062 * sin(pi * v * 0.72) + 0.01 * sin(v * 5),
                z,
            )

        return fabric("Cotton • folds", 76, 33, drape, mat or M.stripe, 0.0021)


def lemons(p, r=0.13, n=5, s=1.04):
    ps = []
    for j in range(n):
        ang = tau * j / n
        c = V(p) + xy(ang, r * 0.668, 0.044 * s + u(0.005, 0.021))
        q = Euler((u(0.78, 1.51), u(-0.57, 0.57), ang + u(-0.87, 0.87)), "XYZ")
        place("lemon", c, q.to_matrix(), s * u(0.88, 1.12), c="mid")
        ps.append(c)
    for i in range(2):
        c = V(p) + V((r * (i - 0.5) * 0.593, 0.015 * u(-1, 1), 0.102 * s + i * 0.012))
        place("lemon", c, (u(0.57, 1.85), 0.471, u(0, tau)), s, c="mid")
        ps.append(c)
    return ps


def bouquet(p, h=0.313, palette=0, sc=1):
    # Three-dimensional flowers, a few sprigs trailing toward the tabletop.
    blade = Spray()
    F = Spray()
    tones = [
        ["efe7cf", "fffcec", "e7d7b9"],
        ["9d3431", "c74d46", "e5755e", "fff2d9"],
        ["64539a", "9383ac", "baa6c4", "9689c1"],
    ][palette]
    for i in range(29):
        a = i * 2.398
        r = u(0.026, 0.183) * sc
        root = V(p) + xy(a, u(0, 0.024) * sc, -0.023)
        end = V(p) + xy(a, r, h * u(0.69, 1.13) - 0.466 * r)
        line = [
            root,
            root.lerp(end, 0.3) + Z * 0.023 * sc,
            root.lerp(end, 0.628) + xy(a, 0.015 * sc, 0.038 * sc),
            end,
        ]
        tube(line, [0.00194 * sc, 0.00182 * sc, 0.00172 * sc, 0.00108 * sc], M.stem, 5)
        for k in range(13):
            t = u(0.03, 0.977)
            j = int(t * 3)
            start = line[j].lerp(line[j + 1], t * 3 - j)
            direction = xy(a + 2.4 * k, u(0.018, 0.053), u(-0.012, 0.042)) * sc
            blade.blade(
                start, direction, u(0.003, 0.011) * sc, pick(["4d652d", "35532a", "74814f", "647049"])
            )
        if i % 4 == 0:
            continue
        for k in range(3):
            at = a + 2.41 * k
            hub = end + xy(at, u(0.01, 0.046) * sc, u(-0.014, 0.028) * sc)
            rod(end, hub, 0.00083 * sc, M.stem, 4)
            L = u(0.008, 0.018) * sc
            normal = xy(at, u(0.12, 0.924), 1).normalized()
            e = normal.orthogonal().normalized()
            f = normal.cross(e)
            for j in range(11):
                amt = tau * j / 11
                F.blade(
                    hub,
                    (e * cos(amt) + f * sin(amt) + normal * u(-0.187, 0.41)) * L,
                    L * 0.279,
                    pick(tones),
                    0.05,
                    -0.13,
                )
            ball(hub, (L * 0.338, L * 0.338, L * 0.25), M.yellow, 7)
    blade.build("Herbs", M.vine, 0)
    F.build("Daisies", M.bloom, 3)
