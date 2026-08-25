"""A filmstrip per clip, so an animation can be judged without opening Blender.

    blender -b --factory-startup --python render_anim_strip.py -- spearman production/anim_strips.png

Six evenly-spaced frames across each clip at the RTS three-quarter angle, plus the
44 px squint row -- an animation that only reads at full size does not read.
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

A = sys.argv[sys.argv.index("--") + 1:]
UNIT = A[0] if A else "spearman"
OUT = os.path.join(ROOT, A[1] if len(A) > 1 else r"production\anim_strips.png")
BLEND = os.path.join(ROOT, r"assets\models\units\human_empire\human_empire_units.blend")
CELL, SHOTS, SQUINT = (250, 340), 6, 44
AZ, EL = 38.0, 14.0

bpy.ops.wm.open_mainfile(filepath=BLEND)
cfg = L.load_config(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                 "configs", [f for f in os.listdir(
                                     os.path.join(os.path.dirname(os.path.abspath(__file__)), "configs"))
                                     if f.endswith("_%s.json" % UNIT)][0]), ROOT)
# `weapons` is a THIRD way a config can name a held object -- the blueprint
# spearman uses it, and leaving it out rendered an unarmed man swinging at air.
names = ([cfg["body"]] + list(cfg.get("extra_meshes", []))
         + ([cfg["helm"]["name"]] if cfg.get("helm") else [])
         + [g["name"] for g in cfg.get("gear_import", [])]
         + [g["name"] for g in cfg.get("gear", [])]
         + [w if isinstance(w, str) else w.get("name")
            for w in cfg.get("weapons", [])]
         + [n for n, _ in L.armour_pieces(cfg)])
names = [n for n in names if n]
names = [n for i, n in enumerate(names) if n not in names[:i] and n in bpy.data.objects]
arm = bpy.data.objects[cfg["armature"]]
arm.animation_data_create()

for o in bpy.data.objects:
    if o.type == 'MESH':
        o.hide_render = o.name not in set(names)
for o in list(bpy.data.objects):
    if o.type in ('CAMERA', 'LIGHT'):
        bpy.data.objects.remove(o, do_unlink=True)
sc = bpy.context.scene
sc.render.engine = 'BLENDER_WORKBENCH'
sc.display.shading.light = 'STUDIO'
sc.display.shading.color_type = 'TEXTURE'
sc.display.shading.show_cavity = False
sc.render.film_transparent = True
sc.view_settings.view_transform = L.RENDER_VIEW_TRANSFORM
sc.render.resolution_x, sc.render.resolution_y = CELL
# FRAME THE WEAPON TOO, up to a cap.  Framing only the figure cropped a
# horizontally-carried spear clean out of the picture -- which is exactly the
# thing being reviewed.  The cap stops a 3.2 m lance shrinking the man to a dot.
dg0 = bpy.context.evaluated_depsgraph_get()
allpts = []
for n in names:
    o = bpy.data.objects[n]
    allpts += [o.evaluated_get(dg0).matrix_world @ Vector(c) for c in o.bound_box]
need = max(max(p.z for p in allpts) - min(p.z for p in allpts),
           (max(p.y for p in allpts) - min(p.y for p in allpts)) * CELL[1] / CELL[0],
           (max(p.x for p in allpts) - min(p.x for p in allpts)) * CELL[1] / CELL[0])
cd = bpy.data.cameras.new("c"); cd.type = 'ORTHO'
cd.ortho_scale = max(2.45, min(3.6, need * 1.12))
cam = bpy.data.objects.new("c", cd); sc.collection.objects.link(cam); sc.camera = cam
cx = arm.location.x
a, e = math.radians(AZ), math.radians(EL)
d = 8.0
cam.location = Vector((cx + d * math.sin(a) * math.cos(e), -d * math.cos(a) * math.cos(e),
                       1.0 + d * math.sin(e)))
cam.rotation_euler = Euler((math.radians(90) - e, 0, a), 'XYZ')

ONLY = [a_ for a_ in A[2:]] if len(A) > 2 else None
clips = [a_ for a_ in bpy.data.actions if a_.name.startswith("HE_")]
if ONLY:
    clips = [a_ for a_ in clips if a_.name in ONLY]
    clips.sort(key=lambda x: ONLY.index(x.name))
else:
    clips.sort(key=lambda x: x.name)
assert clips, "no HE_ clips matched %s" % (ONLY,)
tmp = os.path.join(os.environ.get("TEMP", "."), "bp_anim")
os.makedirs(tmp, exist_ok=True)
rows = []
for act in clips:
    arm.animation_data.action = act
    if getattr(arm.animation_data, "action_slot", None) is None and act.slots:
        arm.animation_data.action_slot = act.slots[0]
    f0, f1 = [int(v) for v in act.frame_range]
    shots = []
    for i in range(SHOTS):
        f = int(round(f0 + (f1 - f0) * i / float(SHOTS - 1)))
        sc.frame_set(f)
        p = os.path.join(tmp, "%s_%03d.png" % (act.name, f))
        sc.render.filepath = p
        bpy.ops.render.render(write_still=True)
        shots.append((f, p))
    rows.append((act.name, f0, f1, shots))

from PIL import Image, ImageDraw
PAD, HDR, LAB = 8, 22, 14
W = PAD + SHOTS * (CELL[0] + PAD)
rowh = HDR + CELL[1] + LAB + SQUINT + PAD
H = PAD + len(rows) * rowh
sheet = Image.new("RGB", (W, H), (34, 34, 38))
d_ = ImageDraw.Draw(sheet)
for r, (nm, f0, f1, shots) in enumerate(rows):
    y = PAD + r * rowh
    d_.rectangle([0, y, W, y + HDR - 4], fill=(56, 56, 68))
    d_.text((PAD, y + 4), "%s    frames %d-%d @ %d fps" % (nm, f0, f1, sc.render.fps),
            fill=(255, 226, 150))
    for c, (f, p) in enumerate(shots):
        x = PAD + c * (CELL[0] + PAD)
        im = Image.open(p).convert("RGBA")
        bg = Image.new("RGBA", im.size, (78, 82, 92, 255))
        flat = Image.alpha_composite(bg, im).convert("RGB")
        sheet.paste(flat, (x, y + HDR))
        d_.text((x + 2, y + HDR + CELL[1] + 1), "f%d" % f, fill=(226, 226, 210))
        sq = flat.resize((int(SQUINT * CELL[0] / CELL[1]), SQUINT), Image.LANCZOS)
        sheet.paste(sq, (x + 2, y + HDR + CELL[1] + LAB))
sheet.save(OUT)
print("WROTE", OUT, sheet.size, "|", len(rows), "clips x", SHOTS, "frames")
