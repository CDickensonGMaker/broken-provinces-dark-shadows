"""Render the SHIPPED GLBs -- reimported from disk, nothing else in the scene.

    blender -b --factory-startup --python render_export_check.py -- [key ...]

A renders-show-the-shipping-state check: the figure that appears here came out of
`assets/models/units/export/`, through the glTF importer, with its own embedded
atlas.  Numbers cannot see a knight whose legs are in T-pose while his armour is
astride the horse -- that defect shipped through a rest-bind check reading
0.0004 mm, and a picture is what would have caught it in ten seconds.

Blender 5 renders through AgX by default and it crushes flat PSX textures by
about a stop; `view_transform` is forced to Standard (unit_lib.RENDER_VIEW_TRANSFORM).
"""
import math
import os
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = r"D:\Projects\BP_RTS_Dark_Shadows"
sys.path.insert(0, HERE)
import unit_lib as L                                                  # noqa: E402

EXPORT = os.path.join(ROOT, "assets", "models", "units", "export")
OUT = os.path.join(ROOT, "production", "export_check")
#: the body's front is -Y (unit_lib.BODY_FRONT_AXIS), and the reimported GLB is
#: back in Blender space, so az 0 puts the camera in FRONT of the man.  The first
#: pass had this backwards and labelled his spine "front".
VIEWS = (("front", 0, 8), ("q34", 35, 12), ("side", 90, 8), ("back", 180, 8))


def render_one(path, out_prefix):
    bpy.ops.wm.read_homefile(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=path)
    meshes = [o for o in bpy.data.objects
              if o.type == 'MESH' and o.name.split(".")[0] != "Icosphere"]
    for o in bpy.data.objects:
        if o.type == 'ARMATURE' or o.name.split(".")[0] == "Icosphere":
            o.hide_render = True
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_WORKBENCH'
    sc.display.shading.light = 'STUDIO'
    sc.display.shading.color_type = 'TEXTURE'
    sc.display.shading.show_cavity = True
    sc.view_settings.view_transform = L.RENDER_VIEW_TRANSFORM
    sc.render.film_transparent = False
    sc.render.resolution_x, sc.render.resolution_y = 520, 760
    if sc.world:
        sc.world.color = (0.32, 0.33, 0.36)

    pts = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    ctr = (lo + hi) / 2
    span = max(hi.x - lo.x, hi.y - lo.y, hi.z - lo.z)
    made = []
    for label, az, el in VIEWS:
        cd = bpy.data.cameras.new("C")
        cd.type = 'ORTHO'
        cd.ortho_scale = span * 1.12
        cam = bpy.data.objects.new("C", cd)
        sc.collection.objects.link(cam)
        a, e = math.radians(az), math.radians(el)
        cam.location = ctr + Vector((math.sin(a) * math.cos(e),
                                     -math.cos(a) * math.cos(e),
                                     math.sin(e))) * (span * 3.0)
        cam.rotation_euler = (ctr - cam.location).normalized().to_track_quat('-Z', 'Y').to_euler()
        sc.camera = cam
        sc.render.filepath = "%s_%s.png" % (out_prefix, label)
        bpy.ops.render.render(write_still=True)
        made.append(sc.render.filepath)
        bpy.data.objects.remove(cam, do_unlink=True)
    print("  %-18s bbox %.3f x %.3f x %.3f m" % (
        os.path.basename(path), hi.x - lo.x, hi.y - lo.y, hi.z - lo.z))
    return made


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    os.makedirs(OUT, exist_ok=True)
    files = sorted(f for f in os.listdir(os.path.join(EXPORT, "human"))
                   if f.endswith(".glb"))
    if argv:
        files = [f for f in files if os.path.splitext(f)[0] in argv]
    for f in files:
        render_one(os.path.join(EXPORT, "human", f),
                   os.path.join(OUT, os.path.splitext(f)[0]))
    print("renders -> %s" % OUT)


if __name__ == "__main__":
    main()
