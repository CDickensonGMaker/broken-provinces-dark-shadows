"""Five-figure infantry comparison, rendered from each race's CURRENT blend.

Each figure is rendered at the SAME orthographic scale and the same resolution,
from its own shipped file -- never from REVIEW_LINEUP.blend, which is an
appended snapshot and goes stale the moment a race blend changes.

The bottom strip is the acceptance test Caleb asked for: the same row shrunk to
RTS thumbnail height and blown back up with nearest filtering.  Any figure that
collapses to a featureless silhouette there fails, whatever its numbers say.

    blender -b --factory-startup --python render_infantry_check.py

Writes D:\\Projects\\BP_RTS_Dark_Shadows\\production\\infantry_check.png
"""
import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import unit_lib as L                                          # noqa: E402

ROOT = r"D:\Projects\BP_RTS_Dark_Shadows"
OUT = os.path.join(ROOT, "production", "infantry_check.png")
TMP = os.path.join(os.environ.get("TEMP", "."), "bp_infantry_check")

ORTHO = 2.10          # metres of visible height -- fixed, so figures compare
# Blender applies ortho_scale to the LARGER pixel dimension, so the frame must be
# wide enough for the 1.611 m T-pose arm span or every figure loses its hands:
# visible width = ORTHO * res_x / res_y.  620/760 gives 1.71 m.
RES = (620, 760)

FIGURES = [
    ("human spearman",  "assets/models/units/human_empire/human_empire_units.blend",
     ["he_spearman_body", "he_spearman_helm", "he_spearman_spear"]),
    ("skeleton lord",   "assets/models/units/undead_army/undead_army_units.blend",
     ["ud_skeleton_body"]),
    # The REVENANT is CUT (Caleb, 2026-08-18): it read as the same unit as the
    # skeleton at battlefield distance.  It stays in the blend under the fossil law
    # but it is out of every lineup, render and export -- including this one.
    ("orc bruiser",     "assets/models/units/horde/horde_units.blend",
     ["or_bruiser_body", "or_bruiser_tusks"]),
    ("lizardman",       "assets/models/units/lizardmen/lizardmen_units.blend",
     ["lz_spearman_body", "lz_spearman_snout", "lz_spearman_tail", "lz_spearman_spear"]),
]


def render_one(blend, names, tag, azim):
    bpy.ops.wm.open_mainfile(filepath=os.path.join(ROOT, blend))
    keep = set(names)
    for o in bpy.data.objects:
        if o.type == 'MESH':
            o.hide_render = o.name not in keep
    for o in list(bpy.data.objects):
        if o.type in ('CAMERA', 'LIGHT'):
            bpy.data.objects.remove(o, do_unlink=True)
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_WORKBENCH'
    sc.display.shading.light = 'STUDIO'
    sc.display.shading.color_type = 'TEXTURE'
    sc.display.shading.show_cavity = False
    sc.render.resolution_x, sc.render.resolution_y = RES
    sc.render.film_transparent = True
    # Blender 5 defaults to AgX, which crushes flat PSX textures by about a stop
    # and makes every figure look like the dark blob you are trying to diagnose.
    sc.view_settings.view_transform = L.RENDER_VIEW_TRANSFORM
    dg = bpy.context.evaluated_depsgraph_get()
    pts = [bpy.data.objects[n].evaluated_get(dg).matrix_world @ Vector(c)
           for n in names for c in bpy.data.objects[n].bound_box]
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    ctr = Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, ORTHO / 2))
    cd = bpy.data.cameras.new("C")
    cd.type = 'ORTHO'
    cd.ortho_scale = ORTHO
    cam = bpy.data.objects.new("C", cd)
    sc.collection.objects.link(cam)
    a = math.radians(azim)
    cam.location = ctr + Vector((math.sin(a), -math.cos(a), 0)) * 6.0
    cam.rotation_euler = (ctr - cam.location).normalized().to_track_quat('-Z', 'Y').to_euler()
    sc.camera = cam
    p = os.path.join(TMP, f"{tag}.png")
    sc.render.filepath = p
    bpy.ops.render.render(write_still=True)
    return p


def main():
    from PIL import Image, ImageDraw
    os.makedirs(TMP, exist_ok=True)
    shots = {}
    for i, (label, blend, names) in enumerate(FIGURES):
        for view, az in (("front", 0), ("q34", 40)):
            shots[(i, view)] = render_one(blend, names, f"{i}_{view}", az)

    W, H = RES
    pad, header, foot = 8, 30, 3*(3*96+16)+40
    sheet = Image.new("RGB", (len(FIGURES) * (W + pad) + pad, header + 2 * H + foot + 3 * pad),
                      (58, 58, 64))
    d = ImageDraw.Draw(sheet)
    for i, (label, _, _) in enumerate(FIGURES):
        x = pad + i * (W + pad)
        d.text((x + 6, 8), f"{i+1}. {label}", fill=(235, 235, 235))
        for r, view in enumerate(("front", "q34")):
            im = Image.open(shots[(i, view)]).convert("RGBA")
            sheet.paste(im, (x, header + r * (H + pad)), im)

    # --- the squint test: each figure shrunk to RTS thumbnail height on its own
    #     (shrinking the whole assembled row instead makes every figure a few
    #     pixels wide and tests nothing)
    crops = []
    for i in range(len(FIGURES)):
        im = Image.open(shots[(i, "front")]).convert("RGBA")
        bb = im.getbbox()
        crops.append(im.crop(bb))
    y = header + 2 * (H + pad) + pad
    for k, px in enumerate((96, 64, 44)):
        x = pad + 130
        for c in crops:
            s = c.resize((max(1, int(c.width * px / c.height)), px), Image.LANCZOS)
            s = s.resize((s.width * 3, s.height * 3), Image.NEAREST)
            sheet.paste(s.convert("RGB"), (x, y + (3 * 96 - s.height) // 2), s)
            x += s.width + 14
        d.text((pad, y + 140), f"{px} px", fill=(210, 210, 210))
        y += 3 * 96 + 16
    d.text((pad, y + 6),
           "SQUINT TEST: any figure that collapses to a featureless silhouette fails.",
           fill=(230, 210, 160))
    sheet.save(OUT)
    print("wrote", OUT, sheet.size)


if __name__ == "__main__":
    main()
