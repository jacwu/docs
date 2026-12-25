"""The close portion of the walk: chambray, turned hems and seam topology."""

from shade import *
from walk import make


def textiles():
    def cotton(name, c1, c2):
        m, t, p, o = basic(name, c1, 0.783, 0, 0.254)
        co = node(t, "ShaderNodeTexCoord").outputs["Generated"]
        v = vec(t, "MULTIPLY", co, (1.0, 1.0, 2.2))
        c = ramp(t, noise(t, v, 4.2, 6, 0.603, 0.38), [(0.19, c1), (0.82, c2)])
        lint = noise(t, v, 143, 3, 0.67, 0.12)
        fibers = ramp(t, lint, [(0.2, 0.562), (0.762, 1.38)])
        put(t, p.inputs["Base Color"], multiply(t, c, fibers))
        put(
            t,
            p.inputs["Normal"],
            node(t, "ShaderNodeBump", {"Height": lint, "Strength": 0.343, "Distance": 0.000426}).outputs[
                0
            ],
        )
        p.inputs["Sheen Weight"].default_value = 0.062
        p.inputs["Sheen Roughness"].default_value = 0.578
        layout(t)
        return m

    M.selvage = cotton("Blue cotton • inside", "505761", "747e8b")
    M.chambray = cotton("Sun faded twill", "1e2330", "3b4558")
    M.seam = simple("Double stitching", "957256", 0.73)
    M.sock = cotton("Marled cotton", "63605b", "9c988d")


def piece(s, thigh=False):
    label = "L" if s == -1 else "R"
    N = 52
    root = obj(("Thigh" if thigh else "Trouser") + " • " + label, None)
    root.empty_display_size = 0.025
    root.rotation_mode = "QUATERNION"

    def children():
        for ob in flush():
            ob.parent = root

    def draw(name, n, k, fn, m):
        v = []
        f = []
        uv = []
        for i in range(k + 1):
            for j in range(n):
                v.append(fn(j / n * tau, i / k))
                if i:
                    a = i * n + j
                    b = i * n + (j + 1) % n
                    f.append((a - n, b - n, b, a))
                    uv.extend(
                        [
                            (j / n, (i - 1) / k),
                            ((j + 1) / n, (i - 1) / k),
                            ((j + 1) / n, i / k),
                            (j / n, i / k),
                        ]
                    )
        ob = mesh(name, v, f, m, uv, True)
        ob.parent = root
        return ob

    if not thigh:

        def hosiery(a, q):
            r = 0.0445 + 0.006 * q + 0.00116 * cos(21 * a)
            return r * cos(a), r * sin(a), -0.071 + 0.304 * q

        draw("Sock • " + label, 64, 9, hosiery, M.sock)
    radius = (
        make(
            [
                (-0.159, 0.024),
                (-0.097, 0.063),
                (-0.016, 0.084),
                (0.127, 0.086),
                (0.26, 0.091),
                (0.65, 0.104),
                (0.81, 0.105),
                (1.02, 0.092),
            ]
        )
        if thigh
        else make(
            [
                (0.0, 0.073),
                (0.113, 0.074),
                (0.211, 0.067),
                (0.365, 0.079),
                (0.527, 0.082),
                (0.731, 0.081),
                (0.94, 0.085),
                (1.02, 0.081),
                (1.108, 0.05),
                (1.146, 0.001),
            ]
        )
    )

    def spot(a, v, add=0.0):
        t = v + 0.023 * sin(a * 2.02 + 1.62 * s) + 0.009 * sin(4 * a + 5.7 * v)
        z = v + 0.021 * sin(a + s) * exp(-v * 2.43) + 0.0082 * sin(3 * a - s)
        front = max(0, sin(a))
        back = max(0, -sin(a))
        if thigh:
            creases = (
                0.009 * exp(-(((v - 0.12) / 0.22) ** 2)) * sin(t * 43.0 + sin(a * 2.0) * 2.48 + s * 1.23)
            )
            creases += (
                0.0048 * sin(t * 26.0 + 1.67 * sin(a * 3.3 + s) + s) * exp(-(((v - 0.16) / 0.47) ** 2))
            )
        else:
            creases = (
                0.0139 * exp(-(((v - 0.232) / 0.158) ** 2)) * sin(45 * t + sin(a + s) * 3.64 + 0.68 * s)
            )
            creases += (
                0.0074 * exp(-(((v - 0.314) / 0.288) ** 2)) * sin(31 * t - 2.346 * cos(a * 2.0 + s))
            )
            creases += (
                0.0091
                * exp(-(((v - 0.872) / 0.282) ** 2))
                * sin(34.0 * t + cos(a * 0.982 + s) * 2.43 + s)
                * (1.0 - 0.64 * front)
            )
        creases += (
            0.0027 * sin(4 * a + 4.1 * v + 0.48 * s)
            + 0.00286 * sin(5 * a - 7.74 * v + 2.05 * s)
            + 0.00153 * sin(8 * a + v * 16.0)
        )
        r = radius(v)[0] + add + creases
        r += 0.00417 * sin(2 * a + v * 4.12)
        return V(
            (
                r * cos(a),
                r * (1.084 if thigh else 1.0) * sin(a) + (0 if thigh else -0.008 * back + 0.009 * front),
                z,
            )
        )

    start, end = (-0.152, 1.001) if thigh else (0.049, 1.144)
    draw(
        ("Knee • " if thigh else "Leg • ") + label,
        N,
        88,
        lambda a, q: spot(a, start + (end - start) * q),
        M.chambray,
    )
    line = 0.0 if s == 1 else pi
    tube([spot(line, v, 0.0006) for v in seq(start, end, 86)], 0.0018, M.chambray, 7)
    for step in (-1, 1):
        tube([spot(line + step * 0.026, v, 0.00113) for v in seq(start, end, 86)], 0.00044, M.seam, 5)
    if not thigh:

        def cuff(a, q):
            return spot(a, 0.041 + q * 0.08, 0.0041 + 0.00182 * sin(q * pi))

        draw("Turn up • " + label, N, 16, cuff, M.selvage)
        for q in [0.0, 0.997]:
            tube([cuff(a, q) for a in seq(0, tau, 59)], 0.0028, M.selvage, 7)
        for q in [0.167, 0.216]:
            tube([cuff(a, q) for a in seq(0, tau, 59)], 0.00056, M.seam, 5)
    children()
    return root


def build(s):
    if not hasattr(M, "chambray"):
        textiles()
    return piece(s), piece(s, True)


def axis(d, right):
    z = d.normalized()
    y = z.cross(right).normalized()
    x = y.cross(z)
    return Matrix((x, y, z)).transposed().to_quaternion()
