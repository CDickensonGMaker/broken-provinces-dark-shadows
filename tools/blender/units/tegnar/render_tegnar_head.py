"""HEAD-ONLY iteration loop for the Tegnar face.  Reads the shipped blend.

    blender -b --factory-startup --python render_tegnar_head.py -- [out.png] [--nohelm]

Caleb rejected the 8/24 face twice over -- *"still kinda have a dog face and it
looks like they have abs on their face"* -- and both defects live in about 90 px
of a 3800 px panel.  `render_tegnar_check.py` shoots the whole figure and gives
the head one three-quarter crop, which is how a face can be wrong in a way every
number passes and one small crop does not resolve.

Four views, framed on the HEAD ALONE, plus the same four at 96 px and 44 px --
his two acceptance sizes.  `--nohelm` hides the helm so the face's own geometry
can be judged without the thing that sits on top of it; a face that only works
under a helm is not fixed.

FLAT.  `show_specular_highlight = False` (8/24: Workbench's studio specular
measured a bitumen board at L 35.6 face-on and L 105.0 in three-quarter, a 3x
lift depicting nothing, because these assets ship to a flat shader).
"""
import os
import sys

import bpy
from mathutils import Vector

ROOT = r"D:\Projects\BP_RTS_Dark_Shadows"
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import tegnar_spec as TS                                        # noqa: E402

BLEND = os.path.join(ROOT, r"assets\models\units\tegnar\tegnar_units.blend")
TMP = os.path.join(os.environ.get("TEMP", "."), "bp_tegnar_head")
VIEWS = (("front", 0.0), ("three-quarter", 35.0), ("profile", 90.0), ("back", 180.0))
RES = 420


def main(out, nohelm):
    bpy.ops.wm.open_mainfile(filepath=BLEND)
    sc = bpy.context.scene
    for o in list(bpy.data.objects):
        if o.type == 'ARMATURE':
            o.hide_render = True
    if nohelm:
        for n in ("tg_umen_rider_helm",):
            if n in bpy.data.objects:
                bpy.data.objects[n].hide_render = True
    for n in ("tg_umen_rider_sabre",):
        if n in bpy.data.objects:
            bpy.data.objects[n].hide_render = True

    # frame on the HEAD's own world span, measured, never guessed
    body = bpy.data.objects["tg_umen_rider_body"]
    dg = bpy.context.evaluated_depsgraph_get()
    bpy.context.view_layer.update()
    zs = []
    for n in ("tg_umen_rider_muzzle", "tg_umen_rider_helm", "tg_umen_rider_ears"):
        o = bpy.data.objects[n]
        zs += [(o.matrix_world @ v.co).z for v in o.data.vertices]
    z1 = max(zs)
    z0 = min(zs) - 0.16
    span = (z1 - z0) * 1.18
    ctr = Vector((0.0, 0.0, (z0 + z1) * 0.5))
    print(f"HEAD frame: world z {z0:.3f}..{z1:.3f}, ortho span {span:.3f} m "
          f"on a {TS.TEGNAR_H:.3f} m figure")

    sc.render.engine = 'BLENDER_WORKBENCH'
    sh = sc.display.shading
    sh.light = 'STUDIO'
    sh.color_type = 'TEXTURE'
    sh.show_specular_highlight = False
    sc.render.film_transparent = True
    sc.render.resolution_x = sc.render.resolution_y = RES
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_mode = 'RGBA'

    cam_d = bpy.data.cameras.new("headcam")
    cam_d.type = 'ORTHO'
    cam_d.ortho_scale = span
    cam = bpy.data.objects.new("headcam", cam_d)
    sc.collection.objects.link(cam)
    sc.camera = cam

    import math
    os.makedirs(TMP, exist_ok=True)
    shots = []
    for tag, deg in VIEWS:
        a = math.radians(deg)
        d = 6.0
        cam.location = ctr + Vector((math.sin(a) * d, -math.cos(a) * d, 0.0))
        cam.rotation_euler = (math.radians(90), 0.0, a)
        p = os.path.join(TMP, f"head_{tag}.png")
        sc.render.filepath = p
        bpy.ops.render.render(write_still=True)
        shots.append((tag, p))

    sys.path.insert(0, os.path.join(ROOT, r"tools\blender\pylibs"))
    from PIL import Image, ImageDraw
    ims = [(t, Image.open(p).convert("RGBA")) for t, p in shots]
    pad, hdr = 8, 26
    W = pad + len(ims) * (RES + pad)
    sheet = Image.new("RGB", (W, hdr + RES + pad + 130 + pad), (58, 58, 62))
    d = ImageDraw.Draw(sheet)
    d.text((pad, 7), f"TEGNAR HEAD  {'(helm hidden)' if nohelm else ''}  "
                     f"stature {TS.TEGNAR_H:.4f} m  rig {TS.SCALE}", fill=(240, 230, 200))
    x = pad
    for t, im in ims:
        sheet.paste(im, (x, hdr), im)
        d.text((x + 5, hdr + RES - 16), t, fill=(230, 205, 150))
        x += RES + pad
    # the acceptance sizes: the head at 96 px and 44 px of FIGURE height
    y = hdr + RES + pad
    x = pad
    for px in (96, 44):
        k = px / TS.TEGNAR_H * span / RES        # head span in figure-px
        for t, im in ims[:3]:
            w = max(6, int(round(RES * (px / TS.TEGNAR_H) * span / RES)))
            s = im.resize((w, w), Image.LANCZOS)
            sheet.paste(s, (x, y + 4), s)
            d.text((x, y + 4 + w + 2), f"{t[:5]} @{px}px fig", fill=(200, 200, 200))
            x += w + 10
        x += 20
    sheet.save(out)
    print(f"wrote {out} {sheet.size}")
    return 0


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    o = [a for a in argv if not a.startswith("--")]
    sys.exit(main(o[0] if o else os.path.join(ROOT, "production", "tegnar_head.png"),
                  "--nohelm" in argv))
