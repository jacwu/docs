"""Open-only inspection. Run in Blender 5.2 after the scene has been moved."""

import sys, bpy, os
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from walk import DURATION, fps, position
from mathutils import Vector

root = Path(bpy.data.filepath).resolve().parent
scene = bpy.context.scene
print(
    "Objects",
    len(bpy.data.objects),
    "Meshes",
    len(bpy.data.meshes),
    "Materials",
    len(bpy.data.materials),
    "Timeline marks",
    len(scene.timeline_markers),
)
assert scene.render.engine == "CYCLES"
assert (scene.frame_start, scene.frame_end, scene.render.fps) == (1, round(DURATION * fps), fps)
assert scene.camera and scene.render.use_motion_blur and not scene.render.use_sequencer
assert len(scene.timeline_markers) == 13
assets = []
bad = []
for image in list(bpy.data.images) + list(bpy.data.sounds):
    if not image.filepath:
        continue
    if getattr(image, "source", "FILE") != "FILE":
        continue
    path = Path(bpy.path.abspath(image.filepath)).resolve()
    if not (path.is_file() and image.filepath.startswith("//")):
        bad.append(image.filepath)
    assets.append(path)
print(
    "Resolved",
    len(assets),
    "external paths including",
    len(bpy.data.sounds),
    "audio mix. Errors",
    bad[:6],
)
assert not bad and len(bpy.data.sounds) == 1
assert scene.sequence_editor is not None
ed = scene.sequence_editor
strip = next(iter(ed.strips if hasattr(ed, "strips") else ed.sequences))
assert strip.frame_final_start == 1 and strip.frame_final_duration == 1380
print("Audio:", strip.sound.filepath, "frames", strip.frame_final_start, strip.frame_final_end - 1)
for f in [1, 106, 237, 349, 445, 501, 518, 626, 798, 958, 1185, 1261, 1380]:
    scene.frame_set(f)
    p, angle, fd, ev = position((f - 1) / 30)
    assert (scene.camera.location - Vector(p)).length < 1.0e-4
    assert abs(scene.camera.data.dof.focus_distance - fd) < 0.0002
    assert abs(scene.camera.rotation_quaternion.magnitude - 1.0) < 0.0002
    print(
        "Camera",
        f,
        "%02.3f°" % angle[1],
        "focus %.2f m" % fd,
        "shutter %.3f" % scene.render.motion_blur_shutter,
        flush=True,
    )
print("Project verified", flush=True)
