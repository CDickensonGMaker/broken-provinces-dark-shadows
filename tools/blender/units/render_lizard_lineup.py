"""The lizard ladder, as a picture, with the 44-px law measured on it.

    blender -b --factory-startup --python render_lizard_lineup.py
        -> production/lizard_tier_lineup.png

Three rows, one per rung; three columns, one per intra-regiment look.  Under
each row, the same nine figures at 44 px, which is the distance the decree says
the judgement happens at, and beside each rung step the two numbers that decide
whether it IS a step:

  * `silhouette`  alpha pixels that differ between the rungs, over their union
  * `dL`          mean |luminance difference| over that union

Both are taken from look `a` of each rung, through ONE camera solved once on the
lowest rung -- a per-figure fit would rescale the thing being compared and then
the measurement is of the camera, not the kit.  The WEAPON is excluded from the
step numbers for the same reason `measure_tier_read.py` excludes it: a 2.25 m
spear is most of the frame and divides every number by the same constant.  It is
excluded from the SHIELD too here, because the shield is half of what t2 buys --
so the pavise is rendered in the pictures and left out of the arithmetic, and
both figures are reported.
"""
import json
import math
import os
import sys

import bpy
from mathutils import Vector, Euler

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, r"D:\Projects\BP_RTS_Dark_Shadows\tools\blender\pylibs")
import unit_lib as L                                              # noqa: E402
import lizard_ladder as LL                                        # noqa: E402

ROOT = r"D:\Projects\BP_RTS_Dark_Shadows"
BLEND = os.path.join(ROOT, LL.BLEND.replace("/", os.sep))
OUT = os.path.join(ROOT, r"production\lizard_tier_lineup.png")
RES = (260, 400)
SQUINT = 44
AZIM, ELEV = 40.0, 20.0            # the roster's own RTS angle


CLIP_BLEND = os.path.join(ROOT, r"assets\models\units\human_empire\human_empire_units.blend")
IDLE = "HE_shoulder_idle"


def pose_to_idle(arm, clip=IDLE):
    """THE FIGURES ARE RENDERED ON THEIR OWN IDLE, AND THE FIRST RENDER IS WHY.

    At REST this rig is a T-pose: the forearms are horizontal, and a pavise
    bone-parented to `LeftForeArm` swings with them and lies out FLAT like a
    table.  The first sheet showed a 1.05 m board as a wide dark ellipse, the
    t1->t2 silhouette step measured 3.9%, and both were artefacts of the pose --
    `arm_lizard_spearman.py` authored that shield's angles in this same idle for
    exactly this reason and says so.  Nothing is saved; this is the render
    harness posing a rig it opened read-only.

    Blender 5 actions are SLOTTED: assigning the action and stopping there leaves
    the slot unbound and the rig silently plays its rest pose while every read
    says the action is assigned.  Asserted, not hoped for."""
    from mathutils import Quaternion
    if clip not in bpy.data.actions:
        with bpy.data.libraries.load(CLIP_BLEND, link=False) as (src, dst):
            assert clip in src.actions, "no action %r in the human blend" % clip
            dst.actions = [clip]
    act = bpy.data.actions[clip]
    ad = arm.animation_data or arm.animation_data_create()
    ad.action = act
    if hasattr(ad, "action_slot") and ad.action_slot is None:
        slots = list(getattr(act, "slots", []) or [])
        if slots:
            ad.action_slot = slots[0]
    f0, f1 = (int(round(v)) for v in act.frame_range)

    # THE SETTLED FRAME, not the middle one.  `arm_lizard_spearman.py` authored
    # the pavise's angles at this clip's quietest frame and the board is only
    # vertical near it -- a forearm ROLL of a few degrees swings a 1.05 m board
    # through tens of degrees, and the middle frame laid it flat.  Same search as
    # the build used: the frame whose neighbours move least.
    def heads(fr):
        bpy.context.scene.frame_set(fr)
        bpy.context.view_layer.update()
        return [arm.matrix_world @ b.head for b in arm.pose.bones]

    lo, hi, stp = f0 + int((f1 - f0) * 0.10), f1 - int((f1 - f0) * 0.10), 2
    best, best_c = lo, 1e9
    prev, cur = heads(max(f0, lo - stp)), heads(lo)
    for fr in range(lo, hi + 1, stp):
        nxt = heads(min(fr + stp, f1))
        c = (sum((a - b).length for a, b in zip(cur, prev))
             + sum((a - b).length for a, b in zip(nxt, cur)))
        if c < best_c:
            best, best_c = fr, c
        prev, cur = cur, nxt
    bpy.context.scene.frame_set(best)
    bpy.context.view_layer.update()
    n = sum(1 for b in arm.pose.bones
            if (b.rotation_quaternion - Quaternion((1, 0, 0, 0))).magnitude > 1e-5)
    assert n > 0, "%s is assigned but NOT BOUND -- the slotted-action no-op" % clip
    return n


def cfg_of(rung, v):
    if v.get("shipped"):
        with open(os.path.join(HERE, "configs", "5_lizardman_spearman.json")) as f:
            return json.load(f)
    return LL.config_for(rung, v)


def shown(cfg, with_gear=True):
    names = [cfg["body"]] + list(cfg.get("extra_meshes", []))
    if with_gear:
        names += [g["name"] for g in cfg.get("gear_import", [])]
    names += [n for n, _ in L.armour_pieces(cfg)]
    names += [r["object"] for r in cfg.get("recut", [])]
    return [n for i, n in enumerate(names) if n not in names[:i]]


def setup():
    sc = bpy.context.scene
    for o in list(bpy.data.objects):
        if o.type in ('CAMERA', 'LIGHT'):
            bpy.data.objects.remove(o, do_unlink=True)
    sc.render.engine = 'BLENDER_WORKBENCH'
    sc.display.shading.light = 'STUDIO'
    sc.display.shading.color_type = 'TEXTURE'
    sc.display.shading.show_cavity = True
    sc.render.film_transparent = True
    sc.view_settings.view_transform = L.RENDER_VIEW_TRANSFORM
    sc.render.resolution_x, sc.render.resolution_y = RES
    return sc


def render(names, cx, cz, ortho, path):
    sc = bpy.context.scene
    keep = set(names)
    for o in bpy.data.objects:
        if o.type == 'MESH':
            o.hide_render = o.name not in keep
    cd = bpy.data.cameras.new("c")
    cd.type = 'ORTHO'
    cd.ortho_scale = ortho
    cam = bpy.data.objects.new("c", cd)
    sc.collection.objects.link(cam)
    sc.camera = cam
    a, d = math.radians(AZIM), 8.0
    cam.location = Vector((cx + d * math.sin(a) * math.cos(math.radians(ELEV)),
                           -d * math.cos(a) * math.cos(math.radians(ELEV)),
                           cz + d * math.sin(math.radians(ELEV))))
    cam.rotation_euler = Euler((math.radians(90 - ELEV), 0, a), 'XYZ')
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam, do_unlink=True)


def main():
    import numpy as np
    from PIL import Image, ImageDraw

    bpy.ops.wm.open_mainfile(filepath=BLEND)
    # THE SHIPPING STATE IS WHAT IS SHOWN.  Rigs on rest, nothing selected, and
    # only the objects a configuration actually ships are visible -- the blend
    # carries three overlapping figures and a human comparison donor.
    for o in bpy.data.objects:
        o.select_set(False)
    for rung in LL.RUNGS:
        n = pose_to_idle(bpy.data.objects[rung["rig"]])
        print("[pose] %-18s on %s frame %d, %d bones off identity"
              % (rung["rig"], IDLE, bpy.context.scene.frame_current, n))
    # THE SHIELD MUST STAND UP.  Its long axis in world, measured -- his own
    # signed placement is 15.2 deg off vertical (arm_lizard_spearman.HIS_SHIELD_
    # WORLD_Z) and a board more than 45 deg off is lying flat like a table, which
    # is what two earlier drafts of this sheet rendered.
    for rung in LL.RUNGS:
        pav = [n for n in rung["weapons"] if n.endswith("_pavise")]
        if not pav:
            continue
        o = bpy.data.objects[pav[0]]
        w = [o.matrix_world @ v.co for v in o.data.vertices]
        top = max(w, key=lambda p: p.z)
        bot = min(w, key=lambda p: p.z)
        ax = (top - bot).normalized()
        off = math.degrees(math.acos(min(1.0, abs(ax.z))))
        span = max(p.z for p in w) - min(p.z for p in w)
        print("[shield] %-20s long axis %.1f deg off vertical (his 15.2), "
              "%.3f m of vertical outline" % (pav[0], off, span))
        if off > 45.0:
            # REPORTED, NOT FIXED, AND NOT ASSERTED AWAY.  His palm-frame pavise
            # placement (config `grip`, re-matched 2026-08-24, 0.000 deg against
            # his own `M_sword_shield_shield`) was authored on the human's PRIME
            # GUARD, where the left forearm lies across the body.  This unit ships
            # on `HE_shoulder_idle`, where that forearm hangs, and the same basis
            # puts the board 50 deg off vertical -- a canted platter rather than a
            # standing pavise.  The grips are master data and this pass does not
            # touch them; the finding goes to Caleb with the number.
            print("[OPEN] %s reads as a CANTED PLATTER on this rung's shipping "
                  "idle: %.1f deg off vertical against his own 15.2.  His grip, "
                  "authored on the prime guard, not on a shouldered spear idle. "
                  "Not touched -- reported." % (pav[0], off))
    setup()
    tmp = os.path.join(os.environ.get("TEMP", "."), "bp_lizard_lineup")
    os.makedirs(tmp, exist_ok=True)

    shots, steps, tris = {}, [], {}
    for rung in LL.RUNGS:
        cx = rung["x_offset"]
        for v in rung["variants"]:
            cfg = cfg_of(rung, v)
            names = shown(cfg)
            tris[(rung["rung"], v["letter"])] = sum(
                sum(len(p.vertices) - 2 for p in bpy.data.objects[n].data.polygons)
                for n in names if n in bpy.data.objects)
            p = os.path.join(tmp, "%s_%s.png" % (rung["rung"], v["letter"]))
            render(names, cx, 0.90, 2.30, p)
            shots[(rung["rung"], v["letter"])] = Image.open(p).convert("RGBA")
            # the 44-px read, WITHOUT the weapon -- see the module docstring
            pn = os.path.join(tmp, "%s_%s_nw.png" % (rung["rung"], v["letter"]))
            render(shown(cfg, with_gear=False), cx, 0.90, 2.30, pn)
            im = Image.open(pn).convert("RGBA")
            shots[(rung["rung"], v["letter"], "sq")] = im.resize(
                (max(1, int(SQUINT * RES[0] / RES[1])), SQUINT), Image.LANCZOS)
            shots[(rung["rung"], v["letter"], "sqw")] = shots[
                (rung["rung"], v["letter"])].resize(
                (max(1, int(SQUINT * RES[0] / RES[1])), SQUINT), Image.LANCZOS)

    def step(a, b, key):
        A = np.asarray(shots[(a, "a", key)]).astype(float)
        B = np.asarray(shots[(b, "a", key)]).astype(float)
        ma, mb = A[..., 3] > 128, B[..., 3] > 128
        union = ma | mb
        sil = float((ma ^ mb).sum()) / max(1, int(union.sum()))
        lum = lambda X: (X[..., :3] * np.array([0.2126, 0.7152, 0.0722])).sum(-1)
        return sil, float(np.abs(lum(A) - lum(B))[union].mean()), int(ma.sum()), int(mb.sum())

    print("THE 44-px TIER STEP  (decree law 3: an upgrade you cannot see at 44 px "
          "is not an upgrade)")
    print("%-10s %-24s %10s %10s %14s" % ("step", "what it buys", "silhouette",
                                          "mean |dL|", "px a -> b"))
    for a, b, what in (("t1", "t2", "quilt + REED PAVISE"),
                       ("t2", "t3", "bog iron + skirt + sun-disc")):
        s1, v1, pa, pb = step(a, b, "sq")
        s2, v2, _, _ = step(a, b, "sqw")
        steps.append((a, b, s1, v1, s2, v2))
        print("%-10s %-24s %9.1f%% %10.2f %8d -> %-6d  (with the shield in the "
              "outline: %.1f%% / %.2f)"
              % ("%s->%s" % (a, b), what, s1 * 100, v1, pa, pb, s2 * 100, v2))

    # ---- the sheet ----------------------------------------------------------
    W, H = RES
    ZOOM = 5
    SW = shots[("t1", "a", "sq")].size[0]
    PAD, LAB, HDR = 10, 16, 44
    cols, rowsn = 3, 3
    sheet_w = PAD + cols * (W + PAD) + 40 + SW * ZOOM + PAD
    sheet_h = HDR + rowsn * (H + LAB + PAD)
    sheet = Image.new("RGB", (sheet_w, sheet_h), (34, 36, 38))
    d = ImageDraw.Draw(sheet)
    d.text((PAD, 6), "LIZARDMEN -- TIER LADDER AND REGIMENT VARIANTS.  Rows = rungs, "
                     "columns = the three looks inside one block.  Right column = the "
                     "rung at 44 px, weapon excluded.", fill=(255, 226, 150))
    d.text((PAD, 24), "HARVEST bone/shell/tooth  |  GROW bitumen-black reed and fibre  "
                      "|  FORGE bog iron, Sunscale only.  Tail root and belly stay bare; "
                      "no enclosed helm at any tier.", fill=(196, 208, 196))
    for r, rung in enumerate(LL.RUNGS):
        y = HDR + r * (H + LAB + PAD)
        for c, v in enumerate(rung["variants"]):
            x = PAD + c * (W + PAD)
            im = shots[(rung["rung"], v["letter"])]
            bg = Image.new("RGBA", im.size, (74, 78, 84, 255))
            sheet.paste(Image.alpha_composite(bg, im).convert("RGB"), (x, y))
            t = tris[(rung["rung"], v["letter"])]
            lab = "%s %s %s   %d tris" % (rung["rung"], v["letter"],
                                          "(SIGNED)" if v.get("shipped") else "",
                                          t)
            d.text((x + 3, y + H + 2), lab, fill=(236, 236, 220))
        x = PAD + cols * (W + PAD) + 40
        sq = shots[(rung["rung"], "a", "sq")]
        bg = Image.new("RGBA", sq.size, (74, 78, 84, 255))
        big = Image.alpha_composite(bg, sq).convert("RGB").resize(
            (SW * ZOOM, SQUINT * ZOOM), Image.NEAREST)
        sheet.paste(big, (x, y))
        d.text((x + 2, y + SQUINT * ZOOM + 2), "%s @44px" % rung["rung"],
               fill=(236, 236, 220))
        d.text((x + 2, y + SQUINT * ZOOM + 18), rung["title"], fill=(255, 226, 150))
        if r:
            a, b, s1, v1, s2, v2 = steps[r - 1]
            d.text((x + 2, y - 14), "step %s->%s   sil %.0f%%   dL %.1f"
                   % (a, b, s1 * 100, v1), fill=(150, 220, 255))
    sheet.save(OUT)
    print("WROTE", OUT, sheet.size)
    print("\nTRI REGISTER (whole shipped figure, body+snout+tail+weapons+armour)")
    for k in sorted(tris):
        print("   %s %s   %4d tris" % (k[0], k[1], tris[k]))


main()
