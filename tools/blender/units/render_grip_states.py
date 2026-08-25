"""Look at the competing weapon placements before choosing one.

    blender -b --factory-startup --python render_grip_states.py -- <out.png>

The numbers alone were ambiguous.  `apply_master_grips.py -- --probe` showed the
BUILDER's `gear_import` placement measuring a suspiciously UNIFORM 13.76 mm from
every right hand (identical config, identical rig -- that uniformity is the tell
that it is tooling output), while Caleb's own hand placements scatter 9.02 ..
55.74 mm.  A metric that prefers the tool over the man is the wrong metric, and a
metric that condemns the man without a picture is worse.

So this renders each affected weapon in every stored state, cropped to the fist,
front and side, at one ortho scale with the hand-bone midpoint as the datum.  The
figure is at REST -- a hand-parented weapon's fist distance is pose-independent
(the bone and the prop move together), which the skeleton pass proved by holding
9.0 mm on every frame of four clips.
"""
import os
import sys

import bpy
from mathutils import Matrix, Quaternion, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
ROOT = r"D:\Projects\BP_RTS_Dark_Shadows"
BLEND = os.path.join(ROOT, r"assets\models\units\human_empire\human_empire_units.blend")
ARGV = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = ARGV[0] if ARGV else os.path.join(ROOT, r"production\grip_states.png")

import json                                                          # noqa: E402
CFG_DIR = os.path.join(HERE, "configs")

#: the seven signed weapons the audit found sitting at the builder's placement,
#: plus the two new units.  unit -> object.
SUBJECTS = [
    ("human_swordsman",         "he_swordsman_sword"),
    ("human_provincial_swords", "he_provincial_swords_sword"),
    ("human_town_shieldmen",    "he_town_shieldmen_sword"),
    ("human_town_shieldmen",    "he_town_shieldmen_shield"),
    ("human_sword_shield",      "he_sword_shield_sword"),
    ("human_sword_shield",      "he_sword_shield_shield"),
    ("human_longblades",        "he_longblades_greatsword"),
]
STATES = ["current", "grip"]
CELL = 420
PAD = 6


def cfgs():
    out = {}
    for f in os.listdir(CFG_DIR):
        if f.endswith(".json"):
            c = json.load(open(os.path.join(CFG_DIR, f)))
            out[c["name"]] = c
    return out


def setup_world():
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_WORKBENCH'
    sh = sc.display.shading
    sh.light = 'STUDIO'
    sh.color_type = 'TEXTURE'
    sh.show_shadows = False
    sh.show_cavity = True
    sc.render.film_transparent = False
    sc.render.image_settings.file_format = 'PNG'
    sc.render.resolution_x = CELL
    sc.render.resolution_y = CELL
    sc.render.resolution_percentage = 100


def make_cam():
    cam = bpy.data.objects.new("GRIPCAM", bpy.data.cameras.new("GRIPCAM"))
    bpy.context.scene.collection.objects.link(cam)
    cam.data.type = 'ORTHO'
    cam.data.ortho_scale = 0.46
    bpy.context.scene.camera = cam
    return cam


def aim(cam, target, axis):
    """Look at `target` from `axis` (unit vector), no roll surprises."""
    d = Vector(axis).normalized()
    cam.location = target + d * 4.0
    up = Vector((0, 0, 1))
    if abs(d.dot(up)) > 0.99:
        up = Vector((0, 1, 0))
    z = d
    x = up.cross(z).normalized()
    y = z.cross(x).normalized()
    cam.matrix_world = Matrix((
        (x.x, y.x, z.x, cam.location.x),
        (x.y, y.y, z.y, cam.location.y),
        (x.z, y.z, z.z, cam.location.z),
        (0, 0, 0, 1)))


def hide_all_but(keep):
    for o in bpy.data.objects:
        if o.type in ('MESH',):
            o.hide_render = o.name not in keep


def main():
    bpy.ops.wm.open_mainfile(filepath=BLEND)
    setup_world()
    cam = make_cam()
    C = cfgs()
    tmp = os.path.join(os.path.dirname(OUT), "_gripstate_tmp")
    os.makedirs(tmp, exist_ok=True)
    tiles = []

    for unit, wname in SUBJECTS:
        cfg = C[unit]
        arm = bpy.data.objects[cfg["armature"]]
        o = bpy.data.objects[wname]
        keep = {cfg["body"], wname}
        if cfg.get("helm"):
            keep.add(cfg["helm"]["name"])
        for n, _ in []:
            pass
        hide_all_but(keep)
        saved = (o.matrix_basis.copy(), o.parent_bone)
        for st in STATES:
            if st != "current":
                h = (cfg.get(st) or {}).get(wname)
                if h is None:
                    continue
                o.parent_bone = h["bone"]
                o.matrix_basis = (Matrix.Translation(Vector(h["loc"]))
                                  @ Quaternion(h["quat"]).to_matrix().to_4x4())
            else:
                o.matrix_basis, o.parent_bone = saved[0].copy(), saved[1]
            bpy.context.view_layer.update()
            pb = arm.pose.bones[o.parent_bone]
            mid = (arm.matrix_world @ pb.head + arm.matrix_world @ pb.tail) * 0.5
            for vname, ax in (("front", (0, -1, 0)), ("side", (-1, 0, 0))):
                aim(cam, mid, ax)
                p = os.path.join(tmp, "%s__%s__%s.png" % (wname, st, vname))
                bpy.context.scene.render.filepath = p
                bpy.ops.render.render(write_still=True)
                tiles.append((wname, st, vname, p))
        o.matrix_basis, o.parent_bone = saved[0], saved[1]

    # ---- compose one sheet: a row per weapon, columns state x view ----------
    import gpu                                                       # noqa: F401
    names = [w for _, w in SUBJECTS]
    cols = [(s, v) for s in STATES for v in ("front", "side")]
    W = len(cols) * (CELL + PAD) + PAD
    H = len(names) * (CELL + PAD) + PAD
    sheet = bpy.data.images.new("grip_states", W, H)
    buf = [0.10, 0.10, 0.11, 1.0] * (W * H)
    idx = {(w, s, v): p for w, s, v, p in tiles}
    for r, w in enumerate(names):
        for c, (s, v) in enumerate(cols):
            p = idx.get((w, s, v))
            if not p or not os.path.exists(p):
                continue
            im = bpy.data.images.load(p)
            px = list(im.pixels)
            x0 = PAD + c * (CELL + PAD)
            y0 = H - PAD - (r + 1) * CELL - r * PAD
            for yy in range(CELL):
                si = yy * CELL * 4
                di = ((y0 + yy) * W + x0) * 4
                buf[di:di + CELL * 4] = px[si:si + CELL * 4]
            bpy.data.images.remove(im)
    sheet.pixels = buf
    sheet.filepath_raw = OUT
    sheet.file_format = 'PNG'
    sheet.save()
    print("[render]", OUT, W, "x", H)
    print("columns:", cols)
    print("rows:", names)
    for p in os.listdir(tmp):
        os.remove(os.path.join(tmp, p))
    os.rmdir(tmp)


main()
