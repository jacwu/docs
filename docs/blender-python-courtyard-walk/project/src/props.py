from shade import *


@lru_cache(None)
def source(k):
    g = next((AS / k).glob("*.gltf"))
    d = json.loads(g.read_text())
    return d


def scanmat(k, j):
    d = source(k)
    meta = d["materials"][j]
    name = meta["name"]
    mname = ("PH · " + name)[:62]
    if mname in bpy.data.materials:
        return bpy.data.materials[mname]
    pbrd = meta.get("pbrMetallicRoughness", {})
    plant = any(a in k for a in ["flower", "grass", "shrub", "periwinkle", "weed", "tree", "plant"])
    if "glass" in name:
        return glass(mname, "f6fbfd" if not k.startswith("wine") else "a8a77e", 0.035)
    base = pbrd.get("baseColorFactor", [1, 1, 1, 1])
    m, t, p, out = basic(mname, base, 0.6, 0, 0.34)

    def gettex(q, raw=False):
        img0 = d["images"][d["textures"][q["index"]]["source"]]["uri"]
        path = AS / k / img0
        return tex(t, path, None, raw)

    if "baseColorTexture" in pbrd:
        col = gettex(pbrd["baseColorTexture"])
        if meta.get("alphaMode", "") in ("MASK", "BLEND"):
            al = col.node.outputs[1]
            if plant:
                al = calc(t, "GREATER_THAN", al, 0.44)
            put(t, p.inputs["Alpha"], al)
        if plant and ("pot" not in name or "leaves" in name):
            if "leaves" in name or "grass" in k or "shrub" in k:
                col = multiply(t, col, (0.72, 0.82, 0.61))
            # A small diffuse transmission lobe reproduces sunlit leaf backs.
            if "tree" not in k and "stem" not in name:
                tr = node(t, "ShaderNodeBsdfTranslucent", {"Color": multiply(t, col, (1.18, 1.22, 0.74))})
                trans = 0.23
                if meta.get("alphaMode", "") in ("MASK", "BLEND"):
                    trans = calc(t, "MULTIPLY", al, trans)
                put(
                    t,
                    out.inputs[0],
                    node(t, "ShaderNodeMixShader", {0: trans, 1: p.outputs[0], 2: tr.outputs[0]}).outputs[
                        0
                    ],
                )
        if k == "lemon":
            col = multiply(t, col, (1.19, 1.15, 0.87))
            p.inputs["Specular IOR Level"].default_value = 0.32
        if k == "croissant":
            col = multiply(t, col, (1.14, 1.045, 0.94))
        put(t, p.inputs["Base Color"], col)
    if "metallicRoughnessTexture" in pbrd:
        arm = gettex(pbrd["metallicRoughnessTexture"], True)
        sep = node(t, "ShaderNodeSeparateXYZ", {0: arm})
        rough = sep.outputs[1]
        if k == "lemon":
            rough = calc(t, "MULTIPLY", rough, 0.75)
        put(t, p.inputs["Roughness"], rough)
        if pbrd.get("metallicFactor", 1) and not plant:
            put(t, p.inputs["Metallic"], sep.outputs[2])
    if "normalTexture" in meta:
        nr = gettex(meta["normalTexture"], True)
        norm = node(t, "ShaderNodeNormalMap", {"Color": nr, "Strength": 0.83}).outputs[0]
        put(t, p.inputs["Normal"], norm)
    layout(t)
    return m


def reader(d, b, i):
    a = d["accessors"][i]
    view = d["bufferViews"][a["bufferView"]]
    ty = {5121: np.uint8, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}[a["componentType"]]
    n = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[a["type"]]
    return np.frombuffer(
        b, dtype=ty, count=a["count"] * n, offset=view.get("byteOffset", 0) + a.get("byteOffset", 0)
    ).reshape((-1, n))


def transform(n):
    if "matrix" in n:
        return Matrix(np.array(n["matrix"]).reshape(4, 4).T.tolist())
    tr = V(n.get("translation", (0, 0, 0)))
    x, y, z, w = n.get("rotation", (0, 0, 0, 1))
    q = Quaternion((w, x, y, z))
    return Matrix.LocRotScale(tr, q, V(n.get("scale", (1, 1, 1))))


def node_transforms(d):
    T = {}

    def step(i, M):
        n = d["nodes"][i]
        T[i] = M @ transform(n)
        for j in n.get("children", []):
            step(j, T[i])

    for i in d["scenes"][d.get("scene", 0)]["nodes"]:
        step(i, Matrix.Identity(4))
    return T


@lru_cache(None)
def asset(k, idx=None, center="base"):
    d = source(k)
    b = (AS / k / d["buffers"][0]["uri"]).read_bytes()
    T = node_transforms(d)
    unit = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], "f")
    vs = []
    fs = []
    ns = []
    uv = []
    mi = []
    mats = []
    offset = 0
    for i, n in enumerate(d["nodes"]):
        if idx is not None and i != idx:
            continue
        if "mesh" not in n:
            continue
        transf = np.array(T.get(i, transform(n)), dtype="f")
        A = unit @ transf[:3, :3]
        tr = unit @ transf[:3, 3]
        if idx != None:
            tr *= 0
        for p in d["meshes"][n["mesh"]]["primitives"]:
            a = p["attributes"]
            pts = reader(d, b, a["POSITION"])
            v = pts @ A.T + tr
            vs.append(v)
            f = reader(d, b, p["indices"]).reshape(-1, 3).astype(np.int32)
            if np.linalg.det(A) < 0:
                f = f[:, ::-1].copy()
            if "TEXCOORD_0" in a:
                q = reader(d, b, a["TEXCOORD_0"]).copy()
                q[:, 1] = 1 - q[:, 1]
                uv.append(q[f.reshape(-1)])
            else:
                uv.append(np.zeros((f.size, 2), "f"))
            if "NORMAL" in a:
                normal = reader(d, b, a["NORMAL"]) @ np.linalg.inv(A)
                normal /= np.maximum(np.linalg.norm(normal, axis=1, keepdims=True), 1e-6)
                ns.append(normal)
            fs.append(f + offset)
            offset += len(v)
            mat = scanmat(k, p.get("material", 0))
            if mat not in mats:
                mats.append(mat)
            mi.append(np.full(len(f), mats.index(mat), np.int32))
    vv = np.concatenate(vs)
    ff = np.concatenate(fs)
    UV = np.concatenate(uv)
    lo = vv.min(axis=0)
    hi = vv.max(axis=0)
    if center == "base":
        vv -= np.array([*(0.5 * (lo + hi))[:2], lo[2]], dtype="f")
    if center == "mid":
        vv -= (lo + hi) * 0.5
    me = make_mesh(
        "Scan • " + k + (" %02d" % idx if idx != None else ""), vv, ff, mats, UV, True, np.concatenate(mi)
    )
    if len(ns) == len(fs) and len(vv) < 150000:
        me.normals_split_custom_set_from_vertices(np.concatenate(ns))
    me["dims"] = (hi - lo).tolist()
    me["source"] = "https://polyhaven.com/a/" + k
    return me


def place(k, p, r=0, s=1, idx=None, c="base", w=None, h=None, n=None, ground=False):
    me = asset(k, idx, c)
    if w:
        s = w / me["dims"][0]
    if h:
        s = h / me["dims"][2]
    if ground:
        pts = np.empty(len(me.vertices) * 3, "f")
        me.vertices.foreach_get("co", pts)
        pts = pts.reshape(-1, 3) * np.array(s, dtype="f")
        loc = V(p)
        loc.z -= float((pts @ np.array(rotate(r)[2])).min())
        p = loc
    return obj(n or k, me, p, r, s)
