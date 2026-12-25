import os, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from core import *
from shade import *
from film import *


def main():
    clean()
    config()
    palette()
    lighting()
    if part("villa"):
        import villa

        villa.build()
    if part("garden"):
        import garden

        garden.build()
    if part("tree"):
        import tree

        tree.build()
    if part("plants"):
        import plants

        plants.build()
    if part("vines"):
        import vines

        vines.build()
    if part("inside"):
        import inside

        inside.build()
    flush()
    camera()
    bpy.context.view_layer.update()
    gc.collect()
    log(
        "Scene",
        len(bpy.data.objects),
        "objects",
        len(bpy.data.materials),
        "materials",
        sum(len(m.polygons) for m in bpy.data.meshes),
        "base faces",
    )
    save()
    render()


if __name__ == "__main__":
    main()
