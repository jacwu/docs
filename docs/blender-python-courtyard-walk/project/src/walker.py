"""Measured heel strikes tie the camera, footfalls and a sun-cast silhouette together."""

from domestic import *
import garment
from walk import path, position, STEPS, make
from traces import ground, soil
from bisect import bisect_right

T0 = 0.0


def part0(n, show=False):
    root = obj(n, None)
    root.empty_display_size = 0.03
    root.rotation_mode = "QUATERNION"
    for ob in flush():
        if not ob:
            continue
        ob.parent = root
        if not show:
            ob.visible_camera = False
            ob.visible_glossy = False
            ob.visible_transmission = False
            ob.visible_diffuse = False
            ob.visible_volume_scatter = False
    return root


def sneaker(s):
    # foot centred at the ankle, local +Y faces the toes
    rr = [
        (-0.081, 0.009, 0.001, 0.107),
        (-0.076, 0.029, 0.001, 0.116),
        (-0.059, 0.041, 0.001, 0.121),
        (-0.025, 0.048, 0.001, 0.118),
        (0.013, 0.045, 0.0, 0.124),
        (0.051, 0.045, 0.0, 0.129),
        (0.078, 0.049, -0.002, 0.116),
        (0.095, 0.054, -0.003, 0.096),
        (0.128, 0.058, -0.002, 0.079),
        (0.156, 0.055, -0.004, 0.074),
        (0.182, 0.051, -0.009, 0.069),
        (0.194, 0.047, -0.012, 0.065),
        (0.207, 0.039, -0.014, 0.062),
        (0.215, 0.021, -0.015, 0.053),
        (0.218, 0.004, -0.015, 0.044),
    ]

    def bottom(y):
        return (
            0.003
            + 0.012 * (max(0, (y - 0.136) / 0.082) ** 2)
            + 0.0057 * max(0, (-0.052 - y) / 0.029) ** 2
        )

    def loop(ind, dz):
        y, w, dx, h = rr[ind]
        return V((dx * s + w * (1 if dz > 0 else -1), y, bottom(y)))

    n = len(rr)
    for z0, z1, mat, fudge in [
        (0, 0.006, M.brush, 0.001),
        (0.006, 0.008, M.rail, 0.002),
        (0.008, 0.025, M.sole, 0.002),
        (0.022, 0.024, M.backing, 0.0025),
        (0.025, 0.028, M.sole, 0.003),
    ]:
        v = []
        fa = []
        for i in range(n):
            for t in [-1, 1]:
                p = loop(i, t) + X * fudge * t
                for z in [z0, z1]:
                    v.append(p + Z * z)
            if i:
                a = 4 * i
                fa.extend(
                    [
                        (a - 4, a - 3, a + 1, a),
                        (a - 3, a - 1, a + 3, a + 1),
                        (a - 1, a - 2, a + 2, a + 3),
                        (a - 2, a - 4, a, a + 2),
                    ]
                )
        fa.extend([(0, 2, 3, 1), (4 * n - 4, 4 * n - 3, 4 * n - 1, 4 * n - 2)])
        batch(mat, 0.0007).add(v, fa, smooth=True)

    def cover(i, k, off=0):
        y, w, dx, h = rr[i]
        a = k * pi / 18
        z = 0.027 + bottom(y)
        return (dx * s + (w + off) * cos(a), y, z + (h - z + off) * max(0, sin(a)) ** 0.67)

    for i in range(n - 1):
        for k in range(18):
            p = [cover(i, k), cover(i + 1, k), cover(i + 1, k + 1), cover(i, k + 1)]
            batch(M.sole if i >= 9 else M.canvas_shoe, 0).add(p, [(0, 1, 2, 3)], smooth=True)
    for sgn in [-1, 1]:
        for j in range(2):
            vals = []
            for i in range(2, 11):
                vals.append(cover(i, 3 + j if sgn > 0 else 15 - j, 0.0009))
            tube(vals, 0.00122, M.cream, 5)
    for k in [8, 9, 11]:
        tube([cover(k, f, 0.00041) for f in seq(0, 18, 24)], 0.00133, M.sole, 6)
    for j in range(5):
        for ss in [-1, 1]:
            y = 0.048 + 0.018 * j
            z = 0.121 - 0.0103 * j
            p = (ss * 0.026, y, z)
            torus(p, 0.0054, 0.0011, M.steel, 12, 5, (0, ss * 0.39, 0))
            if j < 4:
                bend(
                    [p, (0, y + 0.006, z + 0.007), (-ss * 0.025, y + 0.018, z - 0.0099)],
                    0.00282,
                    M.sole,
                    6,
                    4,
                )
            if j == 1:
                bend(
                    [
                        (0, y + 0.01, z + 0.007),
                        (0.017 * ss, y + 0.046, z + 0.015),
                        (0.044 * ss, y + 0.033, z),
                        (0.031 * ss, y + 0.015, z + 0.005),
                        (0, y + 0.01, z + 0.01),
                    ],
                    0.00281,
                    M.sole,
                    7,
                    5,
                )
                bend(
                    [
                        (0, y + 0.01, z + 0.01),
                        (0.041 * ss, y + 0.011, z),
                        (0.049 * ss, y - 0.004, z - 0.034),
                    ],
                    0.00255,
                    M.sole,
                    7,
                    5,
                )
    ball((0, -0.002, 0.124), (0.046, 0.051, 0.071), M.linen, 14)
    return part0(("Left" if s < 0 else "Right") + " plimsoll", True)


def rodpart(name, rad1, rad2, m):
    lathe(
        O,
        [
            (0, -0.032),
            (rad1 * 0.72, -0.027),
            (rad1, 0.018),
            (rad1 * 1.058, 0.173),
            (rad1 * 0.958, 0.356),
            (rad2, 0.783),
            (rad2 * 0.944, 0.948),
            (rad2 * 0.913, 1.019),
            (0, 1.067),
        ],
        m,
        14,
    )
    return part0(name)


def parts():
    M.canvas_shoe = grain("Plimsolls | canvas", "575732", "938b5f", 188, 0.819, amp=0.00066)
    M.sole = grain("Rubber | cream", "a79678", "d8cfba", 98, 0.758, amp=0.00046)
    shoes = {s: sneaker(s) for s in [-1, 1]}
    legs = {s: garment.build(s) for s in [-1, 1]}
    arms = {
        s: (rodpart("Upper arm", 0.069, 0.049, M.linen), rodpart("Wrist", 0.052, 0.028, M.wood))
        for s in [-1, 1]
    }
    hands = {}
    for s in [-1, 1]:
        ball((0, 0.021, -0.003), (0.04, 0.069, 0.043), M.door, 12)
        for j in range(4):
            ball(
                (0.02 - s * 0.012 * j, 0.065, -0.009 * j),
                (0.016, 0.053, 0.012),
                M.door,
                10,
                (0.38, 0.065, 0.06 * s),
            )
        hands[s] = part0("Hand")
    # Upper body and neck in a loose summer shirt
    v = []
    fa = []
    N = 32
    for i, (z, xr, yr, reach) in enumerate(
        [
            (-0.134, 0.148, 0.081, 0.0),
            (-0.079, 0.18, 0.113, 0.0),
            (0.016, 0.177, 0.112, 0.0),
            (0.068, 0.186, 0.123, 0.005),
            (0.138, 0.164, 0.115, 0.008),
            (0.284, 0.159, 0.115, 0.013),
            (0.371, 0.181, 0.126, 0.026),
            (0.446, 0.214, 0.109, 0.031),
            (0.461, 0.219, 0.104, 0.034),
            (0.489, 0.193, 0.099, 0.038),
            (0.524, 0.089, 0.083, 0.039),
            (0.532, 0.065, 0.079, 0.041),
        ]
    ):
        for j in range(N):
            a = j * tau / N
            v.append((xr * cos(a), yr * sin(a) + reach, z + 0.005 * cos(a * 7.1 + i * 0.91)))
            if i:
                k = (j + 1) % N
                fa.append((N * (i - 1) + j, N * (i - 1) + k, N * i + k, N * i + j))
    batch(M.linen).add(v, fa, smooth=True)
    rod((0, 0.025, 0.478), (0, 0.069, 0.611), 0.065, M.door, 14)
    torso = part0("Shirt")
    ball((0.0, 0.007, 0.0), (0.089, 0.106, 0.119), M.dark, 18)
    ball((0.0, 0.051, -0.044), (0.069, 0.062, 0.083), M.wood, 16)
    for s in [-1, 1]:
        ball((0.087 * s, 0.004, -0.026), (0.014, 0.022, 0.033), M.door, 12)
    ball((0, 0.106, -0.027), (0.014, 0.017, 0.019), M.door, 10)
    for j in range(23):
        a = tau * j / 23
        ball(
            (0.074 * cos(a), 0.083 * sin(a), u(0.041, 0.071)), (0.021, 0.024, u(0.027, 0.049)), M.dark, 8
        )
    head = part0("Profile")
    box((-0.058, -0.006, 0), (0.155, 0.012, 0.079), M.dark, 0.004)
    phone = part0("Handset")
    return shoes, legs, arms, hands, torso, head, phone


def bearing(t):
    a = V(path(t - 0.33))
    b = V(path(t + 0.33))
    d = b - a
    speed = clamp(d.length / 0.649)
    camang = rad(position(t)[1][0])
    walk = atan2(d[0], d[1]) if d.length > 0.002 else camang
    q = smth((speed - 0.214) / 0.366)
    if 26.18 < t < 32.24:
        q *= 0.04
    if 18.25 < t < 25.06:
        q *= 0.31
    if t < 3.44:
        q *= 0.5
    return camang + atan2(sin(walk - camang), cos(walk - camang)) * q


def porch_hold(t):
    # Ease the phone to the right of the face for the last three steps.
    return smth((t - 36.02) / 1.27) * smth((40.42 - t) / 1.26)


def planted(i):
    t = STEPS[i]
    a = bearing(t)
    sg = 1 if i % 2 == 0 else -1
    f = V((sin(a), cos(a), 0))
    r = f.cross(Z)
    cx, cy = path(t)
    speed = (V(path(t + 0.217)) - V(path(t - 0.217))).length / 0.434
    lead = 0.265 * speed - 0.213 + 0.073 * exp(-(((t - 16.93) * 1.66) ** 2))
    pos = V((cx, cy, 0)) + r * sg * 0.109 + f * lead
    hold = porch_hold(t)
    if hold:
        pos -= (r * 0.337 + f * 0.069) * hold
    # Heel placements on the individual projecting stair nosings
    if i in [15, 16, 55, 56, 57]:
        pos.y = {15: 3.278, 16: 3.625, 55: 3.794, 56: 3.411, 57: 3.02}[i]
    pos.z = ground(pos.x, pos.y)
    if abs(pos.x) < 0.64 and 0.182 < pos.y < 0.864:
        pos.z = 0.026
    if -0.625 < pos.y < 0.128:
        pos.z = 0.051
    return t, pos, a + sg * 0.092


def foot_at(s, t, planted):
    steps = planted[s]
    times = [p[0] for p in steps]
    i = bisect_right(times, t) - 1
    if i < 0:
        return steps[0][1], steps[0][2], 0.0
    if i == len(steps) - 1:
        return steps[-1][1], steps[-1][2], 0
    ta, A, angA = steps[i]
    tb, B, angB = steps[i + 1]
    x = (t - ta) / (tb - ta)
    phase = clamp((x - 0.527) / 0.473)
    mv = smth(phase)
    P = A.lerp(B, mv)
    step = clamp((B - A).length / 1.034, 0.16, 1.05)
    # Plant through the heel, roll about the toe, flex the knee and lift.
    tilt = (
        0.116 * (1 - smth(x / 0.097))
        - 0.427 * exp(-(((x - 0.683) / 0.105) ** 2))
        + 0.121 * smth((x - 0.848) / 0.152)
    )
    amp = tilt * step
    P.z += 0.205 * max(0, -amp) + 0.079 * max(0, amp) + 0.036 * step * sin(phase * pi)
    P.z += abs(A.z - B.z) * 0.72 * sin(phase * pi)
    heading = angA + mv * atan2(sin(angB - angA), cos(angB - angA))
    return P, heading, amp


def build():
    R.seed(170327)
    group("40 | A walk • silhouette")
    shoes, legs, arms, hands, torso, head, phone = parts()
    plants = {
        s: [planted(i) for i in range(len(STEPS)) if (1 if i % 2 == 0 else -1) == s] for s in [-1, 1]
    }
    quat = {}

    def move(ob, pos, q, scale=None):
        if ob in quat and q.dot(quat[ob]) < 0:
            q.negate()
        quat[ob] = q.copy()
        key(ob, "location", fr, pos)
        key(ob, "rotation_quaternion", fr, q)
        if scale:
            key(ob, "scale", fr, scale)

    def bone(ob, p, q, rightaxis=None):
        d = q - p
        move(
            ob,
            p,
            d.to_track_quat("Z", "Y") if rightaxis is None else garment.axis(d, rightaxis),
            (1.0, 1.0, d.length),
        )

    for fr in range(1, 1384, 2):
        t = (fr - 1) / 30
        P, (yaw, pit, roll), focus, ev = position(t)
        P = V(P)
        h = bearing(t)
        a = rad(yaw)
        b = rad(pit)
        forward = V((sin(h), cos(h), 0))
        right = forward.cross(Z)
        R0 = Quaternion(Z, -h)
        sight = V((sin(a), cos(a), 0))
        lateral = sight.cross(Z)
        n = bisect_right(STEPS, t) - 1
        phase = n + (t - STEPS[n]) / (STEPS[n + 1] - STEPS[n]) if 0 <= n < len(STEPS) - 1 else 0
        speed = clamp((V(path(t + 0.14)) - V(path(t - 0.14))).length / 0.301)
        swing = cos(pi * phase - 0.13) * speed
        center = (
            P
            - sight * (0.224 - 0.102 * exp(-(((t - 16.93) * 1.55) ** 2)))
            - Z * (0.623 + 0.015 * sin(pi * phase))
        )
        center -= lateral * 0.034
        hold = porch_hold(t)
        if hold:
            center += hold * (Z * 0.083 - lateral * (0.337 + 0.0057 * sin(3.0 * t)) - sight * 0.069)
        move(torso, center, R0 @ Quaternion(Z, swing * 0.082))
        move(head, center + Z * 0.634 + forward * 0.065, Quaternion(Z, -a) @ Quaternion(X, b * 0.328))
        move(phone, P, Quaternion(Z, -a) @ Quaternion(X, b))
        for s in [-1, 1]:
            base, ang, tilt = foot_at(s, t, plants)
            q = Quaternion(Z, -ang) @ Quaternion(X, tilt)
            if t < 2.9:
                base = V((-0.36 + s * 0.104, -4.487, 0))
                q = Quaternion(Z, -s * 0.121)
            move(shoes[s], base, q)
            ankle = base + q @ (Z * 0.114)
            lean = exp(-(((t - 16.894) / 1.422) ** 4))
            hip = center + right * s * 0.095 - forward * (0.128 * lean) + Z * (0.078 * lean)
            if hold:
                hip -= Z * (0.066 * hold)
            diff = hip - ankle
            knee = ankle.lerp(hip, 0.496)
            K = diff.cross(right).normalized()
            if K.dot(forward) < 0:
                K = -K
            knee += K * sqrt(max(0.0009, (0.452 - 0.0335 * lean) ** 2 - 0.248 * diff.length**2))
            bone(legs[s][0], ankle, knee, right)
            bone(legs[s][1], knee, hip, right)
            shoulder = center + right * (s * 0.196) + Z * 0.439 + forward * (0.031 - swing * s * 0.028)
            if s == 1:
                wrist = P + lateral * 0.016 - sight * 0.034 - Z * 0.022
                elbow = shoulder + right * 0.089 + forward * 0.211 - Z * 0.184
                if hold:
                    # Solve the two-bone chain to the handset, keeping the elbow outside
                    # the forearm and the wrist close to the right edge of the phone.
                    upper = 0.302
                    lower = 0.261
                    D = wrist - shoulder
                    L = max(D.length, 0.00001)
                    axis = D / L
                    along = (L * L + upper * upper - lower * lower) / (2.0 * L)
                    spread = sqrt(max(0.0, upper * upper - along * along))
                    pole = right + forward * (0.136 + 0.029 * swing) - Z * (0.32 + 0.036 * swing)
                    normal = (pole - axis * pole.dot(axis)).normalized()
                    target = shoulder + axis * along + normal * spread
                    elbow = elbow.lerp(target, hold)
                handQ = Quaternion(Z, -a) @ Quaternion(X, b + 0.336)
            else:
                elbow = (
                    shoulder
                    - right * 0.044
                    + forward * (swing * 0.161 - 0.019)
                    - Z * (0.28 - 0.031 * abs(swing))
                )
                wrist = (
                    elbow
                    + forward * (swing * 0.109 + 0.121)
                    + right * 0.021
                    - Z * (0.241 - 0.049 * swing)
                )
                handQ = R0 @ Quaternion(X, -1.21 + swing * 0.29)
            bone(arms[s][0], shoulder, elbow)
            bone(arms[s][1], elbow, wrist)
            move(hands[s], wrist, handQ)
    for ob in quat:
        allkeys(ob)
    log("Walker", len(quat), "articulated transforms")
