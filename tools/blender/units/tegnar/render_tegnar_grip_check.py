"""HIS SWORD HOLD BESIDE THE TEGNAR'S, in the same rest pose, one camera.

    blender -b --factory-startup --python render_tegnar_grip_check.py

Writes `production\\tegnar_grip_check.png`.

CALEB, 2026-08-24: *"the tegner sword placements need to match the human empire
placements too... all these races have the same animations and weapon placements
as the original... that scales with the units sizes etc."*

That is a claim about a COMPARISON, so it is rendered as one -- his signed
`human_swordsman` and the Tegnar in one scene, one camera, at their true relative
heights, cropped to the sword arm.  `compare like poses, never in isolation`
(memory: `compare-like-poses-before-calling-it-broken`): a horizontal blade in a
T-pose looks odd on its own and is exactly right beside the figure it was copied
from.

The numbers are underneath, from the clean-room palm gate, not from the tool that
made the placement.
"""
import json
import math
import os
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
import tegnar_spec as TS                                        # noqa: E402

ROOT = r"D:\Projects\BP_RTS_Dark_Shadows"
TEG = os.path.join(ROOT, r"assets\models\units\tegnar\tegnar_units.blend")
HUM = os.path.join(ROOT, r"assets\models\units\human_empire\human_empire_units.blend")
GATE = os.path.join(ROOT, "production", "palm_gate_tegnar_units.json")
OUT = os.path.join(ROOT, "production", "tegnar_grip_check.png")
TMP = os.path.join(os.environ.get("TEMP", "."), "bp_tegnar_grip")

TG = ["PSXRig_tegnar", "tg_umen_rider_body", "tg_umen_rider_muzzle",
      "tg_umen_rider_ears", "tg_umen_rider_tusks", "tg_umen_rider_helm",
      "tg_umen_rider_yoke", "tg_umen_rider_cloak", "tg_umen_rider_apron",
      "tg_umen_rider_belt", "tg_umen_rider_sabre"]
HU = ["PSXRig_swordsman", "he_swordsman_body", "he_swordsman_sword"]


def append(blend, names, x):
    before = set(bpy.data.objects)
    bpy.ops.wm.append(directory=blend + os.sep + "Object" + os.sep,
                      files=[{"name": n} for n in names], link=False)
    new = [o for o in bpy.data.objects if o not in before]
    for o in new:                        # `wm.append` drags parents; drop strays
        if o.name.split(".")[0] not in names:
            bpy.data.objects.remove(o, do_unlink=True)
    # SET the x, never add to it.  Each roster blend parks its figures at their
    # own layout offsets -- his swordsman sits at x ~ 1.55 in his file -- so
    # `+= 2.4` put him at 3.95 and he rendered off the edge of a 5.6 m frame
    # while the panel claimed to be a comparison.
    for o in [o for o in bpy.data.objects if o not in before and o.parent is None]:
        o.location.x = x
    bpy.context.view_layer.update()


def main():
    bpy.ops.wm.read_homefile(use_empty=True)
    append(TEG, TG, 0.0)
    append(HUM, HU, 2.9)
    sc = bpy.context.scene
    for o in bpy.data.objects:
        if o.type == 'ARMATURE':
            o.hide_render = True
    sc.render.engine = 'BLENDER_WORKBENCH'
    sh = sc.display.shading
    sh.light = 'STUDIO'; sh.color_type = 'TEXTURE'
    sh.show_specular_highlight = False
    sc.render.film_transparent = True
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_mode = 'RGBA'
    cam_d = bpy.data.cameras.new("c"); cam_d.type = 'ORTHO'
    cam = bpy.data.objects.new("c", cam_d)
    sc.collection.objects.link(cam); sc.camera = cam

    os.makedirs(TMP, exist_ok=True)
    shots = []
    RES = 620
    for tag, deg, span, ctr in (
            ("both, front", 0.0, 6.2, Vector((1.45, 0.0, 1.60))),
            ("both, above", 0.0, 6.2, None),
            ("the two sword hands", 0.0, 3.0, Vector((1.45, 0.0, 1.85)))):
        cam.data.ortho_scale = span
        if tag.endswith("above"):
            cam.location = Vector((1.45, 0.0, 9.0))
            cam.rotation_euler = (0.0, 0.0, 0.0)
        else:
            a = math.radians(deg)
            cam.location = ctr + Vector((math.sin(a) * 12.0, -math.cos(a) * 12.0, 0.0))
            cam.rotation_euler = (math.radians(90), 0.0, a)
        sc.render.resolution_x = sc.render.resolution_y = RES
        p = os.path.join(TMP, tag.replace(" ", "_").replace(",", "") + ".png")
        sc.render.filepath = p
        bpy.ops.render.render(write_still=True)
        shots.append((tag, p))

    g = json.load(open(GATE))[0] if os.path.exists(GATE) else {}
    sys.path.insert(0, os.path.join(ROOT, r"tools\blender\pylibs"))
    from PIL import Image, ImageDraw
    pad = 10
    sheet = Image.new("RGB", (pad + 3 * (RES + pad), RES + 130), (52, 52, 56))
    d = ImageDraw.Draw(sheet)
    d.text((pad, 8), "HIS SWORD PLACEMENT, ON THE TEGNAR.  Caleb 2026-08-24: "
                     "\"the tegner sword placements need to match the human empire "
                     "placements too... that scales with the units sizes etc.\"",
           fill=(245, 235, 205))
    d.text((pad, 24), f"Tegnar {TS.TEGNAR_H:.3f} m (rig {TS.SCALE})   |   his "
                      f"human_swordsman 1.800 m   |   same rest pose, one camera, "
                      f"one ortho scale", fill=(210, 210, 205))
    x = pad
    for tag, p in shots:
        im = Image.open(p).convert("RGBA")
        sheet.paste(im, (x, 40), im)
        d.text((x + 5, 40 + RES - 16), tag, fill=(230, 205, 150))
        x += RES + pad
    rows = ["MEASURED CLEAN-ROOM from disk by tools/blender/units/gate_palm_grips.py, "
            "which reads the MASTER a signed human hand made and nothing this "
            "pipeline wrote:",
            f"   long-axis angle vs his   {g.get('angle', float('nan')):.3f} deg  "
            f"(tolerance 2.0)",
            f"   palm-to-surface          {g.get('palm_surf', float('nan')):.2f} mm",
            f"   hand-bone midpoint       {g.get('bone_surf', float('nan')):.2f} mm "
            f"-- printed only because every earlier Tegnar report used that datum; "
            f"it is the datum his palm ruling rejected"]
    rows += ["   " + c[0] + ("   [ok]" if c[1] else "   [FAIL]")
             for c in g.get("checks", [])]
    for i, t in enumerate(rows):
        d.text((pad, 40 + RES + 6 + i * 15), t, fill=(215, 215, 210))
    sheet.save(OUT)
    print(f"wrote {OUT} {sheet.size}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
