from props import *
from garden import TX, TY, G


def leafshade():
    m, t, p, o = basic("Citrus limon • foliage", 0.27, 0.392, 0, 0.27)
    c = tex(t, AS / "limonaia/folia.png")
    tint = node(t, "ShaderNodeVertexColor", layer_name="Tint").outputs[0]
    albedo = multiply(t, c, tint)
    put(t, p.inputs["Base Color"], multiply(t, albedo, (1.02, 1.025, 0.87)))
    bw = node(t, "ShaderNodeRGBToBW", {0: c}).outputs[0]
    put(
        t,
        p.inputs["Normal"],
        node(t, "ShaderNodeBump", {"Height": bw, "Strength": 0.36, "Distance": 0.00087}).outputs[0],
    )
    # A waxy cuticle over pigment with a translucent lamina in back light
    tr = node(t, "ShaderNodeBsdfTranslucent", {"Color": multiply(t, albedo, (1.75, 1.57, 0.96))})
    bsdf = node(t, "ShaderNodeMixShader", {0: 0.405, 1: p.outputs[0], 2: tr.outputs[0]}).outputs[0]
    put(t, o.inputs[0], bsdf)
    layout(t)
    return m


class Leaves:
    def __init__(self):
        self.params = []

    def add(self, p, d, l, transverse=None, texture=None, flatten=False):
        v = V(d).normalized()
        if transverse is None:
            t = v.cross(Z).normalized()
            if t.length < 0.04:
                t = X
            t = Quaternion(v, u(-0.83, 0.83)) @ t
        else:
            t = V(transverse).normalized()
        n = t.cross(v).normalized()
        if n.z < 0:
            n = -n
            t = -t
        if texture is None:
            q = rnd()
            texture = 0 if q < 0.56 else 2 if q < 0.86 else 1 if q < 0.982 else 3
        f = u(0.75, 1.21) if texture != 1 else u(0.64, 0.96)
        self.params.append(
            [
                *p,
                *v,
                *t,
                *n,
                l,
                l * u(0.178, 0.289),
                texture,
                u(0.025, 0.151) if not flatten else 0.014,
                u(0.02, 0.075) if not flatten else 0.007,
                u(-0.25, 0.25),
                u(-0.4, 0.4),
                u(-0.068, 0.068),
                f * u(0.86, 1.13),
                f,
                f * u(0.83, 1.07),
                1.0,
            ]
        )

    def create(self, name, mat, detail=9):
        if not self.params:
            return
        # Interpolate blade widths on asymmetric longitudinal sections. The midrib is its own crease.
        p = np.asarray(self.params, dtype="f")
        # The gardener thins the inner leaves and opens a window to the morning sun.
        if name.startswith("Citrus") or name.startswith("Foliage"):
            pt = p[:, :3] + p[:, 3:6] * p[:, 12:13] * 0.5
            dr = np.array([0.4646, 0.7508, 0.4700])
            ray = pt - np.array([0.336 - TX, 10.195 - TY, 1.192 - G])
            along = ray @ dr
            dist = np.linalg.norm(ray - along[:, None] * dr, axis=1)
            strength = np.clip((0.44 - dist) / 0.39, 0, 1)
            keep = (0.64 if name.startswith("Citrus") else 0.95) * (1.0 - strength * 0.98)
            hold = np.random.default_rng(len(pt) * 503 + 53).random(len(pt)) < keep
            p = p[hold]
            if len(p) == 0:
                return
        count = len(p)
        times = np.linspace(0, 1, detail, dtype="f")
        fixed = [
            0,
            0.055,
            0.111,
            0.166,
            0.222,
            0.278,
            0.333,
            0.389,
            0.444,
            0.50,
            0.555,
            0.611,
            0.667,
            0.722,
            0.778,
            0.834,
            0.889,
            0.944,
            1,
        ]
        profile = [
            0.033,
            0.067,
            0.342,
            0.52,
            0.69,
            0.809,
            0.898,
            0.946,
            0.976,
            1.0,
            0.97,
            0.93,
            0.881,
            0.797,
            0.682,
            0.519,
            0.317,
            0.113,
            0.011,
        ]
        # Geometry follows the leaf margin, touching only the colored interior of the atlas.
        prof = np.interp(times, fixed, profile)
        # Directly measure the texture silhouette for accurate UV placement
        L, R = blade_edges(detail)
        cols = np.array([0, 1, 2], dtype="i")
        C = 3
        D = detail
        t = times[None, :, None, None]
        s = np.linspace(-1.0, 1.0, C)[None, None, :, None]
        par = lambda a: p[:, None, None, a : a + 1]
        tri = par(12)
        direction = p[:, None, None, 3:6]
        across = p[:, None, None, 6:9]
        normal = p[:, None, None, 9:12]
        prof = prof[None, :, None, None]
        tip = np.sin(t * pi)
        blade = tip * (par(15) + par(17) * (t - 0.5) * 0.4)
        displace = blade + prof * (
            np.abs(s) * (par(16) + 0.012 * np.sin(20 * t + par(18) * 17))
            + s * (t - 0.45) * par(18) * 0.38
        )
        vv = (
            p[:, None, None, 0:3]
            + direction * t * tri
            + across * (s * prof * par(13) + par(19) * tip * tri)
            + normal * (tri * displace)
        )
        tv = p[:, 14].astype(int)
        uu = L[tv, :, None, None] * (0.5 - s * 0.5) + R[tv, :, None, None] * (0.5 + s * 0.5)
        uv = np.empty((count, D, C, 2), "f")
        uv[:, :, :, 0] = uu[:, :, :, 0]
        uv[:, :, :, 1] = 0.056 + 0.934 * t[0, :, :, 0]
        co = np.repeat(p[:, 20:24], D * C, axis=0)
        ids = np.arange(count * D * C, dtype="i").reshape(count, D, C)[:, :-1, :-1].ravel()
        ff = np.stack((ids, ids + 1, ids + 1 + C, ids + C), 1)
        return mesh(name, vv.reshape(-1, 3), ff, mat, uv.reshape(-1, 2)[ff.ravel()], True, colors=co)


@lru_cache(None)
def blade_edges(d):
    im = img(str(AS / "limonaia/folia.png"))
    w, h = im.size
    pix = np.empty(w * h * 4, "f")
    im.pixels.foreach_get(pix)
    al = pix.reshape(h, w, 4)[:, :, 3]
    L = np.empty((4, d), "f")
    R = L.copy()
    for j in range(4):
        for i, t in enumerate(np.linspace(0.056, 0.99, d)):
            row = al[int(t * h)]
            lo = int((j + 0.007) * w / 4)
            hi = int((j + 0.994) * w / 4)
            inds = np.flatnonzero(row[lo:hi] > 0.965) + lo
            if len(inds) > 5:
                L[j, i] = (inds[0] + 2) / w
                R[j, i] = (inds[-1] - 2) / w
            else:
                L[j, i] = (j + 0.49) * 0.25
                R[j, i] = (j + 0.51) * 0.25
    return L, R


def animate_leaf_cloud(o, pivot, amount=0.018, limit=None):
    if o is None:
        return
    shift = V(pivot)
    o.data.transform(Matrix.Translation(-shift))
    o.location += shift
    phase = u(-2.8, 3.6)
    q = u(0.92, 1.13)
    phase2 = u(-pi, pi)
    for f in range(-4, 1388, 5):
        t = f / 30.0
        breeze = (
            0.62
            + 0.24 * cos(1.35 * t)
            + 0.157 * sin(2.37 * t + phase2)
            + 0.71 * exp(-(((t - 20.88) * 1.09) ** 2))
            + 0.63 * exp(-(((t - 23.51) * 1.36) ** 2))
        )
        a = amount * breeze
        a1 = (
            0.61 * sin(t * 2.34 + pivot[0])
            + 0.24 * sin(t * 5.37 * q + phase)
            + 0.19 * cos(t * 9.4 * q + phase2)
        )
        a2 = (
            0.43 * sin(t * 2.43 * q + phase2)
            + 0.35 * sin(t * 6.52 + phase)
            + 0.15 * sin(t * 9.2 * q + phase)
        )
        key(
            o,
            "rotation_euler",
            f,
            (a * a1, a * (a2 + 0.66 * sin(t * 2.34 + pivot[0])), a * (a1 + a2) * 0.54),
        )


class Citrus:
    def __init__(self, k=1):
        self.leafmat = leafshade()
        self.fruits = []
        self.nl = 0
        self.density = k

    def fruit(self, base, extent=1, tilt=None):
        size = u(0.965, 1.375) * extent
        tilt = tilt or V((u(-0.25, 0.25), u(-0.23, 0.23), 1)).normalized()
        c = V(base) - tilt * (0.052 * size + u(0.018, 0.063))
        if any((x - c).length < 0.096 * size for x in self.fruits):
            return
        if c.z < 1.21 and (c - V((0, 0, c.z))).length > 1.22:
            return
        self.fruits.append(c)
        direction = tilt.to_track_quat("Z", "Y") @ Quaternion(Z, u(0, tau))
        place("lemon", c, direction, size, c="mid", n="Citrus • fruit")
        rod(c + tilt * (0.042 * size), base, 0.0034, M.branch, 6)
        ball(c + tilt * (0.045 * size), (0.009, 0.009, 0.006), M.branch, 9, direction)
        for i in range(5):
            a = i * tau / 5.0
            v = xy(a, 0.009)
            ball(c + tilt * (0.044 * size) + v, (0.009, 0.003, 0.0027), M.branch, 6, (0, 0.42, a))

    def twig(self, p, d, L, leaves, fruit=False, special=False):
        d = V(d).normalized()
        side = d.cross(Z).normalized()
        if side.length < 0.02:
            side = Y
        arc = u(0.015, 0.095)
        fall = u(0.0, 0.143) if not fruit else u(0.156, 0.31)
        sidebend = side * u(-0.06, 0.06)
        pts = [
            p + d * L * t + Z * (sin(t * pi) * arc - fall * t * t) + sidebend * sin(t * pi)
            for t in seq(0, 1, 6)
        ]
        tube(pts, [0.0049, 0.0044, 0.0038, 0.0033, 0.0029, 0.0024, 0.00145], M.branch, 5)
        count = max(8, int(L * u(24, 34) * self.density))
        a = u(-pi, pi)
        ix = rnd()
        if fruit:
            self.fruit(pts[-1])
            if rnd() < 0.37:
                self.fruit(pts[4])
        for j in range(count):
            t = 0.075 + 0.91 * (j + 0.3 * rnd()) / count
            k = int(6 * t)
            base = pts[k].lerp(pts[k + 1], t * 6 - k)
            v = (pts[k + 1] - pts[k]).normalized()
            a += 2.40 + u(-0.22, 0.22)
            radial = Quaternion(v, a) @ side
            v1 = (v * u(0.34, 0.95) + radial * u(0.55, 1.18) + Z * u(-0.38, 0.37)).normalized()
            v1.z = v1.z * 0.78 + u(-0.06, 0.18)
            l = u(0.095, 0.175) * (1.07 - 0.23 * t)
            if special:
                l *= 1.18
            tt = base + v1 * 0.012
            if special or rnd() < 0.24:
                rod(base, tt, 0.00128, M.branch, 5)
            else:
                tt = base
            leaves.add(tt, v1, l)

    def branch(self, start, end, r0, r1, rough=0.072, k=5, N=10):
        d = end - start
        L = d.length
        U = d.orthogonal().normalized()
        V2 = d.normalized().cross(U)
        side = d.cross(Z).normalized()
        j1 = side * u(-0.136, 0.136) + Z * u(0.012, 0.145)
        line = []
        radii = []
        for j in range(k + 1):
            t = j / k
            v = (
                start
                + d * t
                + j1 * L * sin(pi * t)
                + (U * u(-1, 1) + V2 * u(-1, 1)) * rough * L * min(1, sin(pi * t) * 1.5)
            )
            line.append(v)
            radii.append(lerp(r0, r1, t) * u(0.96, 1.091))
        tube(line, radii, M.bark if r0 > 0.012 else M.branch, N, offset=u(0, 1.9), rough=0.069)
        return line

    def growth(self, p, d, heavy):
        # A woody lateral divides into clusters of last year's shoots.
        leaves = Leaves()
        a = atan2(d.y, d.x)
        for j in range(6):
            th = a + (j - 2.5) * 0.671 + u(-0.31, 0.31)
            vec = (xy(th, 1, u(-0.68, 1.31)) + d.normalized() * 0.73).normalized()
            if j in (0, 4):
                vec.z += 0.57
            target = p + vec * u(0.36, 0.808)
            limb = self.branch(p, target, u(0.009, 0.019), 0.0048, 0.046, 4, 7)
            for k in range(5):
                t = 2 if k < 2 else 3 if k == 2 else 4
                v = xy(th + u(-2.18, 2.18), 1, u(-0.6, 1.15))
                if target.z > 4.22:
                    v.z -= 0.42
                if target.z < 2.26:
                    v.z += 0.54
                fr = rnd() < (heavy * 0.15)
                self.twig(limb[t], v + vec * 0.23, u(0.286, 0.58), leaves, fruit=fr)
        self.nl += len(leaves.params)
        ob = leaves.create("Citrus foliage", self.leafmat, 10 if Q else 7)
        animate_leaf_cloud(ob, p, u(0.0073, 0.0188))

    def build(self):
        group("10 | The lemon • branches")
        # coordinates from planting pit in metres
        wood = [
            (0, 0, 0.017),
            (-0.021, -0.038, 0.184),
            (-0.067, -0.036, 0.322),
            (-0.058, -0.022, 0.487),
            (-0.074, -0.028, 0.763),
            (-0.043, 0, 0.866),
            (0.003, 0.015, 1.087),
            (0.064, 0.037, 1.21),
        ]
        radii = [0.282, 0.223, 0.184, 0.172, 0.17, 0.164, 0.166, 0.147]
        tube(
            spline(wood, 4), [p.x for p in spline([(x, 0, 0) for x in radii], 4)], M.bark, 32, rough=0.078
        )
        for j in range(10):
            a = j * 2.4
            pts = [
                V(wood[4]) + xy(a, 0.092),
                xy(a, 0.15, 0.40),
                xy(a + 0.08, 0.229, 0.186),
                xy(a + 0.19, 0.36, 0.136),
                xy(a + 0.38, u(0.55, 0.8), 0.07),
            ]
            splinepts = spline(pts, 4)
            tube(
                splinepts,
                [0.016 + 0.064 * sin(i * pi / 16) for i in range(17)],
                M.bark,
                9,
                rough=0.05,
                offset=u(0, 0.75),
            )
        main = [
            [
                (-0.038, 0, 0.89),
                (-0.247, -0.15, 1.215),
                (-0.375, -0.282, 1.54),
                (-0.47, -0.524, 1.794),
                (-0.689, -0.792, 2.14),
                (-0.753, -1.186, 2.541),
                (-1.042, -1.426, 2.72),
            ],
            [
                (0, 0.016, 1.079),
                (0.148, -0.178, 1.29),
                (0.464, -0.52, 1.422),
                (0.691, -0.68, 1.71),
                (1.019, -0.973, 1.977),
                (1.094, -1.128, 2.302),
                (1.303, -1.552, 2.42),
            ],
            [
                (-0.017, 0, 1.021),
                (-0.153, 0.242, 1.33),
                (-0.326, 0.401, 1.602),
                (-0.573, 0.573, 1.977),
                (-0.83, 0.844, 2.135),
                (-1.05, 1.118, 2.542),
                (-1.413, 1.394, 2.765),
            ],
            [
                (0, 0, 1.08),
                (0.151, 0.123, 1.37),
                (0.472, 0.161, 1.582),
                (0.764, 0.465, 1.938),
                (1.136, 0.77, 2.122),
                (1.472, 0.916, 2.36),
                (1.686, 1.209, 2.49),
            ],
            [
                (0, 0, 1.0),
                (0.073, 0.061, 1.425),
                (0.038, 0.014, 1.867),
                (0.11, 0.004, 2.039),
                (0.229, -0.068, 2.52),
                (0.168, -0.19, 3.01),
                (0.389, -0.238, 3.64),
            ],
            [
                (0.06, 0.023, 1.30),
                (0.086, 0.20, 1.611),
                (0.119, 0.512, 1.97),
                (0.095, 0.692, 2.442),
                (0.161, 0.871, 2.644),
                (0.219, 1.214, 3.08),
                (0.117, 1.41, 3.35),
            ],
        ]
        group("11 | The lemon • living canopy")
        for i, line in enumerate(main):
            mult = [0.107, 0.106, 0.091, 0.089, 0.098, 0.068][i]
            radii = [mult * q for q in [1.04, 1, 0.829, 0.675, 0.563, 0.384, 0.162]]
            vv = spline(line, 4)
            rr = [p.x for p in spline([(r, 0, 0) for r in radii], 4)]
            tube(vv, rr, M.bark, 15, offset=u(0.05, 1.2), rough=0.054)
            for j in range(6):
                base = vv[11 + j * 2] if j < 5 else vv[-1]
                a = atan2(line[-1][1], line[-1][0]) + (-1) ** j * (1.402 - 0.151 * j) + u(-0.32, 0.21)
                if i == 4:
                    a = j * 2.41
                if j == 5:
                    a = atan2(line[-1][1], line[-1][0])
                L = u(0.54, 1.0)
                if i < 4:
                    lift = [0.89, 0.572, 1.271, 0.38, 0.80, 0.079][j] + u(-0.19, 0.26)
                else:
                    lift = u(0.268, 1.028)
                dest = base + xy(a, L, lift)
                br = self.branch(base, dest, mult * (0.487 - 0.039 * j), 0.0135, k=7, N=10)
                # Side twigs open up the lower crown, occasional cut stubs
                self.growth(dest, dest - base, 1.16 if i < 4 else 0.463)
                leaves = Leaves()
                for k in range(3):
                    tip = br[3 + k] + xy(a + (-1) ** k * 1.3, u(0.23, 0.54), u(-0.136, 0.54))
                    self.branch(br[3 + k], tip, 0.011, 0.006, 0.05, 5, 6)
                    for jj in range(3):
                        self.twig(
                            tip,
                            xy(a + u(-2.33, 2.33), 1, u(-0.76, 1.01)),
                            u(0.235, 0.49),
                            leaves,
                            fruit=rnd() < 0.079,
                        )
                self.nl += len(leaves.params)
                ob = leaves.create("Citrus young shoots", self.leafmat, 9 if Q else 7)
                animate_leaf_cloud(ob, base, u(0.006, 0.013))
        # Low, weight-bent fruiting branches encountered at close range
        group("12 | The lemon • low hanging fruit")
        hero = [
            [
                (-0.48, -0.49, 1.80),
                (-0.783, -0.428, 2.039),
                (-1.089, -0.36, 2.219),
                (-1.304, -0.319, 2.504),
                (-1.518, -0.282, 2.665),
                (-1.836, -0.325, 2.56),
            ],
            [
                (-0.649, -0.733, 2.091),
                (-0.961, -0.971, 2.31),
                (-1.153, -1.318, 2.57),
                (-1.277, -1.763, 2.628),
                (-1.507, -1.963, 2.501),
                (-1.847, -2.182, 2.422),
            ],
            [
                (-0.708, -0.79, 2.17),
                (-0.573, -0.77, 2.422),
                (-0.607, -0.73, 2.589),
                (-0.72, -0.581, 2.771),
                (-0.824, -0.431, 2.88),
                (-1.077, -0.331, 2.763),
            ],
            [
                (-0.328, 0.406, 1.65),
                (-0.614, 0.4, 1.942),
                (-0.819, 0.347, 2.205),
                (-1.079, 0.218, 2.258),
                (-1.354, 0.245, 2.322),
                (-1.579, 0.272, 2.164),
            ],
        ]
        for j, line in enumerate(hero):
            leaves = Leaves()
            pts = spline(line, 4)
            tube(pts, [0.032 - 0.028 * (i / 20) for i in range(21)], M.bark, 12, rough=0.046)
            for k in range(8):
                a = k * 2.4 + u(-0.27, 0.27)
                pos = pts[6 + 2 * k]
                self.twig(
                    pos,
                    xy(a, 0.94, u(-0.38, 0.71)),
                    u(0.256, 0.438),
                    leaves,
                    fruit=k in [2, 6],
                    special=True,
                )
            self.fruit(pts[-1], 1.149)
            self.fruit(pts[-3], 0.96)
            self.nl += len(leaves.params)
            ob = leaves.create("Foliage • sun catchers", self.leafmat, 14)
            animate_leaf_cloud(ob, pts[7], 0.017)
        log("Citrus leaves", self.nl, "fruits", len(self.fruits))


def build():
    R.seed(119)
    log("Orchard")
    with Local((TX, TY, G)):
        Citrus(1).build()
    flush()
    log("Orchard complete")
