"""Leaves, bits of soil and spent flowers collect in joints of the paving."""

from domestic import *
from garden import G, FX, FY, TX, TY


@lru_cache(None)
def groundgrid():
    me = bpy.data.meshes.get("Irregular flags / relief")
    N = 786 if Q else 358
    H = 605 if Q else 268
    if me is None:
        return np.full((3, 3), G)
    v = np.empty(len(me.vertices) * 3, "f")
    me.vertices.foreach_get("co", v)
    return v.reshape(H, N, 3)[:, :, 2].copy()


def soil(x, y):
    h = groundgrid()
    H, N = h.shape
    a = clamp((x + 10) / 20, 0.001, 0.998) * (N - 1)
    b = clamp((y + 0.19) / 15.84, 0.001, 0.998) * (H - 1)
    i = int(a)
    j = int(b)
    u0 = a - i
    v = b - j
    return float(
        (1 - v) * (h[j, i] * (1 - u0) + h[j, i + 1] * u0)
        + v * (h[j + 1, i] * (1 - u0) + h[j + 1, i + 1] * u0)
    )


def ground(x, y):
    if y < 0.083:
        return 0
    if abs(x) < 5.1:
        if y < 2.884:
            return -0.007
        if y < 3.192:
            return -0.009
        if y < 3.55:
            return -0.151
        if y < 3.92:
            return -0.291
    if (x - TX) ** 2 + (y - TY) ** 2 < 1.006:
        return G + 0.089
    return soil(x, y)


def pave(o):
    verts = o.data.vertices
    arr = np.empty(len(verts) * 3, "f")
    verts.foreach_get("co", arr)
    a = arr.reshape(-1, 3)
    z = np.array([ground(x, y) for x, y, z in a])
    a[:, 2] += z
    verts.foreach_set("co", a.ravel())
    o.data.update()


def clear(x, y, step=True):
    if (x - FX) ** 2 + (y - FY) ** 2 < 1.431**2:
        return False
    d = (x - TX) ** 2 + (y - TY) ** 2
    if 0.86 < d < 1.24**2:
        return False
    if step and abs(x) < 5.4 and min(abs(y - i) for i in [3.175, 3.536, 3.896]) < 0.12:
        return False
    return y > 0.21 and abs(x) < 8.9 and y < 14.56


def leaves():
    group("37 | Fallen lemons • la corte")
    ls = Leaves()
    petals = Spray()
    for cx, cy, rx, ry, n, size, kind in [
        (1.7, 11.36, 2.54, 2.39, 169, 0.114, 0),
        (0.221, 9.31, 1.816, 1.59, 32, 0.101, 0),
        (2.08, 10.94, 0.998, 0.985, 130, 0.083, 0),
        (0.65, 10.87, 0.582, 0.491, 19, 0.086, 0),
        (-2.17, 7.62, 2.26, 1.88, 38, 0.08, 1),
        (-5.575, 7.59, 2.736, 4.53, 294, 0.073, 1),
        (-1.87, 3.272, 0.884, 0.651, 104, 0.071, 1),
        (1.648, 3.347, 1.36, 1.09, 196, 0.068, 1),
        (3.891, 3.93, 2.047, 1.153, 169, 0.076, 1),
        (-4.777, 2.17, 2.592, 2.21, 164, 0.067, 1),
        (-0.3, 3.28, 2.31, 1.106, 53, 0.077, 1),
        (-3.821, 13.909, 1.773, 0.84, 73, 0.089, 1),
        (1.39, 1.641, 1.237, 1.53, 29, 0.055, 1),
        (-7.219, 11.743, 1.895, 1.94, 136, 0.091, 2),
    ]:
        for j in range(n):
            p = xy(u(-pi, pi), rnd() ** 0.64)
            x = cx + p.x * rx
            y = cy + p.y * ry
            if not clear(x, y, False):
                continue
            if min(abs(y - r) for r in [3.18, 3.54, 3.903]) < 0.044:
                continue
            if y < 1.1 and abs(x) < 0.73:
                continue
            a = u(0, tau)
            L = size * u(0.49, 1.21)
            if (kind == 1 and rnd() < 0.81) or (kind == 0 and rnd() < 0.089):
                m = (
                    pick(
                        [
                            "9d173b",
                            "b42a5d",
                            "dc2969",
                            "f07692",
                            "94213e",
                            "b34947",
                            "db5666",
                            "aa783f",
                            "d1aca3",
                        ]
                    )
                    if kind
                    else "f6f2de"
                )
                ll = L * 0.421
                for i in range(1 if rnd() < 0.8 else 3):
                    petals.blade(
                        (x, y, 0.0022),
                        xy(a + i * 1.492, ll, u(0.0, 0.006)),
                        ll * u(0.189, 0.412),
                        m,
                        u(-0.267, 0.262),
                        u(0.042, 0.191),
                    )
            elif kind == 2 or rnd() < 0.292:
                petals.blade(
                    (x, y, 0.002),
                    xy(a, L * 0.816, u(0.0, 0.007)),
                    L * u(0.067, 0.12),
                    pick(["87602d", "b68136", "725820", "897451", "9e8a51", "70502a"]),
                    u(-0.274, 0.339),
                    u(0.028, 0.119),
                )
            else:
                d = xy(a)
                n = d.cross(Z)
                tex0 = pick([0, 1, 1, 2, 3, 3, 3])
                ls.add((x, y, 0.002), d, L, n, tex0, True)
                if rnd() < 0.741:
                    f = u(0.746, 1.356)
                    ls.params[-1][-4:] = [f * 1.148, f * 0.676, f * 0.381, 1.0]
                elif rnd() < 0.5:
                    ls.params[-1][-4:] = [1.18, 1.08, 0.78, 1.0]
    ob = ls.create("Autumn leaves", M.citrus, 9)
    if ob:
        pave(ob)
    ob = petals.build("Paper flowers • fallen", M.dryleaf, 2)
    if ob:
        pave(ob)
    for i, (x, y, s) in enumerate(
        [
            (0.613, 10.441, 1.06),
            (0.828, 10.359, 1.136),
            (0.867, 9.391, 1.091),
            (-0.473, 10.907, 0.92),
            (2.184, 10.867, 1.086),
            (1.323, 11.521, 0.942),
            (2.576, 9.941, 1.12),
            (1.94, 12.86, 0.993),
        ]
    ):
        z = ground(x, y)
        place(
            "lemon",
            (x, y, z - 0.0019),
            (u(1.11, 1.86), u(-0.36, 0.288), u(0.21, 5.39)),
            s,
            c="mid",
            ground=True,
        )
        r = 0.008 * s
        for j in range(6):
            a = u(0, tau)
            d = xy(a, u(0.021, 0.071))
            ball(
                (x + d.x, y + d.y, ground(x + d.x, y + d.y) + 0.0006),
                (r * 0.85, r * 0.327, r * 0.259),
                M.branch,
                5,
                (0, 0.41, a),
            )


def seams():
    group("38 | Volunteer grasses • seams")
    h = groundgrid()
    H, N = h.shape
    grass = Spray()
    loam = Spray()
    # Sample the recessed joints of the displaced mesh rather than projecting a flat decal.
    low = np.percentile(h, 6.75)
    log("Paving levels", np.percentile(h, [1, 5, 10, 50, 89, 99]))
    for i in range(20650):
        x = u(-8.4, 8.195)
        y = u(3.953, 14.416)
        z = soil(x, y)
        if z > low or not clear(x, y):
            continue
        tree = sqrt((x - TX) ** 2 + (y - TY) ** 2)
        water = sqrt((x - FX) ** 2 + (y - FY) ** 2)
        k = 0.088
        if tree < 2.55:
            k = 0.292
        if tree < 1.7 or water < 2.01 or abs(x) > 5.46 or y > 13.205:
            k = 0.48
        if rnd() < k:
            for j in range(R.randint(4, 12)):
                dx = u(-0.025, 0.025)
                dy = u(-0.026, 0.026)
                a = u(0, tau)
                h0 = u(0.017, 0.076) * (0.751 + 1.13 * k)
                grass.blade(
                    (x + dx, y + dy, soil(x + dx, y + dy) - 0.004),
                    xy(a, u(0.14, 0.88) * h0, h0),
                    u(0.00156, 0.0046),
                    pick(["44622e", "8d873c", "5a6727", "7f6e30", "788c37", "6e8a49"]),
                    u(-1.56, 1.56),
                    -0.226,
                )
        for j in range(R.randint(1, 5)):
            r = u(0.00168, 0.0105)
            a = u(0.0, tau)
            dx = u(-0.04, 0.04)
            dy = u(-0.055, 0.055)
            loam.blade(
                (x + dx, y + dy, soil(x + dx, y + dy) + 0.00258),
                xy(a, r * 1.809, r * 0.213),
                r * 0.734,
                pick(["78503c", "583422", "615c3d", "807755", "9a8973", "a1775d", "5f4634"]),
                u(-0.196, 0.196),
                0.248,
            )
    grass.build("Grasses in the cracks", M.vine, 1)
    loam.build("Gravel", M.dryleaf, 2)


def drifting():
    group("39 | A passing breeze")
    for i, (t, x, y, z, dx, dy, dt, L) in enumerate(
        [
            (7.8, -1.616, 2.819, 3.241, 1.538, 1.736, 3.392, 0.045),
            (8.62, -1.36, 2.79, 2.963, 1.75, 1.85, 3.74, 0.031),
            (13.31, -4.597, 7.839, 2.986, 0.71, 0.814, 3.69, 0.046),
            (15.58, 1.541, 10.575, 2.775, -0.761, -1.19, 1.991, 0.102),
            (29.599, -5.124, 10.693, 3.15, 0.98, 0.83, 3.597, 0.048),
            (33.601, 1.261, 3.11, 3.018, -0.79, 1.596, 3.951, 0.042),
            (34.01, 1.584, 3.112, 3.114, -0.715, 1.166, 4.218, 0.038),
            (34.471, 1.451, 3.167, 2.94, -0.282, 1.711, 4.08, 0.032),
        ]
    ):
        if i == 3:
            ll = Leaves()
            ll.add((-L * 0.5, 0, 0), X, L, -Y, 3, True)
            ob = ll.create("A leaf on the wind", M.citrus, 11)
        else:
            b = Spray()
            b.blade(
                (-L * 0.5, 0, 0),
                X * L,
                L * 0.304,
                pick(["a01649", "c83360", "d83e52", "e091a3"]),
                0.0,
                0.139,
            )
            ob = b.build("A bract on the wind", M.bloom, 2)
        ph = u(0, tau)
        key(ob, "scale", 1 + 30 * (t - 0.04), (0.0001,) * 3)
        key(ob, "scale", 1 + 30 * (t + 0.087), (1.0,) * 3)
        for j in range(93):
            p = j / 92
            f = 1 + 30 * (t + p * dt)
            w = p * dt
            drift = sin(pi * p) ** 0.52
            xx = x + dx * p + 0.21 * cos(w * 4.49 + ph) * drift
            yy = y + dy * p + 0.161 * sin(w * 5.352 + ph) * drift
            zg = soil(x + dx, y + dy) + 0.006
            zz = (
                lerp(z, zg, 0.344 * p * p * (1 - p) + 1.15 * p - 0.15 * p * p)
                + 0.048 * sin(w * 10 + ph) * drift
            )
            key(ob, "location", f, (xx, yy, max(zz, zg)))
            key(
                ob,
                "rotation_euler",
                f,
                (1.266 * sin(w * 7.25 + ph) * drift, 0.977 * cos(w * 4.54) * drift, ph + w * 4.569),
            )
        allkeys(ob)


def build():
    R.seed(39209)
    leaves()
    seams()
    drifting()
    flush()
