from props import *
from tree import Leaves, leafshade


def spraymat(name="Leaf", trans=0.27, rough=0.51, spec=0.26, noise_scale=12, extra=0):
    m, t, p, o = basic(name, 0.3, rough, 0, spec)
    vc = node(t, "ShaderNodeVertexColor", layer_name="Tint").outputs[0]
    if noise_scale:
        v = worldpos(t)
        q = noise(t, v, noise_scale, 3, 0.63)
        vc = multiply(t, vc, ramp(t, q, [(0.22, 0.55), (0.73, 1.22)]))
    put(t, p.inputs["Base Color"], vc)
    if extra:
        put(
            t,
            p.inputs["Normal"],
            node(t, "ShaderNodeBump", {"Height": q, "Strength": 0.43, "Distance": extra}).outputs[0],
        )
    if trans:
        tr = node(t, "ShaderNodeBsdfTranslucent", {"Color": multiply(t, vc, (1.19, 1.24, 0.83))})
        sh = node(t, "ShaderNodeMixShader", {0: trans, 1: p.outputs[0], 2: tr.outputs[0]}).outputs[0]
        put(t, o.inputs[0], sh)
    layout(t)
    return m


def mats():
    M.vine = spraymat("Bougainvillea • leaves", 0.27, 0.48, 0.23, 27, 0.0005)
    M.bloom = spraymat("Bougainvillea • bracts", 0.31, 0.69, 0.18, 48, 0.00039)
    M.rosemary = spraymat("Waxy evergreens", 0.23, 0.49, 0.28, 14)
    M.cypress = spraymat("Cipresso", 0.28, 0.61, 0.23, 7)
    t = M.cypress.node_tree
    p = next(j for j in t.nodes if j.type == "BSDF_PRINCIPLED")
    clr = node(t, "ShaderNodeVertexColor", layer_name="Tint").outputs[0]
    put(t, p.inputs["Emission Color"], multiply(t, clr, (0.09, 0.104, 0.092)))
    p.inputs["Emission Strength"].default_value = 1.0
    layout(t)
    M.olive = spraymat("Olea europaea", 0.22, 0.42, 0.31, 16)
    M.dryleaf = spraymat("Dry litter", 0.15, 0.79, 0.19, 126, 0.0009)
    M.stem = simple("Stems", "60612b", 0.64)
    M.sage = simple("Herb stems", "797546")
    M.fiber = simple("Straw", "b4945d", 0.76)
    M.umbel = simple("Pollinia", "f0deb4", 0.82)
    M.earthen = pbr(
        "Flowerpots • fired clay",
        "plastered_wall_03",
        0.89,
        (1.54, 0.67, 0.379),
        0.83,
        0.725,
        weather=0.67,
        bump=0.00058,
    )
    M.faded = pbr(
        "Flowerpots • antique",
        "worn_mossy_plasterwall",
        0.88,
        (1.128, 0.616, 0.428),
        0.68,
        0.57,
        weather=0.45,
    )
    M.orange = grain("Flowerpots • matt", "8b3e23", "d17a51", 5.6, 0.71, amp=0.00086)


@lru_cache(None)
def hue(s):
    return np.array(COL(s)[:3], "f")


def nrm(a):
    return a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1.0e-7)


def npcol(colors, i):
    return np.array([COL(x)[:3] for x in colors], dtype="f")[i]


class Spray:
    def __init__(self):
        self.a = []

    def blade(self, start, direction, width, c, twist=None, kink=None):
        if twist is None:
            twist = u(-1.13, 1.13)
        if kink is None:
            kink = u(-0.045, 0.106)
        if isinstance(c, str):
            c = hue(c)
        self.a.append((*start, *direction, width, *c[:3], twist, kink))

    def geo(self, name, m, mode=0, a=None):
        # Angled leaves have an independent crosswise fold and a bent tip. Vectors in local space.
        if a is None:
            if len(self.a) < 1:
                return
            a = np.array(self.a, dtype="f")
        count = len(a)
        s = a[:, 0:3]
        d = a[:, 3:6]
        up = np.zeros_like(d)
        up[:, 2] = 1
        up[np.abs(nrm(d)[:, 2]) > 0.997] = [1, 0, 0]
        cross = nrm(np.cross(d, up))
        H = nrm(np.cross(cross, d))
        w = (cross * np.cos(a[:, 10:11]) + H * np.sin(a[:, 10:11])) * a[:, 6:7]
        H = nrm(np.cross(w, d))
        L = np.linalg.norm(d, axis=-1, keepdims=True)
        tipoff = H * (a[:, 11:12] * L)
        if mode == 0:
            vv = np.stack(
                [
                    s,
                    s + d * 0.465 - w * 0.91 + tipoff * 0.86,
                    s + d * 0.445 + tipoff - H * a[:, 6:7] * 0.32,
                    s + d * 0.457 + w + tipoff * 0.78,
                    s + d,
                ],
                1,
            )
            f = np.array([(0, 2, 1), (0, 3, 2), (1, 2, 4), (2, 3, 4)], "i")
            mul = [0.47, 0.99, 0.91, 0.96, 1.17]
        elif mode == 1:  # needles
            vv = np.stack([s, s + d * 0.44 - w + tipoff, s + d * 0.48 + w + tipoff, s + d], 1)
            f = np.array([(0, 2, 1), (1, 2, 3)], "i")
            mul = [0.41, 0.95, 0.89, 1.24]
        elif mode == 2:  # rounded leaves and bracts
            vv = np.stack(
                [
                    s,
                    s + 0.47 * d - 0.99 * w + tipoff,
                    s + 0.42 * d + tipoff * 0.42,
                    s + 0.45 * d + w + tipoff * 0.82,
                    s + 0.827 * d - w * 0.73 + tipoff * 0.83,
                    s + 0.848 * d + w * 0.77 + tipoff * 0.6,
                    s + d,
                ],
                1,
            )
            f = np.array([(0, 2, 1), (0, 3, 2), (1, 2, 4), (2, 3, 5), (4, 2, 6), (2, 5, 6)], "i")
            mul = [0.55, 0.86, 0.95, 0.89, 0.97, 1, 0.98]
        elif mode == 3:
            vv = np.stack(
                [
                    s,
                    s + d * 0.732 - w + tipoff,
                    s + d * 0.684 + w + tipoff,
                    s + d - w * 0.438,
                    s + d + w * 0.486,
                ],
                1,
            )
            f = np.array([(0, 2, 1), (1, 2, 3), (3, 2, 4)], "i")
            mul = [0.46, 0.904, 0.97, 1.1, 1.035]
        elif mode == 4:
            vv = np.stack(
                [
                    s,
                    s + d * 0.185 - w * 0.75 + tipoff * 0.4,
                    s + d * 0.25 + w * 0.795 + tipoff * 0.73,
                    s + d * 0.616 - w + tipoff * 0.99,
                    s + d * 0.68 + 0.88 * w + tipoff,
                    s + d,
                ],
                1,
            )
            f = np.array([(0, 2, 1), (1, 2, 3), (3, 2, 4), (3, 4, 5)], "i")
            mul = [0.6, 0.83, 0.93, 0.89, 1.14, 1.08]
        K = len(mul)
        ff = (np.arange(count, dtype="i")[:, None, None] * K + f[None]).reshape(-1, 3)
        color = np.ones((count, K, 4), "f")
        color[:, :, :3] = np.array(mul, dtype="f")[None, :, None] * a[:, None, 7:10]
        return make_mesh(name, vv.reshape(-1, 3), ff, m, None, True, colors=color.reshape(-1, 4))

    def build(self, name, m, mode=0, p=O, r=0, s=1):
        me = self.geo(name, m, mode)
        if me:
            return obj(name, me, p, r, s)


def pine_mesh(seed):
    rng = np.random.default_rng(seed)
    # Crown of upward reaching sprays on the branches of a tall Italian cypress, 8 m tall
    n = 3281
    z = rng.uniform(0.041, 0.999, n)
    az = rng.uniform(0, tau, n) + 6.8 * z
    radius = (np.sin(np.pi * z**0.737) ** 0.524) * (0.97 - 0.43 * z)
    radius = (
        radius
        * (
            1
            + 0.12 * np.sin(az * 4.03 + z * 15)
            + 0.087 * np.sin(az * 7.04 - 13 * z)
            + 0.048 * np.sin(z * 32)
            + 0.059 * np.cos(z * 52 + az * 2.83)
        )
        * rng.uniform(0.46, 1.085, n)
    )
    centers = np.column_stack(
        (
            0.09 * np.sin(z * 4) + radius * np.cos(az),
            0.04 * np.cos(z * 13) + radius * np.sin(az),
            z * 7.62,
        )
    )
    count = 25
    root = np.repeat(centers, count, axis=0)
    yaw = np.repeat(az, count)
    n = len(yaw)
    length = rng.uniform(0.061, 0.208, n)
    root += rng.normal(0, 0.062, (n, 3)) * np.minimum(1, ((8 - root[:, 2]) * 0.85))[:, None]
    tilt = rng.uniform(0.0, 0.918, n)
    phi = yaw + rng.uniform(-1.91, 1.91, n)
    d = np.column_stack(
        (length * np.sin(tilt) * np.cos(phi), length * np.sin(tilt) * np.sin(phi), length * np.cos(tilt))
    )
    near_tip = np.clip((7.8 - root[:, 2]) / 0.88, 0.18, 1.0)[:, None]
    tone = np.repeat(rng.integers(0, 7, n // count), count)
    colors = npcol(["203921", "344321", "20391f", "405529", "263a21", "405329", "37472d"], tone)
    colors *= rng.uniform(0.71, 1.21, (n, 1))
    colors *= 1.42 + 0.55 * (root[:, 2:3] / 8.0)
    par = np.column_stack(
        (
            root,
            d,
            rng.uniform(0.011, 0.032, (n, 1)) * near_tip,
            colors,
            rng.uniform(-3.1, 3.1, n),
            rng.uniform(-0.105, 0.135, n),
        )
    ).astype("f")
    return Spray().geo("Italian cypress • " + str(seed), M.cypress, 1, par)


@lru_cache(None)
def cypress_proto(i):
    return pine_mesh(2048 + i)


def cypress(x, y, z, h, w=1, idx=None):
    j = R.randrange(3) if idx is None else idx
    obj(
        "Cipresso",
        cypress_proto(j),
        (x, y, z),
        (u(-0.023, 0.023), u(-0.019, 0.019), u(0, tau)),
        (w * h / 8, w * h / 8, h / 8),
    )
    rod((x, y, z - 0.03), (x, y, z + h * 0.79), h * 0.015, M.bark, 9, 0.011)
    for k in range(48):
        f = u(0.06, 0.71)
        a = u(0, tau)
        rod(
            (x, y, z + h * f),
            V((x, y, z + h * (f + 0.055))) + xy(a, h * 0.046 * w),
            h * 0.0023,
            M.branch,
            5,
            0.008,
        )


def olive(p, height=4.0, span=1.0, seed=669, leafdetail=1):
    rr = random.Random(seed)
    U = rr.uniform
    H = height
    A = U(0.1, 6.2)
    blades = Spray()
    with Local(p, A):
        trunk = spline(
            [
                (0, 0, -0.02),
                (0.025, -0.021, H * 0.12),
                (-0.114, 0.023, H * 0.223),
                (-0.057, 0.046, H * 0.296),
                (-0.137, 0.075, H * 0.397),
            ],
            5,
        )
        tube(
            trunk,
            [H * (0.054 - 0.031 * i / (len(trunk) - 1)) for i in range(len(trunk))],
            M.bark,
            14,
            offset=U(0, 1.4),
            rough=0.19,
        )
        for j in range(6):
            a = (j * 2.4) + U(-0.166, 0.192)
            start = trunk[rr.randrange(13, 21)]
            dst = xy(a, U(0.137, 0.333) * H * span, U(0.53, 0.699) * H)
            q = start.lerp(dst, 0.44) + xy(a + 0.76, 0.081 * H, U(-0.09, 0.035) * H)
            ss = spline([start, q, q.lerp(dst, 0.58) + xy(a + 1.9, 0.037 * H), dst], 3)
            tube(
                ss,
                [H * (0.021 - 0.013 * i / (len(ss) - 1)) for i in range(len(ss))],
                M.bark,
                9,
                offset=U(0, 1.8),
                rough=0.136,
            )
            for k in range(5):
                r = ss[rr.randrange(5, len(ss))]
                ang = a + U(-2.4, 2.4)
                d = xy(ang, U(0.055, 0.221) * H * span, U(0.07, 0.272) * H)
                end = r + d + Z * (0.069 if j % 2 == 0 else -0.02) * H
                mid = r.lerp(end, 0.48) + xy(ang + 1.46, U(-0.09, 0.063) * H, 0.023 * H)
                tube([r, mid, end], [0.0105 * H, 0.006 * H, 0.0022 * H], M.bark, 7)
                for i in range(9):
                    b = mid.lerp(end, U(0.03, 1.0))
                    az = ang + U(-2.5, 2.5)
                    tip = b + xy(az, U(0.045, 0.163) * H, U(-0.068, 0.138) * H)
                    tube(
                        [b, b.lerp(tip, 0.54) + Z * 0.03 * H, tip],
                        [0.0023 * H, 0.0013 * H, 0.0008],
                        M.branch,
                        4,
                    )
                    for m in range(4):
                        aa = az + U(-1.86, 1.86)
                        rp = tip.lerp(b, U(0.0, 0.65))
                        twig = xy(aa, U(0.031, 0.096) * H, U(-0.035, 0.077) * H)
                        ep = rp + twig
                        for kk in range(12):
                            t = (kk + 0.41) / 12
                            pos = rp + twig * t
                            v = xy(
                                aa + U(0.29, 1.75) * (-1 if kk % 2 else 1), 1, U(-0.36, 1.4)
                            ).normalized()
                            L = U(0.062, 0.135) * leafdetail
                            blades.blade(
                                pos,
                                v * L,
                                U(0.008, 0.017) * leafdetail,
                                rr.choice(
                                    [
                                        "57643a",
                                        "647644",
                                        "374929",
                                        "6a7844",
                                        "354422",
                                        "424e35",
                                        "8e996b",
                                        "647649",
                                        "586341",
                                        "5a6533",
                                        "333f26",
                                    ]
                                ),
                                U(-2, 2),
                                U(-0.121, 0.128),
                            )
        blades.build("Olivo", M.olive, 1)


def pot(p, r, h=None, kind=0, patina=None):
    h = h or r * 1.64
    mat = patina or pick([M.faded, M.earthen, M.clay, M.orange])
    p = V(p)
    with Local(p, 0):
        if kind == 0:
            pf = [
                (0.52, 0),
                (0.62, 0.025),
                (0.61, 0.087),
                (0.67, 0.158),
                (0.834, 0.366),
                (0.934, 0.648),
                (0.944, 0.762),
                (0.97, 0.798),
                (0.966, 0.83),
                (1.0, 0.846),
                (0.99, 0.964),
                (0.97, 0.986),
                (0.897, 1),
                (0.88, 0.994),
                (0.873, 0.858),
                (0.78, 0.47),
                (0, 0.41),
            ]
        elif kind == 1:
            pf = [
                (0, 0.01),
                (0.51, 0),
                (0.57, 0.035),
                (0.52, 0.096),
                (0.55, 0.163),
                (0.74, 0.242),
                (0.889, 0.392),
                (0.978, 0.572),
                (1, 0.672),
                (0.982, 0.77),
                (0.91, 0.832),
                (0.789, 0.89),
                (0.677, 0.918),
                (0.677, 0.946),
                (0.745, 0.966),
                (0.739, 0.992),
                (0.642, 1),
                (0.623, 0.982),
                (0.61, 0.918),
                (0.78, 0.807),
                (0, 0.704),
            ]
        elif kind == 2:
            pf = [
                (0, 0),
                (0.44, 0),
                (0.495, 0.051),
                (0.47, 0.16),
                (0.71, 0.262),
                (0.93, 0.54),
                (0.94, 0.73),
                (0.92, 0.806),
                (0.867, 0.854),
                (0.92, 0.893),
                (0.992, 0.911),
                (1, 0.961),
                (0.92, 1),
                (0.856, 0.986),
                (0.847, 0.92),
                (0.77, 0.871),
                (0, 0.76),
            ]
        else:
            pf = [
                (0, 0),
                (0.59, 0),
                (0.63, 0.043),
                (0.601, 0.1),
                (0.79, 0.524),
                (0.899, 0.76),
                (0.969, 0.768),
                (0.99, 0.81),
                (1, 0.952),
                (0.976, 1),
                (0.876, 1),
                (0.869, 0.84),
                (0.801, 0.725),
                (0, 0.608),
            ]
        lathe(O, [(a * r, b * h) for a, b in pf], mat, 40, off=u(0, 0.68))
        if kind == 0:
            for f, w, a in [
                (0.825, 0.97, 0.016),
                (0.659, 0.941, 0.018),
                (0.598, 0.92, 0.012),
                (0.22, 0.73, 0.018),
            ]:
                torus((0, 0, h * f), r * w, r * a, mat, 40, 6)
            for i in range(14):
                ang = tau * i / 14
                ball(
                    xy(ang, r * 0.889, h * 0.498),
                    (0.042 * r, 0.079 * r, 0.082 * r),
                    mat,
                    8,
                    (0, 0.31, ang),
                )
        elif kind == 1:
            for sg in (-1, 1):
                bend(
                    [
                        (sg * r * 0.68, 0, h * 0.939),
                        (sg * r * 0.978, 0, h * 0.951),
                        (sg * r * 1.132, 0, h * 0.797),
                        (sg * r * 0.93, 0, h * 0.548),
                    ],
                    0.049 * r,
                    mat,
                    9,
                )
            for f, w in [(0.389, 0.89), (0.432, 0.915), (0.821, 0.937)]:
                torus((0, 0, h * f), r * w, r * 0.018, mat, 36, 6)
        if kind == 2:
            for a in seq(0, tau, 16)[:-1]:
                ball(
                    xy(a, 0.835 * r, 0.437 * h), (0.066 * r, 0.075 * r, 0.224 * h), mat, 10, (0, 0.52, a)
                )
        cyl((0, 0, h * 0.897), (0.659 if kind == 1 else 0.887) * r, 0.016, M.soil, 32)
    return p + Z * h * 0.895


def pot_scan(p, r):
    place("planter_pot_clay", p, u(0, tau), w=r * 2)
    cyl(V(p) + Z * r * 1.491, r * 0.902, r * 0.068, M.soil, 28)
    return V(p) + Z * r * 1.498


# Annuals, woody herbs and flowers in loose, asymmetric clumps
@lru_cache(None)
def herbmesh(seed, floral=0):
    rr = random.Random(seed * 3732 + floral * 59)
    U = rr.uniform
    pick0 = rr.choice
    blades = Spray()
    dots = Spray()
    stems = Spray()
    for i in range(131 if floral in [0, 1] else 59):
        a = U(-pi, pi)
        r = rr.random() ** 0.56
        p = xy(a, 0.09 * r, 0.0)
        q = xy(a, 0.189 * r, U(0.23, 0.44) * (1.0 - 0.49 * r * r))
        stems.blade(p, q, 0.0019, "666332", a, 0.039)
        for j in range(18 if floral in [0, 1] else 10):
            t = U(0.07, 0.98)
            base = p + q * t + Z * (0.02 * sin(pi * t))
            ang = 2.39 * j + a
            v = (xy(ang, U(0.6, 1.0), U(0.34, 1.37)) + q * 0.95).normalized()
            L = U(0.022, 0.067) if floral in [0, 1] else U(0.038, 0.084)
            col = pick0(
                ["627346", "5a6640", "6f7957", "4f613e", "454f28", "717651", "616c4d"]
                if floral == 1
                else ["38461c", "4b602c", "445d22", "334d14", "567428", "415527", "628035"]
            )
            blades.blade(
                base,
                v * L,
                L * (U(0.039, 0.115) if floral in [0, 1] else U(0.272, 0.52)),
                col,
                U(-1.47, 1.56),
                U(-0.09, 0.157),
            )
        if floral == 1 and rr.random() < 0.63:
            shoot = xy(a, U(0.01, 0.12), U(0.116, 0.238))
            stems.blade(p + q, shoot, 0.0017, "77875f", U(-1.52, 1.42), -0.03)
            for k in range(17):
                b = p + q + shoot * (0.654 + 0.021 * k)
                ang = k * 2.3999
                dots.blade(
                    b,
                    xy(ang, U(0.005, 0.012), 0.012),
                    0.00365,
                    pick0(["787099", "a99cca", "7965ab", "654c8f", "8f7da4", "b7a4c9"]),
                    a,
                    0.134,
                )
        if floral in [2, 3, 4] and rr.random() < 0.26:
            shoot = xy(a, U(0.009, 0.081), U(0.051, 0.157))
            stems.blade(p + q, shoot, 0.0022, "516525", a, 0.038)
            top = p + q + shoot
            for m in range(12):
                ang = m * 2.395
                b = top + xy(ang, U(0.009, 0.049), U(0.0, 0.032))
                for k in range(5):
                    ang1 = k * tau / 5 + a
                    col = pick0(
                        {
                            2: ["9f1620", "d7382c", "cf2433", "b41326", "d32c28", "cc0c13"],
                            3: ["ffe9cf", "fff8ec", "ece1c9", "efded2"],
                            4: ["d55051", "ea8d86", "e86466", "ce4e53", "f49781"],
                        }[floral]
                    )
                    dots.blade(
                        b,
                        xy(ang1, U(0.011, 0.019), U(-0.002, 0.017)),
                        0.008,
                        col,
                        U(-0.513, 0.68),
                        -0.122,
                    )
    return (
        blades.geo("Rosemary" if floral == 0 else "Flowers", M.rosemary, 1 if floral < 2 else 2),
        stems.geo("Filaments", M.rosemary, 1),
        dots.geo("Flowers", M.bloom, 3),
    )


def herb(p, s=1, kind=0, rr=None):
    if rr is None:
        rr = u(0, tau)
    for d in herbmesh(R.randrange(3), kind):
        if d:
            obj(d.name, d, p, rr, s)


def shrub(p, s, idx=None):
    if idx == None:
        idx = R.randrange(4)
    place("shrub_02", V(p) - Z * s * 0.075, u(0, tau), s, idx)


def weeds(p, r=0.3, n=10, scale=1):
    p = V(p)
    for i in range(n):
        a = u(0, tau)
        P = p + xy(a, r * u(0.08, 1), -0.006)
        t = rnd()
        if t < 0.39:
            place("weed_plant_02", P, u(0, tau), u(0.48, 0.94) * scale, R.randrange(5))
        elif t < 0.83:
            place("grass_medium_02", P, u(0, tau), u(0.29, 0.73) * scale, R.randrange(5))
        else:
            place("periwinkle_plant", P, u(0, tau), u(0.33, 0.62) * scale, R.randrange(6))
