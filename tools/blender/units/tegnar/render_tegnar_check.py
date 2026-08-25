"""The Tegnar beside the ORC and the human spearman.

    blender -b --factory-startup --python render_tegnar_check.py

Writes `production\\tegnar_check.png`.

WHY ALL THREE, IN ONE SCENE, THROUGH ONE CAMERA
-----------------------------------------------
Caleb's acceptance for the 8/24 rework is *"almost looks like how the orc does
but black and not green"* -- which is a claim about a COMPARISON and cannot be
judged from a solo render.  Three separate renders pasted side by side would each
be fitted to their own subject and both the scale claim and the hue claim would
be invisible.  So: one scene, one orthographic camera, one ortho scale, and the
figures at their true relative heights.

The orc and the human are APPENDED at render time from their own shipped blends
and are never saved into `tegnar_units.blend`.  Every other race blend in this
project carries a stale copy of its donor; the Tegnar blend does not, and this
script is why it does not have to.

The bottom strip is the 44 px acceptance instrument.  All three are shrunk
TOGETHER at a shared px/metre, so the Tegnar's 59.6 px against the human's 44 px
is what you actually see, and so is what survives of each silhouette.
"""
import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import unit_lib as L                                            # noqa: E402
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tegnar_spec as TS                                        # noqa: E402

ROOT = r"D:\Projects\BP_RTS_Dark_Shadows"
TEG = os.path.join(ROOT, r"assets\models\units\tegnar\tegnar_units.blend")
HUMAN = os.path.join(ROOT, r"assets\models\units\human_empire\human_empire_units.blend")
HORDE = os.path.join(ROOT, r"assets\models\units\horde\horde_units.blend")
OUT = os.path.join(ROOT, "production", "tegnar_check.png")
TMP = os.path.join(os.environ.get("TEMP", "."), "bp_tegnar_check")

HUMAN_OBJS = ["he_spearman_body", "he_spearman_helm", "he_spearman_spear"]
HUMAN_RIG = "PSXRig_spearman"
ORC_OBJS = ["or_bruiser_body", "or_bruiser_tusks", "or_bruiser_crude_cap",
            "or_bruiser_choppa", "or_bruiser_hide_belt", "or_bruiser_lashed_plates",
            "or_bruiser_pauldron_l", "or_bruiser_bracer_r"]
ORC_RIG = "PSXRig_orc"

ORTHO = TS.TEGNAR_H + 0.32   # metres of visible height: figure + headroom
RES = (940, 900)
HUMAN_X = 1.95          # metres to the Tegnar's left  (a 1.61 m T-pose span)
ORC_X = -1.95           # and the orc to its right
VIEWS = (("front", 0), ("three-quarter", 40), ("profile", 90), ("back", 180))


def append(blend, objs, rig, x):
    d = blend + os.sep + "Object" + os.sep
    before = {o.name for o in bpy.data.objects}
    bpy.ops.wm.append(directory=d, files=[{"name": n} for n in objs + [rig]],
                      link=False)
    got = [o for o in bpy.data.objects if o.name not in before]
    r = bpy.data.objects[rig]
    # the ORC's own roster layout already puts its geometry at x ~1.5; measure and
    # CENTRE it, or "move it to -1.62" silently means "move it to -0.12".
    r.location.x = 0.0
    bpy.context.view_layer.update()
    xs = [(o.matrix_world @ Vector(c)).x for o in got if o.type == 'MESH'
          for c in o.bound_box]
    r.location.x = x - (min(xs) + max(xs)) / 2.0
    bpy.context.view_layer.update()
    return [o.name for o in got if o.type == 'MESH']


def frame(names):
    dg = bpy.context.evaluated_depsgraph_get()
    pts = [bpy.data.objects[n].evaluated_get(dg).matrix_world @ Vector(c)
           for n in names for c in bpy.data.objects[n].bound_box]
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return lo, hi


def main():
    from PIL import Image, ImageDraw
    os.makedirs(TMP, exist_ok=True)
    bpy.ops.wm.open_mainfile(filepath=TEG)
    teg = [o.name for o in bpy.data.objects if o.type == 'MESH']
    hum = append(HUMAN, HUMAN_OBJS, HUMAN_RIG, HUMAN_X)
    orc = append(HORDE, ORC_OBJS, ORC_RIG, ORC_X)
    everyone = teg + hum + orc

    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_WORKBENCH'
    sc.display.shading.light = 'STUDIO'
    sc.display.shading.color_type = 'TEXTURE'
    sc.display.shading.show_cavity = False
    sc.render.resolution_x, sc.render.resolution_y = RES
    sc.render.film_transparent = True
    sc.view_settings.view_transform = L.RENDER_VIEW_TRANSFORM

    lo, hi = frame(everyone)
    print(f"scene bbox {tuple(round(v,3) for v in lo)} .. {tuple(round(v,3) for v in hi)}")
    for tag, names in (("TEGNAR", teg), ("HUMAN", hum), ("ORC", orc)):
        a, b = frame(names)
        print(f"  {tag:7s} top z {b.z:.4f} m   x {a.x:+.3f}..{b.x:+.3f}")
    thi, hhi, ohi = frame(teg)[1], frame(hum)[1], frame(orc)[1]
    print(f"  ratio tegnar/human {thi.z/hhi.z:.4f}   tegnar/orc {thi.z/ohi.z:.4f}")

    ctr = Vector((0.0, (lo.y + hi.y) / 2, ORTHO / 2 - 0.06))
    shots = {}
    for tag, az in VIEWS:
        for o in list(bpy.data.objects):
            if o.type in ('CAMERA', 'LIGHT'):
                bpy.data.objects.remove(o, do_unlink=True)
        cd = bpy.data.cameras.new("C")
        cd.type = 'ORTHO'
        cd.ortho_scale = ORTHO * RES[0] / RES[1]
        cam = bpy.data.objects.new("C", cd)
        sc.collection.objects.link(cam)
        a = math.radians(az)
        cam.location = ctr + Vector((math.sin(a), -math.cos(a), 0)) * 11.0
        cam.rotation_euler = (ctr - cam.location).normalized().to_track_quat(
            '-Z', 'Y').to_euler()
        sc.camera = cam
        p = os.path.join(TMP, f"{tag}.png")
        sc.render.filepath = p
        bpy.ops.render.render(write_still=True)
        shots[tag] = p

    # A HEAD SHOT, because the head IS the rework and 900 px of full figure gives
    # it about 60.  Framed on the Tegnar's own head with the orc alongside, which
    # is the only way to judge "like the orc but black".
    for o in list(bpy.data.objects):
        if o.type in ('CAMERA', 'LIGHT'):
            bpy.data.objects.remove(o, do_unlink=True)
    hl, hh = frame([n for n in teg if n.endswith(("_helm", "_muzzle", "_ears", "_tusks"))])
    cd = bpy.data.cameras.new("CH")
    cd.type = 'ORTHO'
    cd.ortho_scale = 2.20
    cam = bpy.data.objects.new("CH", cd)
    sc.collection.objects.link(cam)
    hc = Vector((-0.82, 0.0, (hl.z + hh.z) / 2 - 0.06))
    cam.location = hc + Vector((0.36, -1.0, 0.05)).normalized() * 11.0
    cam.rotation_euler = (hc - cam.location).normalized().to_track_quat('-Z', 'Y').to_euler()
    sc.camera = cam
    sc.render.resolution_x, sc.render.resolution_y = 940, 430
    sc.render.filepath = os.path.join(TMP, "heads.png")
    bpy.ops.render.render(write_still=True)

    W, H = RES
    pad, header = 8, 30
    heads = Image.open(os.path.join(TMP, "heads.png")).convert("RGBA")
    # THE STRIP MUST BE TALL ENOUGH FOR THE 96 px ROW.  At 170 px the tallest
    # sample ran off the bottom of the sheet and the acceptance instrument was
    # cropped in half -- caught by looking at the file that was about to be
    # presented, not by any number.
    m_per_px0 = ORTHO / RES[1]
    strip_h = int(RES[1] * (96 / (1.7999 / m_per_px0)) * 2) + 24
    sheet = Image.new("RGB",
                      (len(VIEWS) * (W + pad) + pad,
                       header + H + pad + heads.height + pad + strip_h + pad),
                      (58, 58, 64))
    d = ImageDraw.Draw(sheet)
    d.text((pad + 4, 8),
           f"TEGNAR UMEN RIDER (centre) {TS.TEGNAR_H:.4f} m   |   human spearman (left) 1.7999 m"
           "   |   ORC BRUISER (right) 1.8709 m   --   one scene, one camera, one "
           "ortho scale.   BLACK, NOT GREEN.", fill=(238, 238, 238))
    for i, (tag, _) in enumerate(VIEWS):
        x = pad + i * (W + pad)
        im = Image.open(shots[tag]).convert("RGBA")
        sheet.paste(im, (x, header), im)
        d.text((x + 6, header + H - 18), tag, fill=(230, 210, 160))

    y = header + H + pad
    sheet.paste(heads, (pad, y), heads)
    d.text((pad + 6, y + 6), "HEAD: Tegnar beside the orc -- ape/ogre skull, brow "
                             "shelf, short broad pug muzzle, five-blade comb",
           fill=(230, 210, 160))
    y += heads.height + pad

    # --- the 44 px instrument.  Crop all three TOGETHER at a shared px/metre; a
    #     version that crops each figure to its own bbox and normalises heights is
    #     the version of this test that lies.
    src = Image.open(shots["front"]).convert("RGBA")
    trio = src.crop(src.getbbox())
    m_per_px = ORTHO / H
    x = pad + 130
    for px_human in (96, 64, 44):
        s = px_human / (1.7999 / m_per_px)
        im = trio.resize((max(1, int(trio.width * s)), max(1, int(trio.height * s))),
                         Image.LANCZOS)
        im = im.resize((im.width * 2, im.height * 2), Image.NEAREST)
        sheet.paste(im.convert("RGB"), (x, y + max(0, (strip_h - im.height) // 2)), im)
        d.text((x - 118, y + 70), f"human {px_human} px\ntegnar "
                                  f"{px_human*TS.SCALE:.0f} px", fill=(210, 210, 210))
        x += im.width + 60
    sheet.save(OUT)
    print("wrote", OUT, sheet.size, f"{os.path.getsize(OUT):,} B")


if __name__ == "__main__":
    main()
