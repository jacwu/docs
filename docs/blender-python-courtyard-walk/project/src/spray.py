"""Parametric ballistic drops. Mesh cache cycles every 60 frames. The fluid material
covers the intact core of each stream, regular droplets separate at its edges."""

from shade import *


def splashing(m):
    rng = np.random.default_rng(41708)
    # Columns: starting XYZ, velocity, period(frames), age offset(frames), radius, life(s).
    drops = []

    def add(p, v, period, life, r):
        drops.append([*p, *v, period, rng.uniform(0, period), r, life])

    U = rng.uniform
    for j in range(4):
        a = j * pi / 2 + 0.33
        # Low droplets which ricochet off the basin water
        for k in range(61):
            b = U(0, tau)
            p = xy(a, U(0.786, 0.862), 0.414) + xy(b, U(0.007, 0.053))
            v = xy(b, U(0.139, 0.552), U(0.419, 1.126))
            add(p, v, rng.choice([10, 12, 15]), v.z / 4.905, U(0.0018, 0.0057))
        # drips that break away from the flow in mid-air
        for k in range(20):
            p = xy(a, 0.532, 1.136) + xy(a + pi / 2, U(-0.014, 0.014))
            v = xy(a + U(-0.20, 0.20), U(0.795, 1.191), U(-1.263, -0.927))
            add(
                p,
                v,
                rng.choice([12, 15, 20]),
                (v.z + sqrt(v.z**2 + 19.62 * (p.z - 0.418))) / 9.81,
                U(0.00145, 0.0057),
            )
    for j in range(6):
        a = tau * j / 6 + 0.19
        for k in range(8):
            p = xy(a, 0.128, 1.774) + xy(a + pi * 0.5, U(-0.013, 0.013))
            v = xy(a + U(-0.106, 0.106), U(0.667, 0.789), U(-0.17, 0.17))
            add(
                p,
                v,
                rng.choice([15, 20, 30]),
                (v.z + sqrt(v.z**2 + 19.62 * (p.z - 1.185))) / 9.81,
                U(0.00127, 0.0041),
            )
        for k in range(22):
            p = xy(a + U(-0.109, 0.109), U(0.311, 0.364), 1.19)
            v = xy(U(0, tau), U(0.13, 0.31), U(0.32, 0.762))
            add(p, v, rng.choice([10, 12, 15]), v.z / 4.905, U(0.0016, 0.0039))
    # Lightly faceted droplets, small enough for a two-pixel glint
    pp = np.array(drops, "f")
    n = len(pp)
    points = np.array(
        [tuple(xy(j * tau / 6, 0.934, (j % 2 - 0.5) * 0.386)) for j in range(6)]
        + [(0, 0, 1.09), (0, 0, -0.99)],
        "f",
    )
    polys = np.array(
        [[i, (i + 1) % 6, 6] for i in range(6)] + [[(i + 1) % 6, i, 7] for i in range(6)], "i"
    )
    ff = (np.arange(n, dtype="i")[:, None, None] * 8 + polys).reshape(-1, 3)

    def at(frame):
        dt = (frame + pp[:, 7]) % pp[:, 6] / 30.0
        life = pp[:, 9]
        # The drop shrinks to invisibility before resetting.
        size = pp[:, 8] * np.clip(np.minimum(life - dt, dt) * 38.0, 0.00007, 1)
        t = np.minimum(dt, life)
        center = pp[:, :3] + pp[:, 3:6] * t[:, None]
        center[:, 2] -= 4.905 * t * t
        stretch = np.column_stack([size, size, size * (1 + np.abs(pp[:, 5] - t * 9.81) * 0.537)])
        verts = center[:, None, :] + points[None, :, :] * stretch[:, None, :]
        return np.array(verts, "f").reshape(-1, 3)

    o = mesh("Ballistic spray • two seconds", at(0), ff, m, None, True)
    o.shape_key_add(name="00 • water")
    data = o.data.shape_keys
    data.use_relative = False
    for i in range(1, 61):
        k = o.shape_key_add(name="Splash %02d" % i, from_mix=False)
        k.interpolation = "KEY_LINEAR"
        k.data.foreach_set("co", at(i).ravel())
    # Absolute key time is 10 units per sample, driven by a linear looping F curve.
    key(data, "eval_time", 1, 0.0)
    key(data, "eval_time", 61, 600.0)
    allkeys(data)
    for layer in data.animation_data.action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for fc in bag.fcurves:
                    fc.modifiers.new("CYCLES")
    # tiny elliptical areas of pale bubbles, disappearing into the dark water
    froth, t, p, out = basic("Foam and spray", "9cbab0", 0.21, 0, 0.39)
    p.inputs["Transmission Weight"].default_value = 0.38
    p.inputs["IOR"].default_value = 1.333
    for j in range(4):
        a = pi / 2 * j + 0.33
        for k in range(75):
            q = xy(a, U(0.794, 0.851), 0.416) + xy(U(0, tau), U(0.001, 0.091))
            r = U(0.0019, 0.00689)
            ball(q, (r, r, 0.46 * r), froth, 6)


def jetdetail(m):
    # Modulate the radius of each stream with travelling waves. Two spatial
    # harmonics move at slightly different speeds along the parabolic splines.
    spline = []
    for i in range(4):
        a = i * pi * 0.5 + 0.33
        for k in range(3):
            samples = np.linspace(0, 1, 47)

            def lower(t):
                h = 1.179 + 0.008 * t - 0.78 * t * t
                return xy(a, 0.486 + t * (0.379 - 0.034 * k), h) + xy(
                    a + pi / 2, 0.008 * (k - 1) + 0.002 * sin(19 * t + k)
                )

            spline.append(
                (
                    [lower(t) for t in samples],
                    np.array([0.0194, 0.0092, 0.0077])[k] / (1.0 + 1.322 * samples),
                    a + k * 1.83,
                    1.31,
                )
            )
    for i in range(6):
        a = i * tau / 6 + 0.193
        spline.append(
            (
                [
                    xy(a, 0.026 + 0.34 * f, 1.698 + 0.581 * f - f * f * 1.14)
                    for f in np.linspace(0, 1.0, 45)
                ],
                0.0113 / (1 + np.linspace(0.0, 0.88, 45)),
                i * 1.123,
                1.196,
            )
        )
    verts = []
    ff = []
    offset = 0
    para = []
    for points, r, ph, speed in spline:
        count = len(points)
        for j, x in enumerate(points):
            t = j / (count - 1)
            dir = (points[min(j + 1, count - 1)] - points[max(0, j - 1)]).normalized()
            e = dir.cross(Y if abs(dir.y) < 0.9 else X).normalized()
            g = dir.cross(e)
            for k in range(8):
                a = k * pi / 4
                unit = e * cos(a) + g * sin(a)
                verts.append(x + unit * r[j])
                para.append((*(unit * r[j]), *e, *g, t, ph, a, speed))
                if j:
                    va = offset + j * 8 + k
                    vb = offset + j * 8 + (k + 1) % 8
                    ff.append((va - 8, vb - 8, vb, va))
        offset += count * 8
    v = np.array(verts, "f")
    ff = np.array(ff, "i")
    par = np.array(para, "f")
    o = mesh("A stream changes as it falls", v, ff, m, None, True)
    basis = o.shape_key_add(name="Even")
    for mode, speed, amp, freq in [(0, 4.16, 0.148, 33), (1, 2.67, 0.107, 15), (2, 7.4, 0.112, 52)]:
        t = par[:, 9]
        a = par[:, 10]
        angle = par[:, 11]
        for sign in (0, 1):
            ph = freq * t * (1 + 0.228 * t) + a * 3.471 + sign * pi / 2
            disp = par[:, :3] * (amp * np.cos(ph + angle * mode) * (0.51 + t))[:, None]
            disp += (
                par[:, 3:6] * (0.00136 * np.sin(ph) * t)[:, None]
                + par[:, 6:9] * (0.00161 * np.cos(ph) * t)[:, None]
            )
            K = o.shape_key_add(name="Travelling wave " + str(mode) + " • " + str(sign), from_mix=False)
            K.slider_min = -1.0
            K.data.foreach_set("co", (v + disp).astype("f").ravel())
            for f in range(0, 1383, 1):
                key(K, "value", f, cos(f / 30 * tau * speed * par[mode * 407, 12] + sign * pi / 2))
    allkeys(o.data.shape_keys)


def build(m):
    jetdetail(m)
    splashing(m)
