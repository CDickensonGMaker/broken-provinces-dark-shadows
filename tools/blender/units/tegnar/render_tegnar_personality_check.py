"""HIS EYE on the Tegnar personality layer -- foot and mounted, one sheet.

    blender -b --factory-startup --python render_tegnar_personality_check.py

Both blends are opened FROM DISK, so this shows what shipped and not what a build
script had in memory.

THE SHEET SHOWS THE SHIPPING STATE.  The foot blend carries the t1 head wrap, the
t3 slabs and the two look-variant bodies as well as the t2 line trooper, and a
render of everything at once is a render of nothing.  Only the objects
`34_tegnar_umen_rider.json` actually names -- body plus its nine extras -- are
visible; every other mesh is hidden for render AND viewport.

HIS CLIP IS ON THE SHEET NEXT TO THE DERIVED ONE, at the same cycle phases, same
camera, same light, on the same figure.  The only thing that differs between rows
4 and 5 is the animation, which is the only way to look at a personality layer
and see the personality rather than the model.

The bottom strip of every row is the 44 px squint: an RTS silhouette is what a
player actually gets, and anything that does not survive 44 px is not on the board.
"""
import json
import math
import os
import sys

import bpy
from mathutils import Euler, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
ROOT = r"D:\Projects\BP_RTS_Dark_Shadows"
sys.path.insert(0, os.path.join(ROOT, r"tools\blender\pylibs"))
import unit_lib as L                                                    # noqa: E402

TG = os.path.join(ROOT, r"assets\models\units\tegnar\tegnar_units.blend")
CAV = os.path.join(ROOT, r"assets\models\units\tegnar\tegnar_cavalry_umen_rider.blend")
HE = os.path.join(ROOT, r"assets\models\units\human_empire\human_empire_units.blend")
CFG = os.path.join(os.path.dirname(HERE), "configs", "34_tegnar_umen_rider.json")
OUT = os.path.join(ROOT, r"production\tegnar_personality_check.png")
REPORT = os.path.join(ROOT, r"production\tegnar_personality_report.json")

RIG = "PSXRig_tegnar"
CELL, SHOTS, SQUINT = (210, 290), 6, 44
AZ, EL = 38.0, 14.0

FOOT_ROWS = [
    ("TG_shoulder_idle   the shipping IDLE -- sabre SHOULDERED (static pose, "
     "his own signed carry)", "TG_shoulder_idle", None),
    ("TG_sword_idle      the GUARD idle, mass retime x1.2750", "TG_sword_idle", None),
    ("TG_sword_walk      mass retime x1.2750  (stride 1.398 m, 1.375 s, "
     "1.017 m/s)", "TG_sword_walk", None),
    ("HUMAN EMPIRE  HE_sword_attack   HIS CLIP, UNCHANGED  <- compare with the "
     "row below", "HE_sword_attack", HE),
    ("TG_sword_attack    PLANTED FEET (drift 0.000000 mm) + POWER WARP: slow "
     "gather, strike x1.49 of uniform, controlled settle", "TG_sword_attack", None),
]
CAV_ROWS = [
    ("TG_cav_carry       MOUNTED CARRY -- sabre shouldered, unhurried head/torso; "
     "his rein arm and seat untouched", "TG_cav_carry"),
    ("TG_cav_carry_b     MOUNTED CARRY VARIANT -- sabre carried low (HE_sword_idle "
     "f130, picked by measurement)", "TG_cav_carry_b"),
    ("TG_CAV_BEAT_tegnar_umen_rider_rider   the strike, same power warp",
     "TG_CAV_BEAT_tegnar_umen_rider_rider"),
]


def setup(sc):
    sc.render.engine = 'BLENDER_WORKBENCH'
    sh = sc.display.shading
    sh.light = 'STUDIO'
    sh.color_type = 'TEXTURE'
    sh.show_cavity = False
    sh.show_specular_highlight = False
    sc.render.film_transparent = True
    sc.render.resolution_x, sc.render.resolution_y = CELL
    sc.render.resolution_percentage = 100
    try:
        sc.view_settings.view_transform = L.RENDER_VIEW_TRANSFORM
    except Exception:                                                   # noqa: BLE001
        sc.view_settings.view_transform = 'Standard'


def fit_camera(sc, keep, pad=1.14):
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    pts = []
    for n in keep:
        o = bpy.data.objects[n]
        pts += [o.evaluated_get(dg).matrix_world @ Vector(c) for c in o.bound_box]
    lo = Vector([min(p[i] for p in pts) for i in range(3)])
    hi = Vector([max(p[i] for p in pts) for i in range(3)])
    ctr = (lo + hi) * 0.5
    need = max(hi.z - lo.z, (hi.x - lo.x) * CELL[1] / CELL[0],
               (hi.y - lo.y) * CELL[1] / CELL[0])
    for o in list(bpy.data.objects):
        if o.type in ('CAMERA', 'LIGHT'):
            bpy.data.objects.remove(o, do_unlink=True)
    cd = bpy.data.cameras.new("c")
    cd.type = 'ORTHO'
    cd.ortho_scale = need * pad
    cd.clip_start, cd.clip_end = 0.01, 200.0
    cam = bpy.data.objects.new("c", cd)
    sc.collection.objects.link(cam)
    sc.camera = cam
    a, e = math.radians(AZ), math.radians(EL)
    d = max(12.0, need * 4.0)
    cam.location = Vector((ctr.x + d * math.sin(a) * math.cos(e),
                           ctr.y - d * math.cos(a) * math.cos(e),
                           ctr.z + d * math.sin(e)))
    cam.rotation_euler = Euler((math.radians(90) - e, 0, a), 'XYZ')
    return cam


def play(arm, act):
    ad = arm.animation_data or arm.animation_data_create()
    ad.action = act
    if act is None:
        return
    slots = [s for s in (getattr(act, "slots", []) or [])
             if getattr(s, "target_id_type", "OBJECT") == 'OBJECT']
    if slots:
        ad.action_slot = slots[0]


def shoot(sc, arm, rows, tmp):
    out = []
    for label, name, extra in rows:
        act = bpy.data.actions[name]
        play(arm, act)
        f0, f1 = (int(round(v)) for v in act.frame_range)
        shots = []
        for i in range(SHOTS):
            u = i / float(SHOTS - 1)
            f = int(round(f0 + (f1 - f0) * u))
            sc.frame_set(f)
            bpy.context.view_layer.update()
            p = os.path.join(tmp, "%s_%03d.png" % (name, f))
            sc.render.filepath = p
            bpy.ops.render.render(write_still=True)
            shots.append((u, f, p))
        play(arm, None)
        out.append((label, name, f0, f1, shots))
    return out


def main():
    cfg = json.load(open(CFG, encoding="utf-8"))
    tmp = os.path.join(os.environ.get("TEMP", "."), "bp_tg_personality")
    os.makedirs(tmp, exist_ok=True)

    # ---------------------------------------------------------- foot ------
    bpy.ops.wm.open_mainfile(filepath=TG)
    keep = set([cfg["body"]] + cfg["extra_meshes"])
    hidden = []
    for o in bpy.data.objects:
        if o.type == 'MESH':
            o.hide_render = o.hide_viewport = o.name not in keep
            if o.name not in keep:
                hidden.append(o.name)
    print("[shipping set] %d shown: %s" % (len(keep), sorted(keep)))
    print("[hidden, not the t2 line trooper] %s" % sorted(hidden))
    arm = bpy.data.objects[RIG]
    arm.hide_viewport = arm.hide_render = False       # or nothing evaluates
    arm.data.pose_position = 'POSE'
    arm.animation_data_create()
    with bpy.data.libraries.load(HE, link=False) as (src, dst):
        dst.actions = sorted({n for _, n, b in FOOT_ROWS if b == HE})
    for o in [o for o in bpy.data.objects if o.type == 'ARMATURE' and o is not arm]:
        bpy.data.objects.remove(o, do_unlink=True)    # libraries.load drags rigs
    sc = bpy.context.scene
    setup(sc)
    fit_camera(sc, keep)
    rows = shoot(sc, arm, FOOT_ROWS, tmp)

    # ------------------------------------------------------- mounted ------
    bpy.ops.wm.open_mainfile(filepath=CAV)
    arm = bpy.data.objects[RIG]
    arm.hide_viewport = arm.hide_render = False
    arm.data.pose_position = 'POSE'
    arm.animation_data_create()
    sc = bpy.context.scene
    setup(sc)
    fit_camera(sc, [o.name for o in bpy.data.objects if o.type == 'MESH'])
    rows += shoot(sc, arm, [(a, b, None) for a, b in CAV_ROWS], tmp)

    # --------------------------------------------------------- sheet ------
    from PIL import Image, ImageDraw
    PAD, HDR, LAB = 8, 22, 14
    W = PAD + SHOTS * (CELL[0] + PAD)
    rowh = HDR + CELL[1] + LAB + SQUINT + PAD
    H = PAD + len(rows) * rowh + 44
    sheet = Image.new("RGB", (W, H), (34, 34, 38))
    dd = ImageDraw.Draw(sheet)
    dd.text((PAD, 5), "TEGNAR PERSONALITY LAYER -- the orc POWER treatment "
                      "without the orc hunch or the war cry; mounted, confident "
                      "one-handed horsemanship.", fill=(255, 226, 150))
    dd.text((PAD, 20), "Same figure, same camera, same light in every row; only "
                       "the CLIP differs.  Bottom strip of each row is the 44 px "
                       "read.  Rows 4 and 5 are HIS attack against the derived one.",
            fill=(200, 200, 190))
    for r, (label, nm, f0, f1, shots) in enumerate(rows):
        y = 44 + PAD + r * rowh
        mounted = nm.startswith("TG_cav") or nm.startswith("TG_CAV")
        human = nm.startswith("HE_")
        dd.rectangle([0, y, W, y + HDR - 4],
                     fill=(70, 56, 44) if human else
                          ((44, 56, 70) if mounted else (48, 60, 48)))
        dd.text((PAD, y + 4), "%s    %d frames @ %d fps"
                % (label, f1 - f0 + 1, sc.render.fps), fill=(255, 226, 150))
        for c, (u, f, p) in enumerate(shots):
            x = PAD + c * (CELL[0] + PAD)
            im = Image.open(p).convert("RGBA")
            bg = Image.new("RGBA", im.size, (78, 82, 92, 255))
            flat = Image.alpha_composite(bg, im).convert("RGB")
            sheet.paste(flat, (x, y + HDR))
            dd.text((x + 2, y + HDR + CELL[1] + 1), "phase %.2f  f%d" % (u, f),
                    fill=(226, 226, 210))
            sq = flat.resize((int(SQUINT * CELL[0] / CELL[1]), SQUINT),
                             Image.LANCZOS)
            sheet.paste(sq, (x + 2, y + HDR + CELL[1] + LAB))
    sheet.save(OUT)
    for _, _, _, _, shots in rows:                    # his disk runs near full
        for _, _, p in shots:
            if os.path.exists(p):
                os.remove(p)
    try:
        os.rmdir(tmp)
    except OSError:
        pass
    print("WROTE", OUT, sheet.size, os.path.getsize(OUT), "bytes")
    old = json.load(open(REPORT)) if os.path.exists(REPORT) else {}
    old["render"] = dict(path=OUT, size=list(sheet.size),
                         bytes=os.path.getsize(OUT),
                         rows=[r[1] for r in rows], shots_per_row=SHOTS,
                         az=AZ, el=EL, squint_px=SQUINT,
                         shipping_set=sorted(keep), hidden=sorted(hidden))
    json.dump(old, open(REPORT, "w"), indent=1)


main()
