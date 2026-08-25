"""The armed skeleton warrior beside the human spearman, for Caleb's eye.

    blender -b --factory-startup --python render_skeleton_warrior_check.py

-> D:\\Projects\\BP_RTS_Dark_Shadows\\production\\skeleton_warrior_check.png

Each figure is rendered FROM ITS OWN SHIPPING BLEND at the same orthographic
scale and on the same ground line, isolated to its export set -- never from
REVIEW_LINEUP.blend, which is an appended snapshot and goes stale the moment a
race blend changes.

TWO POSES, DELIBERATELY, because they answer different questions.

* **REST** (front + side) is what both files literally hold: an identity pose on
  a rig whose 41 rest matrices are bit-identical between the two figures.  This
  is the row that compares the MODELS -- same pose, same scale, no confound.
  It is also the row the skeletal-torso numbers were measured in.
* **IDLE** (three-quarter) is each unit's own `anim.idle` from its config, which
  is part of its spec, so it is equally the shipping state.  This project has
  already learned that a held weapon judged in T-pose cannot read -- the arm is
  horizontal and the blade sticks out sideways from the hip -- so the armed read
  has to be judged posed.

THE IDLE FRAME IS CHOSEN BY MEASUREMENT, NOT BY TAKING FRAME 1.  Frame 1 of a
181-frame Mixamo idle is wherever the capture happened to start; the first
attempt at this sheet caught the skeleton mid-lunge with his legs splayed.  The
frame used is the SETTLED one -- least total bone travel against its neighbours,
searched over the middle 80% of the clip.

The bottom strip is the acceptance instrument: each figure cropped to its own
bounding box, shrunk to 96 / 64 / 44 px of height, blown back up with NEAREST.
"""
import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import unit_lib as L                                          # noqa: E402

ROOT = r"D:\Projects\BP_RTS_Dark_Shadows"
CFG_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "configs")
CLIP_BLEND = os.path.join(ROOT, r"assets\models\units\human_empire\human_empire_units.blend")
OUT = os.path.join(ROOT, "production", "skeleton_warrior_check.png")
TMP = os.path.join(os.environ.get("TEMP", "."), "bp_skel_check")

ORTHO = 2.05                 # metres of visible height, fixed so figures compare
RES = (470, 580)             # visible width = ORTHO * 470/580 = 1.66 m
IDENT = None                 # filled at import time; see settled_frame()

#: (row label, pose, azimuth).  pose is "rest" or "idle".
ROWS = (("REST  front", "rest", 0),
        ("REST  side", "rest", 90),
        ("IDLE  3/4", "idle", 40))

FIGURES = [
    ("HUMAN SPEARMAN", "1_human_spearman.json", "approved 8/18"),
    ("SKELETON WARRIOR", "2_undead_skeleton.json", "armed 8/24"),
]


def export_set(cfg):
    """Exactly what ships with this unit -- the same set `build_unit.py -- render`
    keeps.  Anything else in the blend (the CUT revenant, a stale copy of another
    race's man) is furniture and must not appear in a render he judges."""
    return ({cfg["body"]}
            | {g["name"] for g in cfg.get("gear", [])}
            | {g["name"] for g in cfg.get("gear_import", [])}
            | ({cfg["helm"]["name"]} if cfg.get("helm") else set())
            | {n for n, _ in L.armour_pieces(cfg)}
            | set(cfg.get("extra_meshes", [])))


def bind_action(arm, name):
    """Blender 5 actions are SLOTTED.  Assigning the action alone leaves the slot
    unbound: the rig plays its rest pose while every read says the action is
    assigned.  Returns the number of bones actually off identity, and the caller
    asserts on it -- a silent no-op is the failure mode this project keeps
    paying for."""
    from mathutils import Quaternion
    if name not in bpy.data.actions:
        with bpy.data.libraries.load(CLIP_BLEND, link=False) as (src, dst):
            assert name in src.actions, f"{CLIP_BLEND} has no action {name!r}"
            dst.actions = [name]
    act = bpy.data.actions[name]
    ad = arm.animation_data or arm.animation_data_create()
    ad.action = act
    if hasattr(ad, "action_slot") and ad.action_slot is None:
        slots = list(getattr(act, "slots", []) or [])
        if slots:
            ad.action_slot = slots[0]
    return act


def posed_bones(arm):
    from mathutils import Quaternion
    return sum(1 for b in arm.pose.bones
               if (b.rotation_quaternion - Quaternion((1, 0, 0, 0))).magnitude > 1e-5
               or b.location.length > 1e-5)


def clear_pose(arm):
    """`animation_data.action = None` does NOT clear the pose.

    RECIPE section 3a, silent no-op #2, and it bit this very script: the first
    sheet rendered the skeleton in his sword idle in all three rows, including
    the two labelled REST, because unassigning the action leaves the last
    evaluated channel values sitting on the pose bones.  A "rest baseline" taken
    that way once measured 32.5 deg of spine pitch on the human.  Write the
    channels back to identity explicitly, then ASSERT it took."""
    from mathutils import Euler, Quaternion, Vector
    if arm.animation_data:
        arm.animation_data.action = None
    for b in arm.pose.bones:
        b.location = Vector((0.0, 0.0, 0.0))
        b.rotation_quaternion = Quaternion((1.0, 0.0, 0.0, 0.0))
        b.rotation_axis_angle = (0.0, 0.0, 1.0, 0.0)
        b.rotation_euler = Euler((0.0, 0.0, 0.0))
        b.scale = Vector((1.0, 1.0, 1.0))
    bpy.context.view_layer.update()
    n = posed_bones(arm)
    assert n == 0, f"clear_pose left {n} bones off identity on {arm.name}"


def settled_frame(arm, act, step=2):
    """The calmest frame in the middle 80% of the clip.

    Cost = total world travel of every bone head between this frame and its
    neighbours.  Taking frame 1 instead is how the first attempt at this sheet
    caught the skeleton mid-lunge."""
    f0, f1 = (int(round(v)) for v in act.frame_range)
    lo = f0 + int((f1 - f0) * 0.10)
    hi = f1 - int((f1 - f0) * 0.10)
    if hi - lo < 2 * step:
        return f0, 0.0

    def heads(fr):
        bpy.context.scene.frame_set(fr)
        bpy.context.view_layer.update()
        return [arm.matrix_world @ b.head for b in arm.pose.bones]

    best, best_c = lo, 1e9
    prev = heads(lo - step)
    cur = heads(lo)
    for fr in range(lo, hi + 1, step):
        nxt = heads(min(fr + step, f1))
        c = (sum((a - b).length for a, b in zip(cur, prev))
             + sum((a - b).length for a, b in zip(nxt, cur)))
        if c < best_c:
            best, best_c = fr, c
        prev, cur = cur, nxt
    return best, best_c


def render_figure(cfg, tag):
    bpy.ops.wm.open_mainfile(filepath=os.path.join(ROOT, cfg["blend"]))
    keep = {n for n in export_set(cfg) if n in bpy.data.objects}
    missing = export_set(cfg) - keep
    assert not missing, f"{cfg['name']}: export set missing {sorted(missing)}"
    for o in bpy.data.objects:
        if o.type == 'MESH':
            o.hide_render = o.name not in keep
    for o in list(bpy.data.objects):
        if o.type in ('CAMERA', 'LIGHT'):
            bpy.data.objects.remove(o, do_unlink=True)
    arm = bpy.data.objects[cfg["armature"]]
    assert posed_bones(arm) == 0, (
        f"{cfg['name']}: the shipped rig is NOT on an identity pose "
        f"({posed_bones(arm)} bones off) -- the REST row would be comparing two "
        f"different stances and calling it a model difference")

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

    clip = (cfg.get("anim") or {}).get("idle")
    frame = None
    if clip:
        act = bind_action(arm, clip)
        frame, cost = settled_frame(arm, act)
        bpy.context.scene.frame_set(frame)
        bpy.context.view_layer.update()
        n = posed_bones(arm)
        assert n > 0, (f"{cfg['name']}: {clip} left every bone on identity -- the "
                       f"action is assigned but not BOUND (slotted-action no-op)")
        print(f"  {cfg['name']}: idle {clip} settled at f{frame} "
              f"(travel {cost*1000:.0f} mm), {n}/41 bones posed")
        clear_pose(arm)

    out = {}
    for label, pose, az in ROWS:
        if pose == "idle" and clip:
            bind_action(arm, clip)
            bpy.context.scene.frame_set(frame)
            bpy.context.view_layer.update()
            assert posed_bones(arm) > 0, f"{label}: idle bound but pose is identity"
        else:
            clear_pose(arm)
            bpy.context.scene.frame_set(1)
            bpy.context.view_layer.update()
            assert posed_bones(arm) == 0, f"{label}: REST row is not on rest"

        dg = bpy.context.evaluated_depsgraph_get()
        pts = [bpy.data.objects[n].evaluated_get(dg).matrix_world @ Vector(c)
               for n in keep for c in bpy.data.objects[n].bound_box]
        lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
        hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
        # Centre on the FIGURE in x/y but on a fixed 0..ORTHO band in z, so both
        # men stand on the same ground line and their heights compare directly.
        ctr = Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, ORTHO / 2))
        cd = bpy.data.cameras.new("C")
        cd.type = 'ORTHO'
        cd.ortho_scale = ORTHO
        cam = bpy.data.objects.new("C", cd)
        sc.collection.objects.link(cam)
        a = math.radians(az)
        cam.location = ctr + Vector((math.sin(a), -math.cos(a), 0)) * 6.0
        cam.rotation_euler = (ctr - cam.location).normalized().to_track_quat('-Z', 'Y').to_euler()
        sc.camera = cam
        p = os.path.join(TMP, f"{tag}_{label.replace(' ', '').replace('/', '')}.png")
        sc.render.filepath = p
        bpy.ops.render.render(write_still=True)
        bpy.data.objects.remove(cam, do_unlink=True)
        out[label] = p

    tris = {n: sum(len(p.vertices) - 2 for p in bpy.data.objects[n].data.polygons)
            for n in keep}
    return out, tris, (clip, frame)


def main():
    from PIL import Image, ImageDraw
    os.makedirs(TMP, exist_ok=True)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    shots, facts = {}, {}
    for i, (label, cfgname, note) in enumerate(FIGURES):
        cfg = L.load_config(os.path.join(CFG_DIR, cfgname))
        shots[i], tris, anim = render_figure(cfg, str(i))
        facts[i] = (tris, anim)

    W, H = RES
    pad, gut, head = 8, 74, 96
    cols, rows = len(FIGURES), len(ROWS)
    sq_h = 3 * 108 + 30
    foot_h = 84
    sheet_w = gut + cols * (W + pad) + pad
    sheet_h = head + rows * (H + 22) + 26 + sq_h + foot_h
    sheet = Image.new("RGB", (sheet_w, sheet_h), (56, 56, 62))
    d = ImageDraw.Draw(sheet)
    d.text((pad, 6), "BROKEN PROVINCES -- UNDEAD RACE PROOF", fill=(245, 238, 210))
    d.text((pad, 20), "The armed skeleton warrior beside the approved human "
                      "spearman.  Same ortho scale (2.05 m), same ground line.",
           fill=(186, 190, 200))
    d.text((pad, 33), "Each figure rendered from its OWN shipping blend, isolated "
                      "to its export set.  REST rows compare the MODELS; the IDLE "
                      "row is each unit's own config idle at its settled frame.",
           fill=(186, 190, 200))

    for i, (label, _, note) in enumerate(FIGURES):
        x = gut + i * (W + pad)
        tris, (clip, frame) = facts[i]
        d.text((x + 4, head - 24), f"{label}   ({note})", fill=(248, 236, 196))
        d.text((x + 4, head - 11),
               f"{sum(tris.values())} tris = " + " + ".join(
                   f"{n.split('_')[-1]} {t}" for n, t in sorted(tris.items()))
               + f"   |   idle {clip} f{frame}", fill=(170, 176, 188))
    for r, (label, _, _) in enumerate(ROWS):
        y = head + r * (H + 22)
        d.text((pad, y + H // 2 - 4), label, fill=(206, 208, 216))
        for i in range(cols):
            im = Image.open(shots[i][label]).convert("RGBA")
            sheet.paste(im, (gut + i * (W + pad), y), im)

    y = head + rows * (H + 22) + 4
    d.text((pad, y), "SQUINT TEST -- the acceptance instrument.  Each figure "
                     "cropped to its own bbox, shrunk to the stated pixel height, "
                     "nearest-upscaled 2x.", fill=(238, 216, 162))
    y += 30
    crops = []
    for i in range(cols):
        for label in ("REST  front", "IDLE  3/4"):
            c = Image.open(shots[i][label]).convert("RGBA")
            crops.append((f"{FIGURES[i][0].split()[0].lower()} {label.split()[0].lower()}",
                          c.crop(c.getbbox())))
    y0 = y
    band = (sq_h - 6) // 3
    for k, px in enumerate((96, 64, 44)):
        yy = y0 + k * band
        d.text((pad, yy + band // 2 - 4), f"{px} px", fill=(218, 218, 218))
        x = gut
        for name, c in crops:
            s = c.resize((max(1, int(c.width * px / c.height)), px), Image.LANCZOS)
            s = s.resize((s.width * 2, s.height * 2), Image.NEAREST)
            sheet.paste(s.convert("RGB"), (x, yy + (band - s.height) // 2), s)
            if k == 0:
                d.text((x, yy - 11), name, fill=(158, 164, 176))
            x += max(s.width, 60) + 30

    # OPEN FOR HIS EYE.  Measured, not impressions -- and deliberately NOT fixed
    # on my own initiative, because this figure is approved and its sheet has
    # already been to his phone.
    fy = y0 + 3 * band + 6
    d.text((pad, fy), "OPEN FOR YOUR EYE  (measured; nothing here was changed "
                      "unilaterally -- the approved silhouette and sheet are "
                      "untouched)", fill=(240, 206, 150))
    for k, line in enumerate((
        "1. HANDS + FEET read bright cream.  The IVORY atlas cell measures "
        "+75/255 on R against the skull's own FACE cell; the other 7 bone cells "
        "are all within 36.",
        "   Cause: the sheet builder's bone knee drives bone and cavity apart, "
        "and IVORY is a flat pale swatch with no cavity in it, so all of it lifts.",
        "2. The RUSTED SWORD is flat-shaded untextured rust-brown -- the armory's "
        "wave-1 state (zero embedded images, by design), not a defect in this unit.",
        "3. From the SIDE the ribcage reads as a herringbone: the torso_side island "
        "samples the RIBCAGE_FRONT cell, so front ribs wrap onto the flank.",
    )):
        d.text((pad + 8, fy + 15 + k * 13), line, fill=(184, 190, 200))
    sheet.save(OUT)
    print("wrote", OUT, sheet.size)


if __name__ == "__main__":
    main()
