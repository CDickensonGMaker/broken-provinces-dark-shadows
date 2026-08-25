"""THE TAIL STRIP, and the 44 px question answered as a number.

    blender -b --factory-startup --python render_lizard_tail_check.py

Writes `production/lizard_tail_check.png` and folds its measurements into
`production/lizard_personality_report.json` under `read_44px`.

TWO AZIMUTHS, AND WHY BOTH ARE NEEDED.  `measure_tier_read.py`'s camera is
azimuth 40 / elevation 20 and it is the project's canonical RTS angle -- but it
is a FRONT three-quarter (the lizardman faces -Y; that camera sits at y = -4.3,
in front of him), and this unit's tail is BEHIND him.  Judging a tail from the
one angle that cannot see it would be a rigged test.  So the same camera formula
is run at azimuth 40 (canonical, tail mostly occluded) AND at azimuth 220 (the
same rig turned to the rear three-quarter, tail toward camera), and both numbers
are reported.  In an RTS the unit faces wherever it is walking, so both angles
happen constantly.

THE SPEAR IS EXCLUDED FROM THE MEASUREMENT AND FROM THE CAMERA SOLVE, kept in
the picture.  `measure_tier_read.py` states the reason: a 2.25 m haft is most of
the frame and dividing every silhouette number by that constant makes a real
change look small.  So the camera is solved on the body and its worn kit, the
strip renders the shipping figure spear and all, and the 44 px masks come from a
second pass with the spear hidden.

THE THREE NUMBERS
* `tail_tip_px` -- the tail TIP projected through the render camera, in pixels
  of the downsampled image, between the wave's two extreme frames.  Threshold
  free, so it cannot be argued with.
* `silhouette_change_pct` -- alpha pixels that DIFFER between those two frames
  over their union, at 44 px.  Same instrument the tier ladder is judged on
  (t1->t2 on this unit is a recorded 3.6 %), so the number is comparable.
* `tail_only_change_pct` -- derived clip vs SOURCE clip at the SAME frame.  This
  subtracts the body's own motion and leaves only what this layer added.  It is
  the number that actually answers "does the WIGGLE read", as opposed to "does
  the animation read".
"""
import json
import math
import os
import sys

import bpy
from mathutils import Euler, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(
    r"D:\Projects\BP_RTS_Dark_Shadows", "tools", "blender", "pylibs"))   # Pillow
import lizard_tail_layer as TL                                      # noqa: E402

ROOT = r"D:\Projects\BP_RTS_Dark_Shadows"
LZ = os.path.join(ROOT, r"assets\models\units\lizardmen\lizardmen_units.blend")
HE = os.path.join(ROOT, r"assets\models\units\human_empire\human_empire_units.blend")
OUT = os.path.join(ROOT, r"production\lizard_tail_check.png")
REPORT = os.path.join(ROOT, r"production\lizard_personality_report.json")
TMP = os.path.join(os.environ.get("TEMP", "."), "bp_lizard_tail")

RIG = "PSXRig_lizard"
WEAPON = "lz_spearman_spear"
#: the shipping export set of configs/5_lizardman_spearman.json
SHIP = ["lz_spearman_body", "lz_spearman_snout", "lz_spearman_tail",
        WEAPON, "lz_spearman_pavise", "lz_spearman_scale_vest",
        "lz_spearman_fiber_belt", "lz_spearman_bone_bracer_l",
        "lz_spearman_bone_bracer_r", "lz_spearman_bone_circlet"]
BODY = [n for n in SHIP if n != WEAPON]

PAIRS = [("idle", "HE_shoulder_idle"), ("attack", "HE_polearm_thrust")]
VIEWS = [("front", 40.0), ("rear", 220.0)]
ELEV = 20.0

W, H = 220, 320
SQUINT = 44
COLS = 6
UP = 5


def load():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    with bpy.data.libraries.load(LZ, link=False) as (src, dst):
        dst.objects = [RIG] + SHIP
        dst.actions = [TL.derived_name(c) for _t, c in PAIRS]
    with bpy.data.libraries.load(HE, link=False) as (src, dst):
        dst.actions = [c for _t, c in PAIRS]
    for o in bpy.data.objects:
        if not o.users_collection:
            bpy.context.scene.collection.objects.link(o)
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_WORKBENCH'
    sc.display.shading.light = 'STUDIO'
    sc.display.shading.color_type = 'TEXTURE'
    sc.display.shading.show_cavity = False
    sc.render.film_transparent = True
    sc.render.resolution_x, sc.render.resolution_y = W, H
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_mode = 'RGBA'
    bpy.context.view_layer.update()


def play(arm, act):
    ad = arm.animation_data or arm.animation_data_create()
    ad.action = act
    if getattr(act, "slots", None):
        ad.action_slot = act.slots[0]


def make_cam(cx, cz, ortho, azim):
    """measure_tier_read.py's camera, verbatim, so 'the RTS angle' means the
    same thing here as it does in every tier judgement already recorded."""
    for o in list(bpy.data.objects):
        if o.type == 'CAMERA':
            bpy.data.objects.remove(o, do_unlink=True)
    cd = bpy.data.cameras.new("c")
    cd.type = 'ORTHO'
    cd.ortho_scale = ortho
    cam = bpy.data.objects.new("c", cd)
    bpy.context.scene.collection.objects.link(cam)
    bpy.context.scene.camera = cam
    a, d, e = math.radians(azim), 6.0, math.radians(ELEV)
    cam.location = Vector((cx + d * math.sin(a) * math.cos(e),
                           -d * math.cos(a) * math.cos(e),
                           cz + d * math.sin(e)))
    cam.rotation_euler = Euler((math.radians(90 - ELEV), 0, a), 'XYZ')
    bpy.context.view_layer.update()
    return cam


def show(names):
    keep = set(names)
    for o in bpy.data.objects:
        if o.type == 'MESH':
            o.hide_render = o.name not in keep


def render(path):
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    return path


def _pts(arm, act):
    play(arm, act)
    f0, f1 = [int(round(v)) for v in act.frame_range]
    out = []
    for f in range(f0, f1 + 1, max(1, (f1 - f0) // 10)):
        bpy.context.scene.frame_set(f)
        bpy.context.view_layer.update()
        dg = bpy.context.evaluated_depsgraph_get()
        for n in BODY:
            o = bpy.data.objects[n].evaluated_get(dg)
            out += [o.matrix_world @ Vector(c) for c in o.bound_box]
    return out


def solve_ortho(arm, idle, others):
    """One ortho and one centre for BOTH views and BOTH clips -- a per-view or
    per-clip fit would rescale the figure between the images being compared and
    then the measurement is of the camera, not the tail.

    THE SCALE IS SET BY THE IDLE, so the SHIPPING stance is the thing that lands
    at exactly 44 px and the phrase "44 px read" means what it says.  Solving on
    the union of both clips instead put the figure at 29-33 px (measured),
    because the attack crouches and throws its arms wide -- and then "44 px"
    silently meant "32 px".  The attack row is allowed to come out SHORTER than
    44; every clip's WIDTH is still included so nothing leaves frame."""
    ip = _pts(arm, idle)
    ap = ip + [p for a in others for p in _pts(arm, a)]
    cx = 0.5 * (min(p.x for p in ap) + max(p.x for p in ap))
    cz = 0.5 * (min(p.z for p in ip) + max(p.z for p in ip))
    hz = max(p.z for p in ip) - min(p.z for p in ip)
    hx = max(p.x for p in ap) - min(p.x for p in ap)
    #: the mask keeps (H//SQUINT)*SQUINT = 308 of the 320 rendered rows, so a
    #: figure filling 308 rows is exactly SQUINT tall after the downsample.
    return cx, cz, max(hz * H / float((H // SQUINT) * SQUINT),
                       hx * H / float(W)), hz


def main():
    import numpy as np
    from PIL import Image, ImageDraw

    load()
    arm = bpy.data.objects[RIG]
    drv = {t: bpy.data.actions[TL.derived_name(c)] for t, c in PAIRS}
    src = {t: bpy.data.actions[c] for t, c in PAIRS}
    cx, cz, ortho, body_h = solve_ortho(arm, drv["idle"],
                                        [a for k, a in drv.items() if k != "idle"])
    os.makedirs(TMP, exist_ok=True)

    def cov(path):
        """COVERAGE, 0..1, per 44 px pixel -- the box mean of the render's alpha,
        NOT thresholded.  Alpha is not colour managed so it averages honestly.

        WHY THE CONTINUOUS VERSION EXISTS.  The binary mask is the right
        instrument for a silhouette CHANGE and it is what the tier ladder is
        judged on, but it reported the tail layer's contribution as exactly
        0.0 % in all four views -- because at 44 px the tail is a sliver that
        covers 20-40 % of a pixel, so `> 0.5` throws it away in BOTH images and
        the difference of two zeros is zero.  Nothing on screen thresholds: a
        30 %-covered pixel is drawn 30 % dark, and moving it reads.  So the
        tail's contribution is measured on coverage."""
        a = np.asarray(Image.open(path).convert("RGBA"), dtype=np.float32)[..., 3]
        sh = H // SQUINT
        a = a[:SQUINT * sh, :(W // sh) * sh]
        return a.reshape(SQUINT, sh, W // sh, sh).mean(axis=(1, 3)) / 255.0

    def mask(path):
        return cov(path) > 0.5

    def xor(a, b):
        d = int(np.count_nonzero(a ^ b))
        u = int(np.count_nonzero(a | b))
        return (100.0 * d / max(u, 1)), d, u

    def covdiff(a, b):
        d = np.abs(a - b)
        return dict(max_alpha_delta=round(float(d.max()), 4),
                    px_over_10pct=int(np.count_nonzero(d > 0.10)),
                    px_over_25pct=int(np.count_nonzero(d > 0.25)),
                    sum_alpha_delta_px=round(float(d.sum()), 3))

    read, cells = {}, {}
    for tag, _srcname in PAIRS:
        A, S = drv[tag], src[tag]
        f0, f1 = [int(round(v)) for v in A.frame_range]
        play(arm, A)
        tip = {}
        for f in range(f0, f1 + 1):
            bpy.context.scene.frame_set(f)
            bpy.context.view_layer.update()
            hips = arm.pose.bones["mixamorig:Hips"].matrix
            tip[f] = ((hips.inverted() @ arm.pose.bones["tail_04"].tail).x,
                      arm.matrix_world @ arm.pose.bones["tail_04"].tail)
        fmin = min(tip, key=lambda f: tip[f][0])
        fmax = max(tip, key=lambda f: tip[f][0])
        step = max(1, (f1 - f0) // COLS)
        frames = [f0 + i * step for i in range(COLS)]

        for vname, azim in VIEWS:
            cam = make_cam(cx, cz, ortho, azim)
            # pretty strip: the SHIPPING figure, spear and all
            show(SHIP)
            play(arm, A)
            shots = []
            for f in frames:
                bpy.context.scene.frame_set(f)
                bpy.context.view_layer.update()
                shots.append(render(os.path.join(TMP, "%s_%s_%03d.png" % (tag, vname, f))))
            # measurement pass: no spear
            show(BODY)
            c44, m = {}, {}
            for f in frames + [fmin, fmax]:
                bpy.context.scene.frame_set(f)
                bpy.context.view_layer.update()
                c44[f] = cov(render(os.path.join(TMP, "m_%s_%s_%03d.png" % (tag, vname, f))))
                m[f] = c44[f] > 0.5
            sil, sd, su = xor(m[fmin], m[fmax])
            wave = covdiff(c44[fmin], c44[fmax])
            # TAIL-ONLY: derived vs SOURCE at the same frame, at BOTH extremes,
            # worst taken.  This subtracts the body's own motion entirely.
            play(arm, S)
            tonly, td, only = 0.0, 0, None
            for f in (fmin, fmax):
                bpy.context.scene.frame_set(f)
                bpy.context.view_layer.update()
                b = cov(render(os.path.join(TMP, "b_%s_%s_%d.png" % (tag, vname, f))))
                p, d, _u = xor(b > 0.5, m[f])
                cd = covdiff(b, c44[f])
                if only is None or cd["sum_alpha_delta_px"] > only["sum_alpha_delta_px"]:
                    only, tonly, td = cd, p, d
            play(arm, A)

            # tail tip in pixels of the downsampled image
            def px(p):
                co = bpy.context.scene.camera.matrix_world.inverted() @ p
                s = bpy.context.scene.camera.data.ortho_scale
                return Vector((co.x / s * (W // (H // SQUINT)),
                               co.y / s * (W // (H // SQUINT))))
            tipmove = (px(tip[fmin][1]) - px(tip[fmax][1])).length
            fig_px = int(np.count_nonzero(m[fmax].any(axis=1)))
            read["%s_%s" % (tag, vname)] = dict(
                clip=A.name, azim=azim, elev=ELEV, frames=[f0, f1],
                extreme_frames=[fmin, fmax],
                figure_height_px=fig_px,
                mm_per_px=round(body_h * 1000.0 / max(fig_px, 1), 2),
                tail_tip_px=round(tipmove, 3),
                silhouette_change_pct=round(sil, 3),
                silhouette_px_changed=sd, silhouette_union_px=su,
                wave_coverage=wave,
                tail_only_binary_pct=round(tonly, 3),
                tail_only_binary_px=td,
                tail_only_coverage=only)
            cells[(tag, vname)] = (frames, shots, [m[f] for f in frames])

    # ------------------------------------------------------------- compose ---
    order = [(t, v) for t, _ in PAIRS for v, _a in VIEWS]
    band = SQUINT * UP + 8
    strip = Image.new("RGB", (COLS * W, len(order) * (H + band + 26)), (250, 250, 250))
    dr = ImageDraw.Draw(strip)
    y = 0
    for tag, vname in order:
        frames, shots, masks = cells[(tag, vname)]
        r = read["%s_%s" % (tag, vname)]
        dr.text((6, y + 6), "%s  %s  azim %d elev %d   |   figure %d px   tail tip "
                            "%.2f px   silhouette %.1f%%   TAIL-ONLY: %d px change "
                            "coverage >10%%, worst %.0f%% on one px"
                % (tag.upper(), vname, r["azim"], ELEV, r["figure_height_px"],
                   r["tail_tip_px"], r["silhouette_change_pct"],
                   r["tail_only_coverage"]["px_over_10pct"],
                   100.0 * r["tail_only_coverage"]["max_alpha_delta"]),
                fill=(20, 20, 20))
        for ci, p in enumerate(shots):
            im = Image.open(p).convert("RGBA")
            bg = Image.new("RGB", im.size, (250, 250, 250))
            bg.paste(im, (0, 0), im)
            strip.paste(bg, (ci * W, y + 22))
            dr.text((ci * W + 6, y + 26), "f%d" % frames[ci], fill=(90, 90, 90))
            mk = masks[ci]
            th = Image.fromarray((np.where(mk, 40, 235)).astype("uint8"), "L")
            th = th.resize((mk.shape[1] * UP, SQUINT * UP), Image.NEAREST)
            strip.paste(th.convert("RGB"),
                        (ci * W + (W - mk.shape[1] * UP) // 2, y + 22 + H + 4))
        y += H + band + 26
    strip.save(OUT)

    for f in os.listdir(TMP):                      # the owner's disk runs full
        os.remove(os.path.join(TMP, f))
    os.rmdir(TMP)

    rep = json.load(open(REPORT))
    rep["read_44px"] = dict(
        method="BLENDER_WORKBENCH, measure_tier_read.py's camera formula, "
               "ortho solved once on the body across both clips; alpha "
               "box-downsampled to a 44 px image height, threshold 0.5; spear "
               "excluded from the mask and the solve, kept in the strip",
        views=read, strip=OUT)
    json.dump(rep, open(REPORT, "w"), indent=1)
    print("READ_JSON", json.dumps(read, indent=1))
    print("WROTE", OUT)


main()
