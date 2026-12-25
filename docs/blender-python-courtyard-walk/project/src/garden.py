from props import *

G = -0.43
FX, FY = -2.65, 7.22
TX, TY = 1.83, 11.39


def flagstones():
    group("06 | Garden • paving")
    N = 786 if Q else 358
    H = 605 if Q else 268
    xx, yy = np.meshgrid(np.linspace(-10, 10, N, dtype="f"), np.linspace(-0.19, 15.65, H, dtype="f"))
    x = xx.ravel()
    y = yy.ravel()
    id0 = (np.arange((H - 1) * N, dtype="i").reshape(-1, N)[:, :-1]).ravel()
    f = np.stack((id0, id0 + 1, id0 + N + 1, id0 + N), 1)
    # Warped survey grid avoids visible periods in the paving and follows the relief map
    a = x + 0.142 * np.sin(y * 0.9 + x * 0.67) + 0.077 * np.cos(y * 1.09 - x * 0.58)
    b = y + 0.122 * np.sin(x * 0.79 + y) + 0.143 * np.sin(y * 0.92 - x * 0.99)
    tex0 = img(str(findtex("stone_pathway", "Displacement")), True)
    w, h = tex0.size
    pixels = np.empty(w * h * 4, "f")
    tex0.pixels.foreach_get(pixels)
    d = pixels.reshape((h, w, 4))[::1, ::1, 0]
    heights = d[np.floor(b * h / 3.28).astype("i") % h, np.floor(a * w / 3.28).astype("i") % w]
    z = G + (heights - 0.49) * 0.055 + 0.0034 * np.sin(x * 2.2 + y * 1.9) - 0.002 * np.sin(y * 3.1)
    v = np.stack((x, y, z), 1)
    uv = np.stack((a, b), 1)[f.ravel()]
    mesh("Irregular flags / relief", v, f, M.path, uv, True)
    del v, a, b, f, uv, pixels, d
    for s in [-1, 1]:
        block((s * 9.08, -1.3, G - 0.33), (s * 15.9, 17.22, G - 0.016), M.soil)
    # Stone planting beds
    for x1, x2, y1, y2 in [
        (-8.82, -7.58, 1.5, 13.26),
        (-7.72, -4.77, 12.79, 14.63),
        (4.19, 9.04, 12.56, 14.57),
        (7.93, 9.22, 1, 13.1),
        (5.66, 8.53, 0.03, 2.28),
        (-8.23, -5.83, 0, 2.31),
    ]:
        box(((x1 + x2) / 2, (y1 + y2) / 2, G - 0.022), (x2 - x1, y2 - y1, 0.262), M.soil, 0.014)
        for a, b in [
            ((x1, y1), (x2, y1)),
            ((x2, y1), (x2, y2)),
            ((x2, y2), (x1, y2)),
            ((x1, y2), (x1, y1)),
        ]:
            d = V(b) - V(a)
            p = V(a)
            L = d.length
            N = max(2, round(L / 0.652))
            direction = atan2(d[1], d[0])
            for j in range(N):
                c = p + d * ((j + 0.5) / N)
                box(
                    (c[0], c[1], G + 0.035 + u(-0.01, 0.01)),
                    (L / N - 0.007, 0.155, 0.234),
                    pick([M.wallcap, M.cut, M.foot]),
                    0.013,
                    direction + u(-0.006, 0.006),
                )
    for i in range(28):
        th = i * tau / 28
        w = 1.055 * tau / 28
        box(
            (TX + 1.054 * cos(th), TY + 1.054 * sin(th), G + 0.059 + u(-0.011, 0.011)),
            (0.212, w - 0.002, 0.175),
            pick([M.clay, M.clay, M.clay2, M.cut]),
            0.014,
            th + u(-0.02, 0.02),
        )
    cyl((TX, TY, G + 0.019), 1.041, 0.14, M.soil, 56, 0.003)


def gardenwalls():
    group("07 | Garden • perimeter")

    def wall(L, h, breaks, wallmat):
        box((0, 0, G + h * 0.5 - 0.21), (L, 0.373, h + 0.42), wallmat, 0.011)
        n = round(L / 0.704)
        for j in range(n):
            x = (j + 0.5) * L / n - L * 0.5
            box(
                (x, 0.011, G + h + 0.068 + u(-0.004, 0.004)),
                (L / n - 0.005, 0.481, 0.147),
                M.wallcap,
                0.017,
                u(-0.008, 0.008),
            )
            box((x, 0.011, G + h - 0.031), (L / n - 0.005, 0.441, 0.062), M.trim, 0.006)
        for x in breaks:
            H = h + 0.285
            box((x, 0, G + H * 0.5), (0.525, 0.536, H), M.foot, 0.014)
            for zz, w, dz in [(0, 0.62, 0.092), (0.105, 0.665, 0.115), (0.188, 0.56, 0.058)]:
                box((x, 0, G + H + zz), (w, w, dz), M.trim, 0.012)

    with Local((0, 14.64, 0)):
        wall(18.65, 0.823, [-9.12, -5.23, 0.005, 2.22, 5.93, 9.12], M.rough)
    with Local((-9.12, 7.08, 0), pi / 2):
        wall(14.86, 1.82, [-6.9, -3.1, 1.82, 5.59], M.outer)
    with Local((9.12, 7.08, 0), pi / 2):
        wall(14.86, 1.46, [-6.9, -3.14, 1.21, 5.39], M.rough)
    # The low parapet overlooks a second orchard below.
    box((0, 16.4, -2.81), (32, 5.84, 0.46), M.soil)
    for x in [-9.16, -6.89, 5.69, 9.21]:
        box((x, 17.3, -2.09), (2.56, 5.7, 1.12), M.rough, 0.04)


def pergola():
    group("08 | Pergola • al fresco")
    for x in [-8.18, -4.97]:
        for y in [3.15, 7.004, 10.858]:
            with Local((x, y, G)):
                for z, s, h, m in [
                    (0.071, 0.643, 0.144, M.cut),
                    (0.164, 0.545, 0.061, M.trim),
                    (0.395, 0.472, 0.403, M.foot),
                    (0.638, 0.53, 0.085, M.cut),
                    (1.75, 0.337, 2.17, M.ivory),
                    (2.765, 0.397, 0.099, M.cut),
                    (2.831, 0.49, 0.07, M.trim),
                    (2.907, 0.541, 0.084, M.ivory),
                ]:
                    box((0, 0, z), (s, s, h), m, 0.009)
                box((0.0, 0, 2.24), (0.363, 0.354, 0.044), M.rail, 0.004)
        box((x, 6.99, G + 3.01), (0.183, 9.02, 0.23), M.beam, 0.008, grain=1)
        for y in [3.15, 7.0, 10.86]:
            for s in [-1, 1]:
                if y == 3.15 and s < 0 or y > 10 and s > 0:
                    continue
                plank((x, y, G + 2.387), (x, y + s * 0.77, G + 3.07), 0.089, 0.151, M.perg, 0.006)
    for j in range(17):
        y = 2.72 + j * 0.53
        box((-6.58, y, G + 3.187), (4.27, 0.113, 0.166), M.perg, 0.006, (0, u(-0.007, 0.007), 0), 0)
    for j in range(11):
        x = -8.52 + j * 0.373
        box((x, 6.964, G + 3.291), (0.056, 8.976, 0.064), M.beam, 0.005, grain=1)
    for y in [4.384, 8.896]:
        place("outdoor_table_chair_set_01", (-6.629, y, G + 0.003), u(-0.25, 0.29), s=1.08)
        place("jug_01", (-6.62, y, 0.357), u(0, tau), 0.83)
    for x, y, r in [(-6.575, 6.34, 0.537), (-7.151, 10.23, 1.10)]:
        place("painted_wooden_chair_01", (x, y, G), r)
    place("watering_can_metal_01", (-4.686, 10.24, G), -0.77, s=1.18)
    place("wooden_ladder", (-7.006, 11.976, G), 0.21, s=1.26)
    place("wicker_basket_01", (-5.12, 11.647, G + 0.001), 0.08, s=1.48)
    # Pendulous iron fixture
    for y in (4.39, 8.9):
        rod((-6.61, y, 2.85), (-6.61, y, 2.039), 0.007, M.rail)
        with Local((-6.61, y, 2.04)):
            lathe(
                O,
                [
                    (0, 0.045),
                    (0.053, 0.034),
                    (0.076, -0.06),
                    (0.235, -0.111),
                    (0.241, -0.127),
                    (0.23, -0.133),
                    (0.061, -0.088),
                ],
                M.iron,
                32,
            )
            ball((0, 0, -0.159), (0.054, 0.054, 0.076), M.porcelain, 16)


def pond_material():
    m, t, p, out = basic("Water • ripples", "21483f", 0.095, 0, 0.51)
    v = worldpos(t)
    mapp = node(t, "ShaderNodeMapping", {"Vector": v})
    v = mapp.outputs[0]
    n = node(
        t,
        "ShaderNodeTexNoise",
        {"Vector": v, "Scale": 3.9, "Detail": 3.0, "Roughness": 0.47, "Distortion": 0.68, "W": 0.23},
        noise_dimensions="4D",
    )
    # Constant rate animation of wind ripples. Only genuinely animated ripples are keyed.
    for f, q in [(1, 0.0), (1381, 12.5)]:
        n.inputs["W"].default_value = q
        n.inputs["W"].keyframe_insert("default_value", frame=f)
    h = calc(t, "MULTIPLY", n.outputs[0], 0.38)
    for i in range(4):
        a = i * pi / 2 + 0.33
        pt = xy(a, 0.822, G + 0.416) + V((FX, FY, 0))
        dl = node(t, "ShaderNodeVectorMath", {0: v, 1: pt}, operation="DISTANCE").outputs[1]
        f = calc(t, "MULTIPLY", dl, 59.2)
        w = node(t, "ShaderNodeValue")
        for frame, tim in [(1, 0), (1381, 46)]:
            w.outputs[0].default_value = tim * (-15.5 + i * 0.29) + i * 1.76
            w.outputs[0].keyframe_insert("default_value", frame=frame)
        wave = calc(t, "SINE", calc(t, "ADD", f, w.outputs[0]))
        fac = node(
            t, "ShaderNodeMapRange", {0: dl, 1: 0.06, 2: 0.76, 3: 0.046, 4: 0.0}, clamp=True
        ).outputs[0]
        h = calc(t, "ADD", h, calc(t, "MULTIPLY", wave, fac))
    allkeys(t)
    normal = node(t, "ShaderNodeBump", {"Height": h, "Strength": 0.72, "Distance": 0.042}).outputs[0]
    put(t, p.inputs["Normal"], normal)
    p.inputs["IOR"].default_value = 1.337
    p.inputs["Transmission Weight"].default_value = 0.22
    p.inputs["Coat Weight"].default_value = 0.64
    p.inputs["Coat Roughness"].default_value = 0.043
    put(t, p.inputs["Coat Normal"], normal)
    color = ramp(t, n.outputs[0], [(0.15, "244e46"), (0.54, "367064"), (0.87, "669082")])
    put(t, p.inputs["Base Color"], color)
    layout(t)
    return m


def moving_water():
    # Shallow parabolic streams fall from the four notches in the carved bowl.
    m, t, p, out = basic("Water • moving thread", "cce3d9", 0.084)
    p.inputs["Transmission Weight"].default_value = 0.82
    p.inputs["IOR"].default_value = 1.335
    n = node(
        t,
        "ShaderNodeTexNoise",
        {"Vector": worldpos(t), "Scale": 53.0, "Detail": 1.9, "Roughness": 0.56, "W": 0.23},
        noise_dimensions="4D",
    )
    for f, q in [(1, 0.0), (1381, 199.95)]:
        n.inputs["W"].default_value = q
        n.inputs["W"].keyframe_insert("default_value", frame=f)
    allkeys(t)
    put(
        t,
        p.inputs["Normal"],
        node(t, "ShaderNodeBump", {"Height": n.outputs[0], "Strength": 0.55, "Distance": 0.009}).outputs[
            0
        ],
    )
    layout(t)
    import spray

    spray.build(m)


def fountain():
    group("09 | Fountain • water")
    natural = pbr(
        "Water-worn travertine",
        "plastered_wall_03",
        1.349,
        (1.46, 1.43, 1.31),
        1.05,
        0.57,
        weather=0.71,
        base=-0.317,
        bump=0.00119,
    )
    damp = pbr(
        "Damp travertine", "worn_mossy_plasterwall", 1.01, (0.72, 0.781, 0.69), 0.94, 0.51, weather=0.42
    )
    water = pond_material()
    with Local((FX, FY, G)):
        lathe(
            O,
            [
                (1.27, -0.038),
                (1.489, -0.038),
                (1.484, 0.056),
                (1.435, 0.084),
                (1.416, 0.135),
                (1.399, 0.143),
                (1.36, 0.155),
                (1.356, 0.397),
                (1.391, 0.412),
                (1.424, 0.446),
                (1.428, 0.485),
                (1.404, 0.495),
                (1.166, 0.495),
                (1.156, 0.467),
                (1.16, 0.091),
                (0, 0.091),
            ],
            natural,
            106,
        )
        for k in range(28):
            a = k * tau / 28
            lathe(
                O,
                [
                    (1.16, 0.473),
                    (1.428, 0.469),
                    (1.458, 0.489),
                    (1.474, 0.527),
                    (1.468, 0.555),
                    (1.445, 0.571),
                    (1.169, 0.571),
                    (1.146, 0.554),
                    (1.136, 0.53),
                    (1.138, 0.488),
                    (1.16, 0.473),
                ],
                pick([natural, natural, M.wallcap, M.trim]),
                6,
                angle=tau / 28 - 0.0029,
                start=a,
            )
        lathe(O, [(1.14, 0.419), (1.14, 0.469), (1.158, 0.491)], damp, 96)
        for rr, z, thick in [
            (1.362, 0.354, 0.017),
            (1.371, 0.16, 0.018),
            (1.409, 0.11, 0.015),
            (1.394, 0.393, 0.021),
        ]:
            torus((0, 0, z), rr, thick, M.cut, 102, 8)
        for a in seq(0, tau, 42)[:-1]:
            ball(xy(a, 1.365, 0.259), (0.046, 0.068, 0.082), natural, 10, (0, 0.14, a))
        cyl((0, 0, 0.405), 1.15, 0.022, water, 112)
        lathe(
            O,
            [
                (0.352, 0.091),
                (0.352, 0.418),
                (0.343, 0.479),
                (0.299, 0.524),
                (0.302, 0.577),
                (0.246, 0.612),
                (0.228, 0.658),
                (0.187, 0.729),
                (0.19, 0.827),
                (0.229, 0.875),
                (0.263, 0.916),
                (0.268, 0.958),
                (0.341, 0.982),
                (0.4, 1.061),
                (0.469, 1.084),
                (0.483, 1.121),
                (0.477, 1.163),
                (0.453, 1.189),
                (0.389, 1.189),
                (0.362, 1.156),
                (0.329, 1.097),
                (0.14, 1.081),
            ],
            natural,
            56,
        )
        for rr, z, r in [
            (0.286, 0.569, 0.023),
            (0.204, 0.753, 0.024),
            (0.203, 0.811, 0.018),
            (0.256, 0.89, 0.02),
            (0.464, 1.134, 0.03),
        ]:
            torus((0, 0, z), rr, r, M.cut, 56, 7)
        cyl((0, 0, 1.183), 0.395, 0.012, water, 48)
        lathe(
            O,
            [
                (0.151, 1.051),
                (0.178, 1.188),
                (0.163, 1.23),
                (0.141, 1.256),
                (0.124, 1.321),
                (0.092, 1.379),
                (0.099, 1.447),
                (0.124, 1.491),
                (0.113, 1.524),
                (0.092, 1.557),
                (0.082, 1.614),
                (0.113, 1.647),
                (0.116, 1.677),
                (0.09, 1.694),
                (0, 1.695),
            ],
            damp,
            48,
        )
        for i in range(20):
            a = i * tau / 20
            bend(
                [xy(a, 0.224, 0.956), xy(a, 0.303, 0.968), xy(a, 0.39, 1.021), xy(a, 0.443, 1.084)],
                [0.014, 0.043, 0.047, 0.022],
                M.cut,
                8,
                3,
            )
            ball(xy(a, 0.112, 1.47), (0.036, 0.026, 0.094), natural, 10, (0, 0.24, a))
        for j in range(4):
            a = j * pi * 0.5 + 0.33
            with Local(xy(a, 0.39, 1.175), a):
                rod((-0.025, 0, 0), (0.115, 0, 0.004), 0.036, M.brass, 14)
                cyl((0.107, 0, 0.002), 0.043, 0.016, M.brass, 16, 0.004, (0, pi / 2, 0))
        moving_water()


def build():
    log("Garden")
    flagstones()
    gardenwalls()
    pergola()
    fountain()
    flush()
    log("Garden built")
