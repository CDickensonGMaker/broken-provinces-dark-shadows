"""The armed + armoured lizardman spearman beside the human spearman, for Caleb.

    blender -b --factory-startup --python render_lizard_spearman_check.py

-> D:\\Projects\\BP_RTS_Dark_Shadows\\production\\lizard_spearman_check.png

Same instrument as `render_skeleton_warrior_check.py`, same laws, and for the same
reasons -- each figure rendered FROM ITS OWN SHIPPING BLEND, isolated to its export
set, at one fixed orthographic scale on one ground line.  REST rows compare the
MODELS; the IDLE row is each unit's own config idle at its SETTLED frame, because
a held weapon judged in T-pose cannot read.

The bottom strip is the acceptance instrument: 96 / 64 / 44 px of figure height.
"""
import math
import os
import sys

import bpy
from mathutils import Euler, Quaternion, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import unit_lib as L                                          # noqa: E402

ROOT = r"D:\Projects\BP_RTS_Dark_Shadows"
CFG_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "configs")
CLIP_BLEND = os.path.join(ROOT, r"assets\models\units\human_empire\human_empire_units.blend")
OUT = os.path.join(ROOT, "production", "lizard_spearman_check.png")
TMP = os.path.join(os.environ.get("TEMP", "."), "bp_lizard_check")

ORTHO = 2.60                 # the shouldered spear is 2.25 m and must fit the frame
RES = (470, 580)

ROWS = (("REST  front", "rest", 0),
        ("REST  side", "rest", 90),
        ("IDLE  3/4", "idle", 40))

FIGURES = [
    ("HUMAN SPEARMAN", "1_human_spearman.json", "approved 8/18 -- the blueprint"),
    ("LIZARD SPEARMAN", "5_lizardman_spearman.json", "armed + t2 armour 8/24"),
]


def export_set(cfg):
    return ({cfg["body"]}
            | {g["name"] for g in cfg.get("gear", [])}
            | {g["name"] for g in cfg.get("gear_import", [])}
            | ({cfg["helm"]["name"]} if cfg.get("helm") else set())
            | {n for n, _ in L.armour_pieces(cfg)}
            | set(cfg.get("extra_meshes", [])))


def bind_action(arm, name):
    """Blender 5 actions are SLOTTED -- assigning the action alone leaves the slot
    unbound and the rig silently plays its rest pose."""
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
    return sum(1 for b in arm.pose.bones
               if (b.rotation_quaternion - Quaternion((1, 0, 0, 0))).magnitude > 1e-5
               or b.location.length > 1e-5)


def clear_pose(arm):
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
    prev, cur = heads(lo - step), heads(lo)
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
        f"({posed_bones(arm)} bones off)")

    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_WORKBENCH'
    sc.display.shading.light = 'STUDIO'
    sc.display.shading.color_type = 'TEXTURE'
    sc.display.shading.show_cavity = False
    # WORKBENCH'S STUDIO SPECULAR MANUFACTURES A FALSE DEFECT ON FLAT PSX ART.
    # Measured: the pavise's `wpn_reed_bitumen` is L 35.6 rendered face-on and
    # L 105.0 in the three-quarter row -- a 3x lift purely from the studiolight's
    # specular lobe, which turned a bitumen-black board into a mid-grey one and
    # would have had the armour language judged and rejected on a lighting rig.
    # These assets ship to an unlit/flat shader, so the highlight depicts nothing.
    if hasattr(sc.display.shading, "show_specular_highlight"):
        sc.display.shading.show_specular_highlight = False
    sc.render.resolution_x, sc.render.resolution_y = RES
    sc.render.film_transparent = True
    sc.view_settings.view_transform = L.RENDER_VIEW_TRANSFORM

    clip = (cfg.get("anim") or {}).get("idle")
    frame = None
    if clip:
        act = bind_action(arm, clip)
        frame, cost = settled_frame(arm, act)
        print(f"  {cfg['name']}: idle {clip} settled at f{frame} "
              f"(travel {cost*1000:.0f} mm)")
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
    pad, gut, head = 8, 78, 100
    cols, rows = len(FIGURES), len(ROWS)
    sq_h = 3 * 112 + 30
    foot_h = 90
    sheet_w = gut + cols * (W + pad) + pad
    sheet_h = head + rows * (H + 22) + 26 + sq_h + foot_h
    sheet = Image.new("RGB", (sheet_w, sheet_h), (52, 56, 50))
    d = ImageDraw.Draw(sheet)
    d.text((pad, 6), "BROKEN PROVINCES -- LIZARDMEN, WAVE 0", fill=(238, 240, 214))
    d.text((pad, 20), "t2 DREADFEN LINE spearman beside the approved human "
                      "spearman.  Same ortho scale (2.60 m), same ground line.",
           fill=(184, 194, 178))
    d.text((pad, 33), "Each figure from its OWN shipping blend, isolated to its "
                      "export set.  REST rows compare the MODELS; the IDLE row is "
                      "each unit's own config idle at its settled frame.",
           fill=(184, 194, 178))
    d.text((pad, 46), "Armour language: research 3.4 -- HARVEST hide plates + "
                      "GROW plaited fibre, bitumen-black L38-42, bone/tooth L185, "
                      "OPEN crown (no enclosed helm: the snout forbids one), "
                      "tail root left bare.", fill=(206, 200, 150))

    for i, (label, _, note) in enumerate(FIGURES):
        x = gut + i * (W + pad)
        tris, (clip, frame) = facts[i]
        d.text((x + 4, head - 24), f"{label}   ({note})", fill=(246, 238, 198))
        d.text((x + 4, head - 11),
               f"{sum(tris.values())} tris = " + " + ".join(
                   f"{n.split('_', 2)[-1]} {t}" for n, t in sorted(tris.items()))
               + f"   |   idle {clip} f{frame}", fill=(168, 178, 172))
    for r, (label, _, _) in enumerate(ROWS):
        y = head + r * (H + 22)
        d.text((pad, y + H // 2 - 4), label, fill=(206, 208, 200))
        for i in range(cols):
            im = Image.open(shots[i][label]).convert("RGBA")
            sheet.paste(im, (gut + i * (W + pad), y), im)

    y = head + rows * (H + 22) + 4
    d.text((pad, y), "SQUINT TEST -- the acceptance instrument.  Each figure "
                     "cropped to its own bbox, shrunk to the stated pixel height, "
                     "nearest-upscaled 2x.", fill=(232, 216, 156))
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
                d.text((x, yy - 11), name, fill=(158, 168, 160))
            x += max(s.width, 60) + 30

    fy = y0 + 3 * band + 6
    d.text((pad, fy), "MEASURED  (nothing on the signed body moved -- fingerprint, "
                      "vertex hash and UV hash are bit-identical end to end)",
           fill=(238, 208, 148))
    for k, line in enumerate((
        "1. SPEAR grip is RUNG 2, not rung 1: the rest bones ARE bit-identical to "
        "his (max delta 0.000000000) but the weapon is not -- his is 50 tris on "
        "local Z, this is the armory bone_spear, 84 tris on local Y.",
        "   Transferred: his angles verbatim, his hand at f = 0.181 of the shaft, "
        "and the SURFACE relationship.  Surface-to-fist 9.62 mm against his own "
        "9.63 mm, inside the 9-14 mm register.",
        "2. PAVISE is the round_shield disc reshaped to a 0.50 x 1.05 m tall oval "
        "by editing the duplicated mesh -- research 3.4 calls the tall oval slab "
        "the whole 44-px job of this tier.",
        "3. NOT WORN, AND WHY: the library's lizard t4/t5 are jade_*, golden_* and "
        "plume_cape.  Section 3.6 bans gold, turquoise and feathers outright -- "
        "ours are FEN, not JUNGLE.  Those pieces need re-cutting.",
    )):
        d.text((pad + 8, fy + 15 + k * 13), line, fill=(184, 194, 186))
    sheet.save(OUT)
    print("wrote", OUT, sheet.size)


if __name__ == "__main__":
    main()
