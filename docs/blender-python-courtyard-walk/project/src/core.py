# Geometry, metre coordinates, Z up, garden faces +Y
import bpy, sys, os, json, time, math, random, gc, bisect, argparse
import numpy as np
from math import sin, cos, sqrt, pi, tau, atan2, acos, radians as rad, degrees as deg, exp, floor, ceil
from pathlib import Path
from mathutils import Vector as V, Euler, Quaternion, Matrix
from collections import defaultdict
from functools import lru_cache

ROOT = Path(__file__).resolve().parent.parent
AS = ROOT / "assets"
CACHE = ROOT / "cache"
t0 = time.monotonic()
scene = bpy.context.scene


def log(*a):
    print("LIMONAIA %.2f" % (time.monotonic() - t0), *a, flush=True)


def args():
    p = argparse.ArgumentParser()
    p.add_argument("--quality", type=int, default=1)
    p.add_argument("--samples", type=int, default=6)
    p.add_argument("--w", type=int, default=768)
    p.add_argument("--times", default="")
    p.add_argument("--range", default="")
    p.add_argument("--parts", default="all")
    p.add_argument("--label", default="v0")
    p.add_argument("--save", default="")
    p.add_argument("--look", default="")
    p.add_argument("--exr", action="store_true")
    p.add_argument("--blur", type=float, default=0)
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--cpu", action="store_true")
    p.add_argument("--skip", action="store_true")
    p.add_argument("--no-cache", action="store_true")
    p.add_argument("--test", action="store_true")
    p.add_argument(
        "--device", default="AUTO", choices=("AUTO", "METAL", "OPTIX", "CUDA", "HIP", "ONEAPI", "CPU")
    )
    p.add_argument("--adaptive", type=float, default=0.0)
    p.add_argument("--bounces", type=int, default=4)
    p.add_argument("--view", default="AgX")
    p.add_argument("--expo", type=float, default=0)
    return p.parse_args(sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else [])


opt = args()
Q = opt.quality


def part(p):
    return opt.parts == "all" or p in opt.parts.split(",")


def clamp(a, b=0, c=1):
    return min(c, max(b, a))


def smth(a):
    a = clamp(a)
    return a * a * (3 - 2 * a)


def lerp(a, b, t):
    return a + (b - a) * t


def xyz(a):
    return V((cos(a), sin(a), 0))


def vlerp(a, b, u):
    return V(a).lerp(V(b), u)


def xy(a, r=1, z=0):
    return V((r * cos(a), r * sin(a), z))


X = V((1, 0, 0))
Y = V((0, 1, 0))
Z = V((0, 0, 1))
O = V((0, 0, 0))


def rot(x=0, y=0, z=0):
    return Euler((x, y, z), "XYZ").to_matrix()


def rotate(r):
    if r is None:
        return Matrix.Identity(3)
    if isinstance(r, Matrix):
        return r
    if isinstance(r, Quaternion):
        return r.to_matrix()
    if isinstance(r, (float, int)):
        return rot(z=r)
    return Euler(r, "XYZ").to_matrix()


def seq(start, end, n):
    return [lerp(start, end, i / n) for i in range(n + 1)]


R = random.Random(901)
u = R.uniform
rnd = R.random
pick = R.choice


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    global scene
    scene = bpy.context.scene


def clean():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    for c in list(bpy.data.collections):
        bpy.data.collections.remove(c)
    for m in list(bpy.data.materials):
        bpy.data.materials.remove(m)
    for m in list(bpy.data.meshes):
        bpy.data.meshes.remove(m)
    scene.unit_settings.system = "METRIC"


def col(name):
    co = bpy.data.collections.get(name)
    if not co:
        co = bpy.data.collections.new(name)
        scene.collection.children.link(co)
    return co


groupname = "House"
F = Matrix.Identity(3)
T = O
st = []


def group(name):
    global groupname
    if groupname != name:
        flush()
        groupname = name


def link(obj, collection=None):
    col(collection or groupname).objects.link(obj)
    return obj


def frame(p, r=None):
    global T, F
    st.append((T, F))
    T = T + F @ V(p)
    F = F @ rotate(r)


def unframe():
    global T, F
    T, F = st.pop()


class Local:
    def __init__(self, p, r=None):
        self.p = p
        self.r = r

    def __enter__(self):
        frame(self.p, self.r)

    def __exit__(self, *a):
        unframe()


def obj(n, data, loc=O, r=None, scale=1, collection=None):
    o = bpy.data.objects.new(n, data)
    o.location = T + F @ V(loc)
    o.rotation_euler = (F @ rotate(r)).to_euler()
    o.scale = (scale,) * 3 if isinstance(scale, (float, int)) else scale
    return link(o, collection)


def bevel(o, w, segs=2):
    if w and w > 0:
        b = o.modifiers.new("Eroded corners", "BEVEL")
        b.width = w
        b.segments = max(segs, 6 if w >= 0.021 else 4 if w >= 0.0094 else 2)
        b.limit_method = "ANGLE"
        b.angle_limit = 0.48
        b.use_clamp_overlap = False
        b.harden_normals = True
        b.affect = "EDGES"
        # Faces retain their flat architectural normals.
        if w > 0.0009:
            a = o.modifiers.new("Weighted faces", "WEIGHTED_NORMAL")
            a.keep_sharp = True
    return o


def make_mesh(n, verts, faces, m=None, uv=None, smooth=False, mi=None, colors=None):
    d = bpy.data.meshes.new(n)
    if isinstance(verts, np.ndarray) and isinstance(faces, np.ndarray) and faces.ndim == 2:
        d.vertices.add(len(verts))
        d.vertices.foreach_set("co", np.ascontiguousarray(verts, dtype="f").ravel())
        d.loops.add(faces.size)
        d.loops.foreach_set("vertex_index", np.ascontiguousarray(faces, dtype=np.int32).ravel())
        d.polygons.add(len(faces))
        d.polygons.foreach_set("loop_start", np.arange(len(faces), dtype=np.int32) * faces.shape[1])
        d.update(calc_edges=True)
    else:
        d.from_pydata(verts, [], faces)
    mats = m if isinstance(m, (list, tuple)) else ([m] if m else [])
    for mat in mats:
        d.materials.append(mat)
    if smooth is True:
        d.polygons.foreach_set("use_smooth", np.ones(len(faces), dtype=bool))
    elif not isinstance(smooth, bool):
        d.polygons.foreach_set("use_smooth", np.ascontiguousarray(smooth, dtype=bool))
    if mi is not None:
        d.polygons.foreach_set("material_index", np.ascontiguousarray(mi, dtype=np.int32))
    if uv is not None and len(uv):
        layer = d.uv_layers.new(name="Survey")
        layer.data.foreach_set("uv", np.ascontiguousarray(uv, dtype="f").ravel())
    if colors is not None:
        attr = d.color_attributes.new(name="Tint", type="FLOAT_COLOR", domain="POINT")
        attr.data.foreach_set("color", np.ascontiguousarray(colors, dtype="f").ravel())
    d.update()
    return d


def mesh(n, verts, faces, m, uv=None, smooth=False, b=0, loc=O, r=None, scale=1, mi=None, colors=None):
    d = make_mesh(n, verts, faces, m, uv, smooth, mi, colors)
    return bevel(obj(n, d, loc, r, scale), b)


class Batch:
    def __init__(self, m, b, n):
        self.v = []
        self.f = []
        self.uv = []
        self.smooth = []
        self.mat = m
        self.b = b
        self.n = n

    def add(self, vertices, faces, uv=None, smooth=False, axes=None, offset=(0, 0), mode="world"):
        idx = len(self.v)
        verts = [T + F @ V(a) for a in vertices]
        self.v.extend(verts)
        self.f.extend([tuple(idx + i for i in a) for a in faces])
        if isinstance(smooth, bool):
            self.smooth.extend([smooth] * len(faces))
        else:
            self.smooth.extend(smooth)
        if uv is not None:
            self.uv.extend(uv)
            return
        if mode == "local":
            verts = vertices
        for j, fc in enumerate(faces):
            if axes is not None:
                a, b = axes[j] if isinstance(axes, list) else axes
            else:
                A = V(verts[fc[0]])
                N = (V(verts[fc[1]]) - A).cross(V(verts[fc[-1]]) - A)
                ax = max(range(3), key=lambda i: abs(N[i]))
                a, b = ((1, 2), (0, 2), (0, 1))[ax]
            self.uv.extend([(verts[k][a] + offset[0], verts[k][b] + offset[1]) for k in fc])

    def build(self):
        if len(self.f):
            return mesh(self.n, self.v, self.f, self.mat, self.uv, self.smooth, self.b)


batches = {}


def batch(m, b=0, n=None):
    key = (m, b, n)
    if key not in batches:
        batches[key] = Batch(m, b, n or m.name)
    return batches[key]


def flush():
    global T, F
    t, f = T, F
    T, F = O, Matrix.Identity(3)
    obs = [batch.build() for batch in batches.values()]
    batches.clear()
    T, F = t, f
    return obs


BOX = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
UNIT = [
    (-1, -1, -1),
    (1, -1, -1),
    (1, 1, -1),
    (-1, 1, -1),
    (-1, -1, 1),
    (1, -1, 1),
    (1, 1, 1),
    (-1, 1, 1),
]


def box(p, s, m, b=0, r=None, grain=None, n=None, uvshift=None):
    sx, sy, sz = (0.5 * k for k in s)
    P = V(p)
    verts = [V((sx * i, sy * j, sz * k)) for i, j, k in UNIT]
    uv = None
    if grain is not None:
        if grain == "long":
            grain = s.index(max(s))
        # Align material x to designated grain direction.
        dx, dy = uvshift if uvshift else (u(0.0, 2.5), u(0, 2.5))
        uv = []
        for face, (a, c) in zip(BOX, ((0, 1), (0, 1), (0, 2), (1, 2), (0, 2), (1, 2))):
            if c == grain:
                a, c = c, a
            uv.extend([(verts[h][a] + dx, verts[h][c] + dy) for h in face])
    if r is None:
        verts = [P + x for x in verts]
    else:
        M = rotate(r)
        verts = [P + M @ x for x in verts]
    batch(m, min(b, min(s) * 0.44), n).add(verts, BOX, uv)


def block(p1, p2, m, b=0, **kw):
    box(
        tuple((a + c) * 0.5 for a, c in zip(p1, p2)),
        tuple(abs(a - c) for a, c in zip(p1, p2)),
        m,
        b,
        **kw,
    )


def plank(a, b, w, h, m, bv=0.002, twist=0):
    a, b = V(a), V(b)
    d = b - a
    M = d.to_track_quat("X", "Z").to_matrix() @ rot(twist)
    box((a + b) * 0.5, (d.length, w, h), m, bv, M, 0)


def patch(verts, m, b=0, uv=None, rev=False, n=None):
    face = list(range(len(verts)))
    if rev:
        face.reverse()
    batch(m, b, n).add(verts, [face], uv=uv)


def profile(pts, d1, d2, m, b=0, axis=1, n=None):
    # extrude outline in XZ, YZ, or XY plane
    verts = []
    for d in (d1, d2):
        for i, j in pts:
            P = [i, j]
            P.insert(axis, d)
            verts.append(P)
    N = len(pts)
    f = [tuple(range(N)), tuple(range(2 * N - 1, N - 1, -1))]
    for i in range(N):
        j = (i + 1) % N
        f.append((i, i + N, j + N, j))
    area = sum(pts[j - 1][0] * pts[j][1] - pts[j][0] * pts[j - 1][1] for j in range(N))
    if (area < 0) ^ (axis != 1) ^ (d2 < d1):
        f = [tuple(reversed(x)) for x in f]
    batch(m, b, n).add(verts, f)


def lathe(p, profile, m, segments=32, r=None, angle=tau, start=0, smooth=True, n=None, uvscale=1, off=0):
    M = rotate(r) if r is not None else None
    P = V(p)
    verts = []
    fs = []
    uv = []
    sm = []
    end = segments if abs(angle - tau) < 0.0001 else segments + 1
    lastz = 0
    length = 0
    maxr = max(abs(v[0]) for v in profile)
    circ = maxr * angle
    for i, (rr, z) in enumerate(profile):
        for j in range(end):
            a = start + angle * j / segments
            v = V((rr * cos(a), rr * sin(a), z))
            verts.append(P + (M @ v if M else v))
        if i:
            r0, z0 = profile[i - 1]
            g = length
            length += sqrt((rr - r0) ** 2 + (z - z0) ** 2)
            for j in range(segments):
                k = (j + 1) % end
                x1 = j * circ / segments * uvscale + off
                x2 = (j + 1) * circ / segments * uvscale + off
                ids = ((i - 1) * end + j, (i - 1) * end + k, i * end + k, i * end + j)
                if abs(r0) < 1e-8:
                    ids = (ids[0], ids[2], ids[3])
                    coord = [((x1 + x2) / 2, g * uvscale), (x2, length * uvscale), (x1, length * uvscale)]
                elif abs(rr) < 1e-8:
                    ids = ids[:3]
                    coord = [(x1, g * uvscale), (x2, g * uvscale), ((x1 + x2) / 2, length * uvscale)]
                else:
                    coord = [
                        (x1, g * uvscale),
                        (x2, g * uvscale),
                        (x2, length * uvscale),
                        (x1, length * uvscale),
                    ]
                fs.append(ids)
                uv.extend(coord)
                sm.append(smooth and (abs(z - z0) > 0.00001 or (rr * r0 > 0 and n == "round")))
    batch(m, 0, n).add(verts, fs, uv, sm)


def cyl(p, r, h, m, N=24, b=0, rot=None, sm=True, n=None):
    z = h * 0.5
    b = min(r * 0.48, z * 0.8, b)
    pf = (
        [(0, -z), (r, -z), (r, z), (0, z)]
        if b < 1e-6
        else [
            (0, -z),
            (r - b, -z),
            (r - b * 0.28, -z + b * 0.28),
            (r, -z + b),
            (r, z - b),
            (r - b * 0.28, z - b * 0.28),
            (r - b, z),
            (0, z),
        ]
    )
    lathe(p, pf, m, N, rot, smooth=sm, n=n)


def rod(a, b, r, m, N=10, r2=None, bv=0, n=None):
    a, b = V(a), V(b)
    v = b - a
    M = v.to_track_quat("Z", "Y").to_matrix()
    if r2 is None:
        cyl((a + b) * 0.5, r, v.length, m, N, bv, M, n=n)
    else:
        lathe(a, [(0, 0), (r, 0), (r2, v.length), (0, v.length)], m, N, M, n=n)


def torus(p, rr, r, m, N=32, K=8, rot=None, n=None):
    lathe(p, [(rr + r * cos(a), r * sin(a)) for a in seq(0, tau, K)], m, N, rot, n=n)


def ball(p, r, m, N=16, rot=None, n=None):
    if not isinstance(r, (int, float)):
        rx, ry, rz = r
        if rx != ry:
            R = rotate(rot)
            P = V(p)
            verts = []
            faces = []
            uv = []
            K = max(N // 2, 4)
            for i in range(K + 1):
                th = pi * (i / K - 0.5)
                for j in range(N):
                    a = tau * j / N
                    verts.append(P + R @ V((rx * cos(th) * cos(a), ry * cos(th) * sin(a), rz * sin(th))))
                    if i:
                        k = (j + 1) % N
                        faces.append(((i - 1) * N + j, (i - 1) * N + k, i * N + k, i * N + j))
                        uv.extend(
                            [
                                (j / N, (i - 1) / K),
                                ((j + 1) / N, (i - 1) / K),
                                ((j + 1) / N, i / K),
                                (j / N, i / K),
                            ]
                        )
            batch(m, 0, n).add(verts, faces, uv, True)
            return
    else:
        rx = rz = r
    lathe(p, [(rx * cos(a), rz * sin(a)) for a in seq(-pi / 2, pi / 2, max(5, N // 2))], m, N, rot, n=n)


def tube(line, r, m, N=8, n=None, caps=False, offset=0, rough=0):
    line = [V(x) for x in line]
    K = len(line)
    rs = [r] * K if isinstance(r, (float, int)) else r
    verts = []
    fs = []
    uv = []
    l = 0
    U = None
    circ = tau * max(rs)
    for i, p in enumerate(line):
        W = (line[min(i + 1, K - 1)] - line[max(i - 1, 0)]).normalized()
        if U is None:
            U = W.orthogonal().normalized()
        else:
            U = (U - W * U.dot(W)).normalized()
        B = W.cross(U).normalized()
        old = l
        if i:
            l += (p - line[i - 1]).length
        for j in range(N):
            a = tau * j / N
            rad0 = rs[i] * (
                1
                + rough
                * (sin(3 * a + i * 0.4) + 0.45 * sin(a * 5 - i * 0.16) + 0.35 * cos(7 * a + i * 1.1))
            )
            verts.append(p + (U * cos(a) + B * sin(a)) * rad0)
            if i:
                k = (j + 1) % N
                fs.append(((i - 1) * N + j, (i - 1) * N + k, i * N + k, i * N + j))
                u1 = j / N * circ + offset
                u2 = (j + 1) / N * circ + offset
                uv.extend([(u1, old), (u2, old), (u2, l), (u1, l)])
    if caps:
        fs.extend([tuple(reversed(range(N))), tuple(range((K - 1) * N, K * N))])
        uv.extend([(0, 0)] * 2 * N)
    batch(m, 0, n).add(verts, fs, uv, True)


def spline(pts, N=4):
    a = [V(x) for x in pts]
    res = []
    for i in range(len(a) - 1):
        p0, p1, p2, p3 = a[max(0, i - 1)], a[i], a[i + 1], a[min(i + 2, len(a) - 1)]
        for j in range(N):
            t = j / N
            res.append(
                p1
                + 0.5
                * t
                * ((p2 - p0) + t * ((p0 * 2 - p1 * 5 + p2 * 4 - p3) + t * (p1 * 3 - p0 - p2 * 3 + p3)))
            )
    return res + [a[-1]]


def bend(pts, r, m, N=8, k=4, n=None):
    ps = spline(pts, k)
    rs = (
        r
        if isinstance(r, (int, float))
        else [max(0.00008, x[0]) for x in spline([(j, 0, 0) for j in r], k)]
    )
    tube(ps, rs, m, N, n=n)


def key(o, attr, f, val):
    setattr(o, attr, val)
    o.keyframe_insert(data_path=attr, frame=f)


def allkeys(o, interp="LINEAR"):
    if o.animation_data and o.animation_data.action:
        a = o.animation_data.action
        for layer in a.layers:
            for s in layer.strips:
                for bag in s.channelbags:
                    for c in bag.fcurves:
                        for k in c.keyframe_points:
                            k.interpolation = interp
