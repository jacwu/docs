from shade import *
from walk import position, fps, DURATION, make


def lighting():
    world = bpy.data.worlds.new("Morning — lake light")
    scene.world = world
    world.use_nodes = True
    t = world.node_tree
    t.nodes.clear()
    azi = 31.75
    alt = 28.03711
    v = node(t, "ShaderNodeTexCoord").outputs["Generated"]
    vecrot = node(
        t, "ShaderNodeMapping", {"Vector": v, "Rotation": (0, 0, rad(-36.03516 - (90 - azi)))}
    ).outputs[0]
    env = node(
        t,
        "ShaderNodeTexEnvironment",
        {"Vector": vecrot},
        image=img(str(AS / "qwantani" / ("qwantani_8k.hdr" if Q else "qwantani_1k.hdr"))),
    ).outputs[0]
    # Use measured irradiance and split off the sun disk to importance sample the shadows
    lim = vec(t, "MINIMUM", env, (2.2, 2.38, 2.7))
    diff = multiply(t, lim, (1.99, 1.64, 1.15))
    ray = node(t, "ShaderNodeLightPath")
    sky = multiply(t, env, (1.17, 1.075, 0.94))
    mix0 = mix(t, diff, sky, ray.outputs["Is Camera Ray"])
    emit = node(t, "ShaderNodeBackground", {"Color": mix0, "Strength": 1.0})
    node(t, "ShaderNodeOutputWorld", {0: emit.outputs[0]})
    layout(t)
    world.cycles.sampling_method = "MANUAL"
    world.cycles.sample_map_resolution = 512
    data = bpy.data.lights.new("08:13 • sun", type="SUN")
    data.angle = rad(0.66)
    data.energy = 4.55
    data.color = (1, 0.87, 0.685)
    sun = link(bpy.data.objects.new("08:13 • sun", data), "Light")
    sun.rotation_euler = (
        V((sin(rad(azi)) * cos(rad(alt)), cos(rad(azi)) * cos(rad(alt)), sin(rad(alt))))
        .to_track_quat("Z", "Y")
        .to_euler()
    )


def area(n, p, target, W, sx, sy, c=(1, 0.92, 0.78), shape="RECTANGLE", spread=pi):
    d = bpy.data.lights.new(n, "AREA")
    d.energy = W
    d.color = c
    d.shape = shape
    d.size = sx
    d.size_y = sy
    d.spread = spread
    o = obj(n, d, p, (V(target) - V(p)).to_track_quat("-Z", "Y"), collection="Light")
    return o


shutter = make(
    [
        (0, 1.0),
        (3, 1.03),
        (6.6, 0.92),
        (8.96, 0.534),
        (11.3, 0.41),
        (14.93, 0.537),
        (16.63, 0.432),
        (18.62, 0.47),
        (21.65, 0.59),
        (24.4, 0.614),
        (26.4, 0.417),
        (29.33, 0.536),
        (31.8, 0.483),
        (37.69, 0.435),
        (39.8, 0.63),
        (41.7, 1.01),
        (43.2, 1.09),
        (46, 1.004),
    ]
)


def camera():
    d = bpy.data.cameras.new("24 mm / hand held")
    cam = obj("Morning walk", d, collection="Camera")
    scene.camera = cam
    d.sensor_width = 36
    d.sensor_fit = "HORIZONTAL"
    d.lens = 21.8
    d.clip_start = 0.027
    d.clip_end = 480
    d.dof.use_dof = True
    d.dof.aperture_fstop = 6.3
    d.dof.aperture_blades = 8
    cam.rotation_mode = "QUATERNION"
    for f in range(0, 1383):
        t = (f - 1) / fps
        pos, (y, p, r), focus, ev = position(t)
        key(cam, "location", f, pos)
        key(
            cam,
            "rotation_quaternion",
            f,
            Quaternion(Z, -rad(y)) @ Quaternion(X, rad(90 + p)) @ Quaternion(Z, rad(r)),
        )
        d.dof.focus_distance = focus
        d.dof.keyframe_insert(data_path="focus_distance", frame=f)
        if f % 3 == 1:
            if opt.blur > 0:
                scene.render.motion_blur_shutter = opt.blur * shutter(t)[0]
                scene.render.keyframe_insert(data_path="motion_blur_shutter", frame=f)
            scene.view_settings.exposure = ev + opt.expo
            scene.view_settings.keyframe_insert(data_path="exposure", frame=f)
    allkeys(cam)
    allkeys(d)
    scene.frame_start = 1
    scene.frame_end = int(fps * DURATION)
    scene.render.fps = fps
    scene.frame_set(1)
    log("Camera movement", len(cam.animation_data.action.layers), "curves")


def config():
    sc = scene
    sc.render.engine = "CYCLES"
    cy = sc.cycles
    cy.device = "CPU"
    if not opt.cpu and opt.device != "CPU":
        p = bpy.context.preferences.addons["cycles"].preferences
        targets = (
            (["METAL"] if sys.platform == "darwin" else ["OPTIX", "CUDA", "HIP", "ONEAPI"])
            if opt.device == "AUTO"
            else [opt.device]
        )
        for target in targets:
            try:
                p.compute_device_type = target
                p.refresh_devices()
            except (TypeError, ValueError, RuntimeError):
                continue
            if not any(d.type == target for d in p.devices):
                continue
            for d in p.devices:
                d.use = d.type == target
            if target == "METAL" and hasattr(p, "metalrt"):
                p.metalrt = "ON"
            cy.device = "GPU"
            log("Device", target)
            break
        if cy.device == "CPU" and opt.device != "AUTO":
            raise RuntimeError("No device found for " + opt.device)
    cy.samples = opt.samples
    cy.use_adaptive_sampling = opt.adaptive > 0
    if opt.adaptive > 0:
        cy.adaptive_threshold = opt.adaptive
        cy.adaptive_min_samples = min(opt.samples, 6)
    cy.use_denoising = True
    cy.denoiser = "OPENIMAGEDENOISE"
    cy.denoising_use_gpu = cy.device == "GPU"
    cy.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    cy.denoising_prefilter = "ACCURATE" if Q else "FAST"
    cy.max_bounces = opt.bounces
    cy.diffuse_bounces = min(opt.bounces, 4)
    cy.glossy_bounces = min(opt.bounces, 3)
    cy.volume_bounces = 0
    cy.transparent_max_bounces = 10
    cy.transmission_bounces = 4
    cy.caustics_reflective = False
    cy.caustics_refractive = False
    cy.blur_glossy = 0.85
    cy.sample_clamp_indirect = 3.8
    cy.sample_clamp_direct = 20
    cy.min_light_bounces = 1
    cy.use_light_tree = True
    cy.seed = opt.seed
    cy.use_animated_seed = False
    cy.filter_width = 1.32
    sc.render.use_persistent_data = not opt.no_cache
    sc.render.use_motion_blur = opt.blur > 0
    sc.render.motion_blur_shutter = opt.blur
    sc.render.resolution_x = opt.w
    sc.render.resolution_y = round(opt.w * 9 / 16)
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "OPEN_EXR" if opt.exr else "PNG"
    sc.render.image_settings.color_depth = "16" if opt.exr else "8"
    if opt.exr:
        sc.render.image_settings.exr_codec = "PIZ"
    else:
        sc.render.image_settings.compression = 15
    sc.render.image_settings.color_mode = "RGB"
    sc.view_settings.view_transform = opt.view
    if opt.view == "AgX":
        sc.view_settings.look = opt.look or "AgX - Medium High Contrast"
    sc.view_settings.gamma = 1.0


def pose(p, ang, ev=0, focus=5, lens=23.65):
    c = scene.camera
    c.animation_data_clear()
    c.data.animation_data_clear()
    scene.animation_data_clear()
    c.location = p
    y, pit, r = ang
    c.rotation_quaternion = Quaternion(Z, -rad(y)) @ Quaternion(X, rad(90 + pit)) @ Quaternion(Z, rad(r))
    c.data.lens = lens
    c.data.dof.focus_distance = focus
    scene.view_settings.exposure = ev


def save():
    if not opt.save:
        return
    target = (ROOT / opt.save).resolve()
    target.parent.mkdir(parents=True, exist_ok=True)
    scene.name = "LIMONAIA  /  08:13"
    scene.frame_set(958)
    scene.render.filepath = "//frames/limonaia_"
    scene.render.use_sequencer = False
    for f, s in [
        (1, "01  •  Il quaderno"),
        (69, "02  •  Colazione"),
        (194, "03  •  Ingresso"),
        (249, "04  •  Portico"),
        (334, "05  •  Giardino"),
        (449, "06  •  La fontana"),
        (501, "07  •  Passi"),
        (621, "08  •  Sotto il limone"),
        (813, "09  •  Il lago"),
        (958, "10  •  Villa"),
        (1147, "11  •  Ritorno"),
        (1247, "12  •  Soglia"),
        (1359, "13  •  Cucina"),
    ]:
        scene.timeline_markers.new(s, frame=f)
    wav = ROOT / "sound" / "film.wav"
    if wav.is_file():
        editor = scene.sequence_editor_create()
        strips = editor.strips if hasattr(editor, "strips") else editor.sequences
        strip = strips.new_sound("Limonaia • stereo 48 kHz", str(wav), 1, 1)
        strip.sound.filepath = "//" + os.path.relpath(wav, target.parent).replace(os.sep, "/")
        scene.sync_mode = "AUDIO_SYNC"
    for image in bpy.data.images:
        if image.source != "FILE" or not image.filepath:
            continue
        disk = Path(bpy.path.abspath(image.filepath)).resolve()
        if not disk.is_file():
            raise FileNotFoundError(disk)
        image.filepath_raw = "//" + os.path.relpath(disk, target.parent).replace(os.sep, "/")
    scene["Film"] = "46 s / 30 fps / 1–1380  •  Cycles"
    scene["Post"] = "src/finish.py   •   src/grade.py"
    for screen in bpy.data.screens:
        for area0 in screen.areas:
            if area0.type == "VIEW_3D":
                area0.spaces.active.region_3d.view_perspective = "CAMERA"
                area0.spaces.active.overlay.show_overlays = False
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(target), compress=True, relative_remap=False)
    log("Saved", opt.save)


def render():
    frames = []
    if opt.times:
        frames.extend([min(1380, int(round(float(t) * fps)) + 1) for t in opt.times.split(",")])
    if opt.range:
        for rr in opt.range.split(","):
            q = [int(k) for k in rr.split(":")]
            frames.extend(range(q[0], q[1] + 1, q[2] if len(q) > 2 else 1))
    folder = ROOT / ("render" if opt.exr else "preview") / opt.label
    folder.mkdir(exist_ok=True, parents=True)
    if not frames:
        return
    log("Start", len(frames), "frames")
    for i, f in enumerate(frames):
        path = folder / ("%04d.%s" % (f, "exr" if opt.exr else "png"))
        if opt.skip and path.exists() and path.stat().st_size > 12000:
            continue
        if (ROOT / "cache" / ("stop_" + opt.label)).exists():
            break
        scene.frame_set(f)
        tmp = path.with_name("tmp_" + path.name)
        scene.render.filepath = str(tmp)
        ts = time.monotonic()
        log("Rendering", path.name, "t=", (f - 1) / fps, "EV=", round(scene.view_settings.exposure, 3))
        bpy.ops.render.render(write_still=True)
        tmp.replace(path)
        log("DONE", f, "%.2f" % (time.monotonic() - ts))
