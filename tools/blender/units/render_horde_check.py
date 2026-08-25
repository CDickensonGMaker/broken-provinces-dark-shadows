"""The armed, armoured horde beside the approved human spearman, for Caleb's eye.

    blender -b --factory-startup --python render_horde_check.py -- [orc|goblin|both]

->  production/orc_bruiser_check.png
    production/goblin_check.png

Adapted from `render_skeleton_warrior_check.py`, which is the proven sheet, and
it keeps that script's laws:

* each figure is rendered FROM ITS OWN SHIPPING BLEND, isolated to its export
  set -- never from REVIEW_LINEUP.blend, which is an appended snapshot and goes
  stale the moment a race blend changes, and never showing the other race's stale
  copy that happens to sit in the same file;
* same orthographic scale and the same ground line for both men, so a height
  difference is a height difference and not a framing artefact;
* REST rows compare the MODELS (identity pose, no confound); the IDLE row is each
  unit's own `anim.idle`, because a held weapon judged in T-pose cannot read;
* the idle frame is chosen by MEASUREMENT -- the settled frame, least total bone
  travel against its neighbours over the middle 80 % -- not by taking frame 1;
* the bottom strip is the acceptance instrument: 96 / 64 / 44 px of figure
  height, nearest-upscaled.

THE FILE IS NEVER SAVED.  The human master is opened read-only for its half of
the sheet and closed.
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
HUMAN_BLEND = os.path.join(ROOT, r"assets\models\units\human_empire\human_empire_units.blend")
TMP = os.path.join(os.environ.get("TEMP", "."), "bp_horde_check")

ORTHO = 2.05                 # metres of visible height, fixed so figures compare
RES = (470, 580)

ROWS = (("REST  front", "rest", 0),
        ("REST  side", "rest", 90),
        ("IDLE  3/4", "idle", 40))

#: sRGB luminance candidates for the horde's IRON, offered for his eye.  The
#: shipped value is whichever the config names; the strip renders all four so the
#: choice is his and not a number I argued myself into.
LADDER_L = (45.0, 68.0, 95.0, 125.0)


def srgb(x):
    return x * 12.92 if x <= 0.0031308 else 1.055 * max(x, 0.0) ** (1 / 2.4) - 0.055


def srgb_lum(rgb):
    return sum(c * srgb(v) for c, v in zip((0.2126, 0.7152, 0.0722), rgb)) * 255.0


def solve_tone_scale(rgb, _unused=None, target=None):
    """One scalar on the LINEAR colour -- moves V, leaves H and S alone."""
    lo, hi = 1e-4, 60.0
    for _ in range(90):
        mid = (lo + hi) / 2
        if srgb_lum([c * mid for c in rgb]) < target:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2

SHEETS = {
    "orc": dict(
        out="orc_bruiser_check.png",
        title="BROKEN PROVINCES -- HORDE: THE ORC BRUISER",
        figures=[("HUMAN SPEARMAN", "1_human_spearman.json", "approved 8/18"),
                 ("ORC BRUISER", "4_orc_bruiser.json", "body approved 8/18, armed + armoured 8/24")],
        notes=[
            "ARMOUR LANGUAGE (research sec 2.3): dwarf factory plate, re-riveted wrong.  ASYMMETRY IS THE RULE -- ONE pauldron (left, iron)",
            "  against ONE bracer (right, hide), a lashed plate across the chest, a cap that clears the tusks.  146 tris over 434 + 6 + 84.",
            "1. NO Kelly slit-visor BOX HELM, and this is the one deviation from the tier table.  The library's only open-face orc helm",
            "   (t4_crude_helm) reaches z 1.593 -- 72 mm BELOW the painted mouth at z 1.665, 21.2 mm from the tusks -- so it would bury the",
            "   tusk emergence you asked for on 8/18.  t3_crude_cap is used instead: z 1.675..1.899, clears the tusks by 50.1 mm.",
            "2. THE BRIGHT-IRON EDGE-WEAR (L 160-190 on every plate rim) and the BRASS EDGING are NOT here.  The armour library is",
            "   texture-free by design -- 17 flat materials, zero images -- so there is no surface to put a rim on.  Needs an armour atlas.",
            "3. The choppa is the armory's own 0.795 m, carried on a 1.05 rig = 0.835 m: 0.45x his height against the human's 0.55x.",
            "   Nothing was rescaled (that would be geometry, and Wave 0 is wiring).  Flagged for your eye, not corrected unilaterally.",
        ]),
    "goblin": dict(
        out="goblin_check.png",
        title="BROKEN PROVINCES -- HORDE: THE GOBLIN SPEARMAN",
        figures=[("HUMAN SPEARMAN", "1_human_spearman.json", "approved 8/18"),
                 ("GOBLIN SPEARMAN", "34_goblin_spearman.json", "body approved 8/18, armed + armoured 8/24")],
        notes=[
            "THE APPROVED INVERSION (decree 8/24 item 2): goblins wear dwarf gear that FITS.  This set is deliberately COMPLETE, MATCHED",
            "  and SYMMETRICAL -- corslet, belt, BOTH pauldrons, BOTH bracers, tasset, BOTH greaves, 274 tris -- against the orc's four",
            "  mismatched scraps.  He is better equipped than the orc and that is the joke landing without a word of text.",
            "1. THE HEAD IS A BROAD POT, never an enclosed helm: your ruling ('goblin t4/t5 helms swallow the head') plus research sec 2.3.",
            "   Measured, big_helm stands 142.2 mm off the body against the pot's 105.6 -- the pot is a brim that sits AROUND the skull.",
            "2. HIS BODY IS DARKER THAN THE ORC'S (mean L 88.9 vs 111.9) so 'goblins run lighter overall' is NOT satisfied at the body.",
            "   His leather and rag are toned to L 100 against the orc's 56, which is as far as Wave 0 can carry it without moving an",
            "   approved sheet.  Flagged, not fixed.",
            "3. His spear is 2.05 m on a 1.325 m man = 1.55x his height, against the human's 1.25x.  That is how the fork built it and no",
            "   vertex was touched here; it reads as a pike, which suits a small man in a shield wall.  Your call.",
        ]),
}


def export_set(cfg):
    return ({cfg["body"]}
            | {g["name"] for g in cfg.get("gear", [])}
            | {g["name"] for g in cfg.get("gear_import", [])}
            | ({cfg["helm"]["name"]} if cfg.get("helm") else set())
            | {n for n, _ in L.armour_pieces(cfg)}
            | set(cfg.get("extra_meshes", [])))


def bind_action(arm, name):
    """Blender 5 actions are SLOTTED.  Assigning the action alone leaves the slot
    unbound: the rig plays its rest pose while every read says the action is
    assigned.  The unit's own blend is searched first -- the horde clips live in
    the horde files, not in the human library."""
    if name not in bpy.data.actions:
        with bpy.data.libraries.load(HUMAN_BLEND, link=False) as (src, dst):
            assert name in src.actions, f"no action {name!r} in this blend or the human library"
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
    """`animation_data.action = None` does NOT clear the pose -- unassigning leaves
    the last evaluated channel values on the pose bones, and a 'rest baseline'
    taken that way once measured 32.5 deg of spine pitch on the human.  Write the
    channels back to identity, then ASSERT it took."""
    from mathutils import Euler, Quaternion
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
    prev, cur = heads(max(f0, lo - step)), heads(lo)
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
    sc.view_settings.view_transform = L.RENDER_VIEW_TRANSFORM   # never AgX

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

    # HEIGHT IS MEASURED AT REST, deliberately.  The first version of this sheet
    # took it after the row loop, i.e. in the IDLE crouch, and printed the orc at
    # 1.703 m against his true 1.871 -- a wrong number stated with total
    # confidence, on the one row that exists to compare the two MODELS.
    clear_pose(arm)
    bpy.context.scene.frame_set(1)
    bpy.context.view_layer.update()
    dgt = bpy.context.evaluated_depsgraph_get()
    ev = bpy.data.objects[cfg["body"]].evaluated_get(dgt)
    me = ev.to_mesh()
    zs = [(ev.matrix_world @ v.co).z for v in me.vertices]
    height = max(zs) - min(zs)
    ev.to_mesh_clear()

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

    # ---- THE VALUE LADDER -------------------------------------------------- #
    # The armour's luminance target is the one number in this build chosen by
    # ARGUMENT rather than measured off something he has signed.  Research puts
    # dwarf munition paint at L 40-55 and its bright wear-through at 160-190; the
    # library is texture-free, so one flat facet has to stand in for both, and
    # where in between it sits is a judgement.  Offered as a strip at the
    # acceptance size rather than filed as settled.
    ladder = []
    tone = {k: v for k, v in (cfg.get("armour_tone") or {}).items()
            if isinstance(v, (int, float)) and "iron" in k}
    if tone:
        anchor = max(tone.values())
        clear_pose(arm)
        bpy.context.scene.frame_set(1)
        for target in LADDER_L:
            for k, v in tone.items():
                m = bpy.data.materials.get(k)
                if not m:
                    continue
                bsdf = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
                rgb = list(bsdf.inputs["Base Color"].default_value[:3])
                want = target * v / anchor          # hold the crude/pitted gap
                s = solve_tone_scale(rgb, target=want)
                new = [min(1.0, c * s) for c in rgb]
                bsdf.inputs["Base Color"].default_value = (*new, 1.0)
                m.diffuse_color = (*new, 1.0)
            bpy.context.view_layer.update()
            dg = bpy.context.evaluated_depsgraph_get()
            pts = [bpy.data.objects[n].evaluated_get(dg).matrix_world @ Vector(c)
                   for n in keep for c in bpy.data.objects[n].bound_box]
            lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
            hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
            ctr = Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, ORTHO / 2))
            cd = bpy.data.cameras.new("C")
            cd.type = 'ORTHO'
            cd.ortho_scale = ORTHO
            cam = bpy.data.objects.new("C", cd)
            sc.collection.objects.link(cam)
            cam.location = ctr + Vector((0, -1, 0)) * 6.0
            cam.rotation_euler = (ctr - cam.location).normalized().to_track_quat('-Z', 'Y').to_euler()
            sc.camera = cam
            p = os.path.join(TMP, f"{tag}_L{int(target)}.png")
            sc.render.filepath = p
            bpy.ops.render.render(write_still=True)
            bpy.data.objects.remove(cam, do_unlink=True)
            ladder.append((target, p))
    return out, tris, (clip, frame), height, ladder


def build_sheet(key):
    from PIL import Image, ImageDraw
    spec = SHEETS[key]
    os.makedirs(TMP, exist_ok=True)
    out_path = os.path.join(ROOT, "production", spec["out"])
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    shots, facts, ladders = {}, {}, {}
    for i, (label, cfgname, note) in enumerate(spec["figures"]):
        cfg = L.load_config(os.path.join(CFG_DIR, cfgname))
        shots[i], tris, anim, h, lad = render_figure(cfg, f"{key}{i}")
        facts[i] = (tris, anim, h)
        if lad:
            ladders[i] = (cfg.get("armour_tone", {}), lad)

    W, H = RES
    pad, gut, head = 8, 74, 96
    cols, rows = len(spec["figures"]), len(ROWS)
    sq_h = 3 * 108 + 30
    lad_h = (150 if ladders else 0)
    foot_h = 34 + 13 * len(spec["notes"]) + lad_h
    sheet_w = gut + cols * (W + pad) + pad
    sheet_h = head + rows * (H + 22) + 26 + sq_h + foot_h
    sheet = Image.new("RGB", (sheet_w, sheet_h), (56, 56, 62))
    d = ImageDraw.Draw(sheet)
    d.text((pad, 6), spec["title"], fill=(245, 238, 210))
    d.text((pad, 20), "Beside the approved human spearman.  Same ortho scale "
                      "(2.05 m of visible height), same ground line.",
           fill=(186, 190, 200))
    d.text((pad, 33), "Each figure rendered from its OWN shipping blend, isolated "
                      "to its export set.  REST rows compare the MODELS; the IDLE "
                      "row is each unit's own config idle at its settled frame.",
           fill=(186, 190, 200))

    for i, (label, _, note) in enumerate(spec["figures"]):
        x = gut + i * (W + pad)
        tris, (clip, frame), h = facts[i]
        d.text((x + 4, head - 37), f"{label}   ({note})", fill=(248, 236, 196))
        d.text((x + 4, head - 24), f"{sum(tris.values())} tris   {h:.3f} m tall   "
                                   f"idle {clip} f{frame}", fill=(170, 176, 188))
        parts = " + ".join(f"{n.split('_', 2)[-1]} {t}" for n, t in sorted(tris.items()))
        d.text((x + 4, head - 11), parts[:118], fill=(150, 156, 168))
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
            crops.append((f"{spec['figures'][i][0].split()[0].lower()} "
                          f"{label.split()[0].lower()}", c.crop(c.getbbox())))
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
                d.text((x, yy - 11), name, fill=(158, 164, 176))
            x += max(s.width, 60) + 30

    fy = y + 3 * band + 6
    if ladders:
        i = max(ladders)
        tone, lad = ladders[i]
        shipped = max(v for k, v in tone.items()
                      if isinstance(v, (int, float)) and "iron" in k)
        d.text((pad, fy), "HOW DARK IS THE IRON -- ANSWERED.  You picked the L 95 rung "
                          "on 2026-08-24 and it is now what both horde figures ship.  The "
                          "ladder stays on the sheet so the",
               fill=(238, 216, 162))
        d.text((pad, fy + 13), f"choice can be re-read against the other three, not "
               f"re-litigated.  Currently shipping L {shipped:.0f}.  Same figure, same "
               f"light, four values, at 96 px and 44 px.",
               fill=(238, 216, 162))
        fy += 30
        x = gut
        for target, p in lad:
            c = Image.open(p).convert("RGBA")
            c = c.crop(c.getbbox())
            big = c.resize((max(1, int(c.width * 96 / c.height)), 96), Image.LANCZOS)
            sm = c.resize((max(1, int(c.width * 44 / c.height)), 44), Image.LANCZOS)
            sm = sm.resize((sm.width * 2, sm.height * 2), Image.NEAREST)
            sheet.paste(big.convert("RGB"), (x, fy + 12), big)
            sheet.paste(sm.convert("RGB"), (x + big.width + 10, fy + 12), sm)
            tag = f"L {target:.0f}" + ("   <- SHIPPED" if abs(target - shipped) < 0.5 else "")
            d.text((x, fy), tag, fill=(248, 236, 196) if abs(target - shipped) < 0.5
                   else (170, 176, 188))
            x += big.width + sm.width + 46
        fy += 128
    d.text((pad, fy), "OPEN FOR YOUR EYE  (measured; nothing here was changed "
                      "unilaterally -- the approved body, sheet and hunch are "
                      "untouched)", fill=(240, 206, 150))
    for k, line in enumerate(spec["notes"]):
        d.text((pad + 8, fy + 15 + k * 13), line, fill=(184, 190, 200))
    sheet.save(out_path)
    print("wrote", out_path, sheet.size)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    which = [a for a in argv if a in SHEETS] or ["orc", "goblin"]
    for k in which:
        build_sheet(k)


if __name__ == "__main__":
    main()
