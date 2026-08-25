"""One row, several units, all frozen at the SAME beat of a clip.

    blender -b --factory-startup --python render_pose_row.py -- out.png unit:clip:frame [...]

Built because Caleb kept asking to see "the long arm units" and the per-unit strip
tool answers a different question: it shows ONE unit across time.  Comparing how
six different men hold six different poles at the same instant needs them side by
side at the same frame, which is what this does.
"""
import math
import os
import sys

import bpy
from mathutils import Vector, Euler

ROOT = r"D:\Projects\BP_RTS_Dark_Shadows"
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, r"tools\blender\pylibs"))
import unit_lib as L                                                  # noqa: E402

BLEND = os.path.join(ROOT, r"assets\models\units\human_empire\human_empire_units.blend")
CFG_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "configs")
A = sys.argv[sys.argv.index("--") + 1:]
OUT = os.path.join(ROOT, A[0])
JOBS = [x.split(":") for x in A[1:]]
CELL, SQUINT = (330, 470), 44
AZ, EL = 38.0, 12.0

bpy.ops.wm.open_mainfile(filepath=BLEND)
cfgs = {}
for f in sorted(os.listdir(CFG_DIR), key=lambda s: int(s.split("_")[0])):
    if f.endswith(".json"):
        c = L.load_config(os.path.join(CFG_DIR, f), ROOT)
        cfgs[c["name"].replace("human_", "")] = c

sc = bpy.context.scene
sc.render.engine = 'BLENDER_WORKBENCH'
sc.display.shading.light = 'STUDIO'
sc.display.shading.color_type = 'TEXTURE'
sc.display.shading.show_cavity = False
sc.render.film_transparent = True
sc.view_settings.view_transform = L.RENDER_VIEW_TRANSFORM
sc.render.resolution_x, sc.render.resolution_y = CELL
for o in list(bpy.data.objects):
    if o.type in ('CAMERA', 'LIGHT'):
        bpy.data.objects.remove(o, do_unlink=True)
cd = bpy.data.cameras.new("c"); cd.type = 'ORTHO'
cam = bpy.data.objects.new("c", cd); sc.collection.objects.link(cam); sc.camera = cam

tmp = os.path.join(os.environ.get("TEMP", "."), "bp_poserow")
os.makedirs(tmp, exist_ok=True)
tiles = []
for unit, clip, frame in JOBS:
    cfg = cfgs[unit]
    names = ([cfg["body"]] + list(cfg.get("extra_meshes", []))
             + ([cfg["helm"]["name"]] if cfg.get("helm") else [])
             + [g["name"] for g in cfg.get("gear_import", [])]
             + [g["name"] for g in cfg.get("gear", [])]
             + [w for w in cfg.get("weapons", {})]
             + [n for n, _ in L.armour_pieces(cfg)])
    names = [n for i, n in enumerate(names) if n and n not in names[:i] and n in bpy.data.objects]
    arm = bpy.data.objects[cfg["armature"]]
    act = bpy.data.actions[clip]
    arm.animation_data_create(); arm.animation_data.action = act
    if getattr(arm.animation_data, "action_slot", None) is None and act.slots:
        arm.animation_data.action_slot = act.slots[0]
    sc.frame_set(int(frame))
    for o in bpy.data.objects:
        if o.type == 'MESH':
            o.hide_render = o.name not in set(names)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    pts = []
    for n in names:
        o = bpy.data.objects[n]
        pts += [o.evaluated_get(dg).matrix_world @ Vector(c) for c in o.bound_box]
    cx = (min(p.x for p in pts) + max(p.x for p in pts)) / 2
    cz = (min(p.z for p in pts) + max(p.z for p in pts)) / 2
    a, e = math.radians(AZ), math.radians(EL)
    need = max(max(p.z for p in pts) - min(p.z for p in pts),
               (max(p.x for p in pts) - min(p.x for p in pts)) * CELL[1] / CELL[0],
               (max(p.y for p in pts) - min(p.y for p in pts)) * CELL[1] / CELL[0])
    cd.ortho_scale = max(2.4, min(3.8, need * 1.10))
    d = 9.0
    cam.location = Vector((cx + d * math.sin(a) * math.cos(e), -d * math.cos(a) * math.cos(e),
                           cz + d * math.sin(e)))
    cam.rotation_euler = Euler((math.radians(90) - e, 0, a), 'XYZ')
    p = os.path.join(tmp, "%s.png" % unit)
    sc.render.filepath = p
    bpy.ops.render.render(write_still=True)
    tiles.append((unit, clip, frame, p))

from PIL import Image, ImageDraw
PAD, LAB = 8, 26
W = PAD + len(tiles) * (CELL[0] + PAD)
H = PAD + LAB + CELL[1] + LAB + SQUINT + PAD
sheet = Image.new("RGB", (W, H), (34, 34, 38))
d_ = ImageDraw.Draw(sheet)
for i, (unit, clip, frame, p) in enumerate(tiles):
    x = PAD + i * (CELL[0] + PAD)
    d_.text((x + 2, 6), unit, fill=(255, 226, 150))
    im = Image.open(p).convert("RGBA")
    bg = Image.new("RGBA", im.size, (78, 82, 92, 255))
    flat = Image.alpha_composite(bg, im).convert("RGB")
    sheet.paste(flat, (x, PAD + LAB))
    d_.text((x + 2, PAD + LAB + CELL[1] + 4), "%s  f%s" % (clip, frame), fill=(226, 226, 210))
    sq = flat.resize((int(SQUINT * CELL[0] / CELL[1]), SQUINT), Image.LANCZOS)
    sheet.paste(sq, (x + 2, PAD + LAB + CELL[1] + LAB))
sheet.save(OUT)
print("WROTE", OUT, sheet.size, "|", len(tiles), "units at one beat")
