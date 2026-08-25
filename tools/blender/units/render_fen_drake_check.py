"""The fen-drake beside the human horse at ONE scale, for Caleb's eye.

    blender -b --factory-startup --python render_fen_drake_check.py

-> D:\\Projects\\BP_RTS_Dark_Shadows\\production\\fen_drake_check.png

THE OUTLINE DIFFERENCE IS THE ACCEPTANCE, so both animals are rendered at the
same orthographic scale on the same ground line and never cropped to fit -- a
sheet that normalises each animal to the frame is a sheet that hides the only
thing this asset had to achieve.  research 3.5: "Two horses of different
absolute size look identical when they are never side by side.  The drake needs
an outline element the horse does not have."

Each animal is loaded FROM ITS OWN SHIPPING BLEND, isolated to its export set.
The bottom strip is the acceptance instrument at 96 / 64 / 44 px of height.
"""
import math
import os
import sys

import bpy
from mathutils import Euler, Quaternion, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import unit_lib as L                                          # noqa: E402  (PIL)

ROOT = r"D:\Projects\BP_RTS_Dark_Shadows"
MOUNTS = r"D:\Projects\Asset COllector\mounts"
OUT = os.path.join(ROOT, "production", "fen_drake_check.png")
TMP = os.path.join(os.environ.get("TEMP", "."), "bp_drake_check")

#: metres of visible HEIGHT.  The drake is 5.59 m nose-to-tail, so the frame is
#: driven by length, not height -- the width is ORTHO * res_x / res_y.
ORTHO = 2.30
RES = (820, 480)

ANIMALS = [
    ("HUMAN HORSE  (the ur-donor)", os.path.join(MOUNTS, "bp_mounts_rig4.blend"),
     "horse", "horse_rig", "shipping, 690 tris"),
    ("FEN-DRAKE  (lizardmen)", os.path.join(MOUNTS, "bp_mounts_drake.blend"),
     "fen_drake", "drake_rig", "built 8/24, 678 tris"),
]
ROWS = (("SIDE", 90), ("FRONT", 0), ("3/4", 40))
CLIP, CLIP_FRAC = "Idle", 0.5


def load(blend, mesh_name, arm_name):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    with bpy.data.libraries.load(blend, link=False) as (src, dst):
        dst.objects = list(src.objects)
        dst.actions = list(src.actions)
    for o in dst.objects:
        if o and not o.users_collection:
            bpy.context.scene.collection.objects.link(o)
    bpy.context.view_layer.update()
    mesh = bpy.data.objects[mesh_name]
    arm = bpy.data.objects[arm_name]
    for o in bpy.data.objects:
        if o.type == 'MESH':
            o.hide_render = o.name != mesh_name
    return mesh, arm


def pose_idle(arm):
    act = bpy.data.actions.get(CLIP)
    if not act:
        return None
    ad = arm.animation_data or arm.animation_data_create()
    ad.action = act
    # Blender 5 actions are SLOTTED: bind every time, or the rig plays its rest
    # pose while every read says the action is assigned.
    if act.slots:
        ad.action_slot = act.slots[0]
    f0, f1 = (int(v) for v in act.frame_range)
    fr = int(f0 + (f1 - f0) * CLIP_FRAC)
    bpy.context.scene.frame_set(fr)
    bpy.context.view_layer.update()
    return fr


def facts(mesh, arm):
    dg = bpy.context.evaluated_depsgraph_get()
    ev = mesh.evaluated_get(dg)
    me = ev.to_mesh()
    co = [ev.matrix_world @ v.co for v in me.vertices]
    ev.to_mesh_clear()
    tris = sum(len(p.vertices) - 2 for p in mesh.data.polygons)
    return dict(
        lo=Vector((min(c.x for c in co), min(c.y for c in co), min(c.z for c in co))),
        hi=Vector((max(c.x for c in co), max(c.y for c in co), max(c.z for c in co))),
        tris=tris, verts=len(mesh.data.vertices),
        scale=arm.scale.x, bones=len(arm.data.bones))


def render_one(blend, mesh_name, arm_name, tag):
    mesh, arm = load(blend, mesh_name, arm_name)
    fr = pose_idle(arm)
    f = facts(mesh, arm)
    for o in list(bpy.data.objects):
        if o.type in ('CAMERA', 'LIGHT'):
            bpy.data.objects.remove(o, do_unlink=True)
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_WORKBENCH'
    sc.display.shading.light = 'STUDIO'
    sc.display.shading.color_type = 'TEXTURE'
    sc.display.shading.show_cavity = False
    # a flat PSX asset lit with a specular lobe reads as a different colour than
    # it ships as -- measured 3x on the lizardman's pavise
    if hasattr(sc.display.shading, "show_specular_highlight"):
        sc.display.shading.show_specular_highlight = False
    sc.render.resolution_x, sc.render.resolution_y = RES
    sc.render.film_transparent = True
    sc.view_settings.view_transform = 'Standard'

    out = {}
    for label, az in ROWS:
        ctr = Vector(((f["lo"].x + f["hi"].x) / 2, (f["lo"].y + f["hi"].y) / 2,
                      ORTHO / 2))
        cd = bpy.data.cameras.new("C")
        cd.type = 'ORTHO'
        cd.ortho_scale = ORTHO * RES[0] / RES[1]
        cam = bpy.data.objects.new("C", cd)
        sc.collection.objects.link(cam)
        a = math.radians(az)
        cam.location = ctr + Vector((math.sin(a), -math.cos(a), 0.18)) * 12.0
        cam.rotation_euler = (ctr - cam.location).normalized().to_track_quat(
            '-Z', 'Y').to_euler()
        sc.camera = cam
        p = os.path.join(TMP, f"{tag}_{label.replace('/', '')}.png")
        sc.render.filepath = p
        bpy.ops.render.render(write_still=True)
        bpy.data.objects.remove(cam, do_unlink=True)
        out[label] = p
    return out, f, fr


def main():
    from PIL import Image, ImageDraw
    os.makedirs(TMP, exist_ok=True)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    shots, fx = {}, {}
    for i, (label, blend, mn, an, note) in enumerate(ANIMALS):
        shots[i], fx[i], fr = render_one(blend, mn, an, str(i))
        fx[i]["frame"] = fr
        print(f"  {label}: {fx[i]['tris']} tris, scale {fx[i]['scale']:.6f}, "
              f"{CLIP} f{fr}")

    W, H = RES
    pad, gut, head = 8, 62, 104
    cols, rows = len(ANIMALS), len(ROWS)
    sq_h = 3 * 96 + 26
    foot = 100
    sheet_w = gut + cols * (W + pad) + pad
    sheet_h = head + rows * (H + 20) + 26 + sq_h + foot
    sheet = Image.new("RGB", (sheet_w, sheet_h), (46, 52, 44))
    d = ImageDraw.Draw(sheet)
    d.text((pad, 6), "BROKEN PROVINCES -- THE FEN-DRAKE, beside the ur-donor "
                     "horse", fill=(238, 240, 214))
    d.text((pad, 20), f"ONE orthographic scale ({ORTHO:.2f} m of visible height), "
                      f"one ground line, neither animal cropped to fit.  "
                      f"THE OUTLINE DIFFERENCE IS THE ACCEPTANCE.",
           fill=(184, 194, 178))
    d.text((pad, 33), "Both loaded from their own shipping blend and posed on "
                      f"their own `{CLIP}` clip at the same fraction of it.",
           fill=(184, 194, 178))
    d.text((pad, 46), "research 3.5: 3/5 leg, 1.45x track, 1.20x barrel, level "
                      "neck, wedge head, a tail 1.1x the body carried at HOCK "
                      "height, 7 dorsal scutes.  NO BARDING, at any tier.",
           fill=(206, 200, 150))

    for i, (label, _b, _m, _a, note) in enumerate(ANIMALS):
        x = gut + i * (W + pad)
        f = fx[i]
        sz = f["hi"] - f["lo"]
        d.text((x + 4, head - 26), f"{label}   ({note})", fill=(246, 238, 198))
        d.text((x + 4, head - 13),
               f"{f['tris']} tris / {f['verts']} verts / {f['bones']} bones   |   "
               f"W {sz.x:.3f}  L {sz.y:.3f}  H {sz.z:.3f} m   |   object scale "
               f"{f['scale']:.6f}", fill=(168, 178, 172))
    for r, (label, _az) in enumerate(ROWS):
        y = head + r * (H + 20)
        d.text((pad, y + H // 2 - 4), label, fill=(206, 208, 200))
        for i in range(cols):
            im = Image.open(shots[i][label]).convert("RGBA")
            sheet.paste(im, (gut + i * (W + pad), y), im)

    y = head + rows * (H + 20) + 4
    d.text((pad, y), "SQUINT TEST -- the acceptance instrument.  Each animal "
                     "cropped to its own bbox and shrunk to the stated pixel "
                     "HEIGHT, nearest-upscaled 2x.", fill=(232, 216, 156))
    y += 26
    crops = []
    for i in range(cols):
        for label in ("SIDE", "3/4"):
            c = Image.open(shots[i][label]).convert("RGBA")
            crops.append((f"{ANIMALS[i][0].split()[0].lower()} {label.lower()}",
                          c.crop(c.getbbox())))
    band = (sq_h - 6) // 3
    for k, px in enumerate((96, 64, 44)):
        yy = y + k * band
        d.text((pad, yy + band // 2 - 4), f"{px} px", fill=(218, 218, 218))
        x = gut
        for name, c in crops:
            s = c.resize((max(1, int(c.width * px / c.height)), px), Image.LANCZOS)
            s = s.resize((s.width * 2, s.height * 2), Image.NEAREST)
            sheet.paste(s.convert("RGB"), (x, yy + (band - s.height) // 2), s)
            if k == 0:
                d.text((x, yy - 11), name, fill=(158, 168, 160))
            x += max(s.width, 60) + 24
    sheet.save(OUT)
    print("wrote", OUT, sheet.size)


if __name__ == "__main__":
    main()
