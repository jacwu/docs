from core import *


class Palette:
    pass


M = Palette()


def linear(x):
    return x / 12.92 if x < 0.04045 else ((x + 0.055) / 1.055) ** 2.4


def COL(x):
    if isinstance(x, str):
        x = x.lstrip("#")
        return tuple(linear(int(x[i : i + 2], 16) / 255.0) for i in (0, 2, 4)) + (1.0,)
    if isinstance(x, (float, int)):
        return (x, x, x, 1.0)
    if len(x) == 3:
        return (*x, 1.0)
    return x


def put(t, s, v):
    if hasattr(v, "node"):
        t.links.new(v, s)
    else:
        s.default_value = v


def node(t, typ, args={}, pos=(0, 0), **attrs):
    n = t.nodes.new(typ)
    n.location = pos
    for k, v in attrs.items():
        setattr(n, k, v)
    for k, v in args.items():
        put(t, n.inputs[k], v)
    return n


def calc(t, op, a, b=None, c=None):
    args = {i: j for i, j in enumerate([a, b, c]) if j is not None}
    return node(t, "ShaderNodeMath", args, operation=op).outputs[0]


def vec(t, op, a, b):
    return node(t, "ShaderNodeVectorMath", {0: a, 1: b}, operation=op).outputs[0]


def mix(t, a, b, fac=1.0, op="MIX"):
    return node(
        t,
        "ShaderNodeMixRGB",
        {0: fac, 1: a if hasattr(a, "node") else COL(a), 2: b if hasattr(b, "node") else COL(b)},
        blend_type=op,
    ).outputs[0]


def multiply(t, a, b, fac=1):
    return mix(t, a, b, fac, "MULTIPLY")


def noise(t, v, scale=1.0, detail=4.0, rough=0.58, dist=0):
    args = {"Scale": scale, "Detail": detail, "Roughness": rough, "Distortion": dist}
    if v is not None:
        args["Vector"] = v
    return node(t, "ShaderNodeTexNoise", args).outputs[0]


def ramp(t, s, vals, mode="LINEAR"):
    n = node(t, "ShaderNodeValToRGB", {0: s})
    n.color_ramp.interpolation = mode
    for j, (f, col) in enumerate(vals):
        a = n.color_ramp.elements[j] if j < 2 else n.color_ramp.elements.new(f)
        a.position = f
        a.color = COL(col)
    return n.outputs[0]


@lru_cache(None)
def img(f, noncolor=False):
    im = bpy.data.images.load(str(f), check_existing=True)
    if noncolor:
        im.colorspace_settings.name = "Non-Color"
    return im


def tex(t, f, v=None, raw=False, interp="Linear", ext="REPEAT"):
    n = node(
        t,
        "ShaderNodeTexImage",
        ({0: v} if v is not None else {}),
        image=img(str(f), raw),
        extension=ext,
        interpolation=interp,
    )
    return n.outputs[0]


def worldpos(t):
    return node(t, "ShaderNodeNewGeometry").outputs["Position"]


def uvcoord(t, size=1, turn=False):
    uv = node(t, "ShaderNodeTexCoord").outputs["UV"]
    if turn:
        sep = node(t, "ShaderNodeSeparateXYZ", {0: uv}).outputs
        uv = node(t, "ShaderNodeCombineXYZ", {0: sep[1], 1: sep[0]}).outputs[0]
    if size == 1:
        return uv
    a, b = (size, size) if isinstance(size, (float, int)) else size
    return vec(t, "MULTIPLY", uv, (1 / a, 1 / b, 1))


def layout(t):
    out = [o for o in t.nodes if o.type in ["OUTPUT_MATERIAL", "OUTPUT_WORLD"]]
    dep = {}

    def walk(o, d):
        if dep.get(o, -1) >= d:
            return
        dep[o] = d
        for inp in o.inputs:
            for link in inp.links:
                walk(link.from_node, d + 1)

    for o in out:
        walk(o, 0)
    heights = defaultdict(float)
    for o, d in dep.items():
        o.location = (660 - 310 * d, 380 - heights[d])
        heights[d] += {
            "TEX_IMAGE": 325,
            "BSDF_PRINCIPLED": 510,
            "VALTORGB": 320,
            "TEX_NOISE": 330,
            "TEX_COORD": 280,
        }.get(o.type, 210)


def basic(name, color=0.3, rough=0.68, metal=0, spec=0.35):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.diffuse_color = COL(color)
    t = m.node_tree
    t.nodes.clear()
    ns = node(
        t,
        "ShaderNodeBsdfPrincipled",
        {"Base Color": COL(color), "Roughness": rough, "Metallic": metal, "Specular IOR Level": spec},
        pos=(100, 0),
    )
    out = node(t, "ShaderNodeOutputMaterial", {0: ns.outputs[0]}, pos=(470, 0))
    return m, t, ns, out


def simple(name, c, rough=0.64, metal=0, spec=0.36):
    return basic(name, c, rough, metal, spec)[0]


def grain(name, a, b, scale, rough=0.67, metal=0, amp=0, dist=1.0, spec=0.37):
    m, t, p, o = basic(name, a, rough, metal, spec)
    v = worldpos(t)
    w = noise(t, v, scale, 5, 0.65, dist)
    color = ramp(t, w, [(0.24, a), (0.75, b)])
    put(t, p.inputs["Base Color"], color)
    if amp > 0:
        hh = noise(t, v, scale * 7, 3, 0.65)
        put(
            t,
            p.inputs["Normal"],
            node(t, "ShaderNodeBump", {"Height": hh, "Strength": 0.53, "Distance": amp}).outputs[0],
        )
    layout(t)
    return m


def findtex(k, m):
    imgs = sorted((AS / k).glob(m + "_*k.*"), key=lambda p: int(p.stem.split("_")[-1][:-1]))
    if not imgs:
        return None
    return imgs[-1] if Q > 0 else imgs[0]


def pbr(
    name,
    k,
    size=2,
    tint=1,
    norm=0.7,
    rough=None,
    spec=0.32,
    turn=False,
    weather=0,
    base=None,
    metal=0,
    desat=1,
    patches=0,
    bump=0,
):
    m, t, p, o = basic(name, 0.27, 0.72, metal, spec)
    uv = uvcoord(t, size, turn)
    color = tex(t, findtex(k, "Diffuse"), uv)
    if desat != 1:
        color = node(t, "ShaderNodeHueSaturation", {"Color": color, "Saturation": desat}).outputs[0]
    if tint != 1:
        color = multiply(t, color, tint)
    if weather or base != None or patches:
        v = worldpos(t)
        gr = noise(t, v, 0.76, 6.5, 0.69, 0.25)
        if weather:
            stains = ramp(
                t, gr, [(0.23, max(0.17, 1 - weather)), (0.51, 1.0), (0.76, 1 + weather * 0.54)]
            )
            color = multiply(t, color, stains)
        if base != None:
            xyz = node(t, "ShaderNodeSeparateXYZ", {0: v})
            h = xyz.outputs[2]
            sp = noise(t, v, 4.4, 5, 0.71, 0.42)
            offset = calc(t, "SUBTRACT", h, base)
            mold = calc(t, "ADD", calc(t, "MULTIPLY", gr, 1.5), sp)
            level = calc(t, "SUBTRACT", mold, calc(t, "MULTIPLY", offset, 1.03))
            mask = node(
                t,
                "ShaderNodeMapRange",
                {"Value": level, "From Min": 0.42, "From Max": 1.43, "To Min": 0.0, "To Max": 0.93},
                clamp=True,
            ).outputs[0]
            dirt = tex(t, findtex("worn_mossy_plasterwall", "Diffuse"), uv)
            color = mix(t, color, multiply(t, dirt, (0.62, 0.55, 0.44)), mask)
        if patches:
            cr = noise(t, v, 1.85, 7, 0.75, 0.37)
            fac = ramp(t, cr, [(0.37, 0.0), (0.64, 0.034), (0.708, patches), (0.80, 0.93)])
            mat = tex(t, findtex("plaster_stone_wall_01", "Diffuse"), uv)
            color = mix(t, color, mat, fac)
    put(t, p.inputs["Base Color"], color)
    if rough is None:
        f = findtex(k, "Rough")
        if f:
            put(t, p.inputs["Roughness"], tex(t, f, uv, True))
    else:
        p.inputs["Roughness"].default_value = rough
    f = findtex(k, "nor_gl")
    no = None
    if norm and f:
        normal = tex(t, f, uv, True)
        no = node(t, "ShaderNodeNormalMap", {"Strength": norm, "Color": normal}).outputs[0]
    if bump:
        args = {"Height": noise(t, worldpos(t), 135, 2.1, 0.65), "Strength": 0.52, "Distance": bump}
        if no:
            args["Normal"] = no
        no = node(t, "ShaderNodeBump", args).outputs[0]
    if no:
        put(t, p.inputs["Normal"], no)
    layout(t)
    return m


def glass(name, clr="ffffff", fac=0.1):
    m, t, p, o = basic(name, clr, 0.12)
    clear = node(t, "ShaderNodeBsdfTransparent", {"Color": COL(clr)}).outputs[0]
    fres = node(t, "ShaderNodeFresnel", {"IOR": 1.49}).outputs[0]
    # Single architectural sheet with Fresnel reflection and clear shadows
    refl = node(t, "ShaderNodeBsdfAnisotropic", {"Color": COL("ebeef0"), "Roughness": 0.048}).outputs[0]
    fac0 = calc(t, "ADD", fres, fac)
    vis = node(t, "ShaderNodeLightPath").outputs["Is Shadow Ray"]
    fac0 = calc(t, "MULTIPLY", fac0, calc(t, "SUBTRACT", 1.0, vis))
    sh = node(t, "ShaderNodeMixShader", {0: fac0, 1: clear, 2: refl})
    put(t, o.inputs[0], sh.outputs[0])
    t.nodes.remove(p)
    layout(t)
    return m


def glaze(name, col, rough=0.21):
    m, t, p, o = basic(name, col, rough, 0, 0.49)
    p.inputs["Coat Weight"].default_value = 0.24
    p.inputs["Coat Roughness"].default_value = 0.18
    n = noise(t, worldpos(t), 78, 3, 0.58)
    put(
        t,
        p.inputs["Normal"],
        node(t, "ShaderNodeBump", {"Strength": 0.25, "Height": n, "Distance": 0.00016}).outputs[0],
    )
    layout(t)
    return m


def palette():
    M.wall = pbr(
        "01 | Limewash · honey ochre",
        "yellow_plaster",
        3.75,
        (1.33, 1.00, 0.86),
        0.67,
        0.78,
        0.26,
        weather=0.51,
        base=-0.11,
        desat=0.86,
        patches=0.78,
        bump=0.00082,
    )
    M.ivory = pbr(
        "02 | Lime · sun bleached",
        "white_stucco_02",
        2.38,
        (1.15, 1.02, 0.855),
        0.58,
        0.78,
        0.3,
        weather=0.29,
    )
    M.trim = pbr(
        "03 | Fossil travertine",
        "plastered_wall_03",
        2.15,
        (1.76, 1.68, 1.56),
        0.76,
        0.68,
        weather=0.44,
        bump=0.00071,
    )
    M.inner = pbr(
        "04 | Hand trowelled gesso",
        "white_stucco_02",
        3.0,
        (1.15, 1.058, 0.92),
        0.38,
        0.84,
        0.25,
        weather=0.25,
        base=-0.22,
    )
    M.foot = pbr(
        "05 | Stained masonry base",
        "plaster_stone_wall_01",
        2.55,
        (1.14, 1.04, 0.93),
        0.97,
        0.76,
        weather=0.4,
        base=-0.20,
    )
    M.cut = pbr(
        "06 | Chiselled stone",
        "scuffed_cement",
        1.52,
        (2.40, 2.34, 2.32),
        0.75,
        0.65,
        weather=0.42,
        desat=0.83,
        bump=0.0008,
    )
    M.rough = pbr(
        "07 | Honey stone",
        "old_stone_wall",
        2.28,
        (1.32, 1.25, 1.15),
        0.9,
        0.79,
        weather=0.55,
        base=-0.29,
    )
    M.wallcap = pbr(
        "08 | Capstone", "plastered_wall_03", 1.2, (1.36, 1.22, 1.1), 1.15, 0.64, weather=0.56, bump=0.001
    )
    M.outer = pbr(
        "09 | Clay and fieldstone",
        "rustic_stone_wall_02",
        1.84,
        (0.85, 0.82, 0.78),
        0.85,
        0.82,
        weather=0.52,
    )
    M.floor = pbr(
        "10 | Old octagons · cotto",
        "patterned_terracotta_tiling",
        2.29,
        (1.23, 1.27, 1.3),
        0.78,
        0.39,
        0.45,
        weather=0.35,
        desat=0.85,
    )
    M.path = pbr(
        "11 | Garden paving",
        "stone_pathway",
        3.28,
        (1.81, 1.95, 2.20),
        1.05,
        None,
        0.37,
        weather=0.58,
        desat=0.71,
        bump=0.00071,
    )
    M.soil = pbr("12 | Dark loam", "dirt_floor", 0.85, (0.27, 0.25, 0.20), 1, 0.85, weather=0.58)
    M.green = pbr(
        "13 | Shutter · verdigris",
        "green_rough_planks",
        2.5,
        (0.34, 0.56, 0.44),
        0.45,
        0.50,
        spec=0.36,
        weather=0.33,
        desat=1.23,
    )
    M.wood = pbr(
        "14 | Waxed walnut",
        "wood_table_large",
        1.56,
        (0.66, 0.61, 0.59),
        0.46,
        0.48,
        weather=0.31,
        desat=0.84,
    )
    M.door = pbr(
        "15 | Chestnut · hand worn",
        "wood_table_worn",
        0.89,
        (0.69, 0.61, 0.55),
        0.55,
        0.42,
        spec=0.4,
        weather=0.38,
        desat=0.83,
    )
    M.desk = pbr(
        "16 | Oiled oak",
        "wood_table_large",
        1.72,
        (0.92, 0.89, 0.80),
        0.65,
        0.35,
        0.42,
        weather=0.29,
        desat=0.89,
    )
    M.beam = pbr(
        "17 | Hewn chestnut beams",
        "rough_wood",
        2.0,
        (0.46, 0.31, 0.22),
        0.86,
        0.64,
        turn=True,
        weather=0.45,
    )
    M.perg = pbr(
        "18 | Aged cypress",
        "weathered_planks",
        2.3,
        (1.0, 0.95, 0.87),
        0.73,
        0.61,
        turn=True,
        weather=0.38,
    )
    M.bark = pbr(
        "19 | Old citrus wood",
        "japanese_hackberry_bark",
        1.48,
        (0.78, 0.83, 0.83),
        0.89,
        0.80,
        weather=0.48,
        desat=0.66,
    )
    M.branch = grain("20 | New wood", "332b1d", "7b6840", 24, 0.69, amp=0.0007)
    M.rail = grain("21 | Wrought iron", "131719", "403d32", 13, 0.5, 0.53, 0.00031)
    M.iron = grain("22 | Blackened iron", "191919", "493326", 23, 0.50, 0.55, 0.00045)
    M.copper = grain("23 | Copper", "5f2917", "cd7d4c", 9, 0.34, 0.68, 0.00022)
    M.brass = grain("24 | Patinated brass", "62492d", "c49a5a", 19, 0.33, 0.76, 0.00013)
    M.chrome = simple("25 | Stainless steel", "999b98", 0.22, 0.90)
    M.black = simple("26 | Black", "151411", 0.52)
    M.dark = simple("27 | Shade", "262120")
    M.clay = grain("28 | Terracotta", "803922", "cc7549", 4.3, 0.76, amp=0.0011)
    M.clay2 = grain("29 | Faded terracotta", "934b29", "e49b68", 4.3, 0.73, amp=0.001)
    M.sand = grain("30 | Mortar", "897964", "c2b698", 8, 0.85, amp=0.002)
    M.glass = glass("31 | Wavy pane", "f8fdfb", 0.026)
    M.glassD = glass("32 | Dark green tinted glass", "b6c1b4", 0.071)
    M.porcelain = glaze("33 | Pearl glaze", "efece2")
    M.blue = glaze("34 | Cobalt", "234269")
    M.yellow = glaze("35 | Amalfi yellow", "e7a533")
    M.white = glaze("36 | White earthenware", "efebd9", 0.30)
    M.beige = grain("37 | Flax", "c1ae8c", "f6ebd6", 48, 0.82, amp=0.00023)
    M.paper = grain("38 | Light cream", "e0cfa7", "fcf7e5", 55, 0.86, amp=0.00012)
    M.text = simple("39 | Carbon", "22252b")
    M.linen = pbr(
        "40 | Woven linen", "rough_linen", 0.44, (2.51, 1.68, 1.13), 0.44, 0.81, weather=0.23, desat=0.85
    )
    M.marble = pbr(
        "41 | Veined Carrara", "marble_rock_02", 1.54, (1.19, 1.18, 1.08), 0.25, 0.29, desat=0.71
    )
    M.roof = [
        grain("Coppi %02d" % i, c, d, 3.8, 0.76, amp=0.0017)
        for i, (c, d) in enumerate(
            [
                ("823825", "b86740"),
                ("824221", "e18a57"),
                ("883d28", "c7734b"),
                ("75412c", "ae6443"),
                ("894b36", "d88051"),
                ("6c3f32", "a45639"),
                ("754530", "b47853"),
            ]
        )
    ]
    log("Surface palette built")
