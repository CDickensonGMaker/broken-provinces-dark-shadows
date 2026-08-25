"""The Tegnar heavy horse beside the human horse, with the numbers on the image.

    blender -b --factory-startup --python render_tegnar_horse_check.py

Writes production\\tegnar_horse_check.png.

Both animals in ONE scene through ONE orthographic camera, so the size and the
proportion difference are read directly rather than inferred from two separately
fitted frames.

The decree is explicit about this render: *"it amplifies the two dimensions his
first horse failed on; **measure barrel depth + chest round before any render**."*
His rejection of the first horse was "the real horse is flat as hell and looks
awkward", and depth and round are the two numbers that were flat.  So those two
numbers are PRINTED ON THE IMAGE, next to the animal they belong to, and the
PROFILE is the first view -- profile is where a barrel's depth actually reads and
it is the view a three-quarter hero shot hides.
"""
import json
import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import unit_lib as L                                            # noqa: E402
import build_tegnar_horse as H                                  # noqa: E402

ROOT = r"D:\Projects\BP_RTS_Dark_Shadows"
TGH = os.path.join(ROOT, r"assets\models\units\tegnar\tegnar_heavy_horse.blend")
MOUNTS = r"D:\Projects\Asset COllector\mounts\bp_mounts_rig4.blend"
TEG = os.path.join(ROOT, r"assets\models\units\tegnar\tegnar_units.blend")
OUT = os.path.join(ROOT, "production", "tegnar_horse_check.png")
TMP = os.path.join(os.environ.get("TEMP", "."), "bp_tegnar_horse")

# FRAMING, MEASURED NOT GUESSED.  Blender applies `ortho_scale` to the LARGER
# pixel dimension, so a 1040-wide frame at ortho 4.30 shows 4.30 m of WIDTH --
# which a 3.115 m animal needs and a first pass at 2.85 did not have: both
# horses were cropped and, in profile, stacked on top of each other because the
# profile camera looks straight down the axis they were separated on.
#
# So each animal is rendered ALONE, at the SAME ortho scale, and the pair is
# composited side by side.  Identical ortho is what preserves the size read;
# fitting each frame to its own subject is what destroys it.
ORTHO = 4.30
RES = (1040, 660)
VIEWS = (("profile", 90), ("three-quarter", 40), ("front", 0))
HUMAN_X = 40.0          # far enough that one is never in the other's frame


def main():
    from PIL import Image, ImageDraw
    os.makedirs(TMP, exist_ok=True)

    bpy.ops.wm.open_mainfile(filepath=TGH)
    tg = bpy.data.objects["tg_heavy_horse"]
    tgr = bpy.data.objects["tg_heavy_horse_rig"]
    seat = bpy.data.objects.get("SEAT")

    # the human horse, appended fresh from the mounts library and never saved here
    H.append(MOUNTS, ["horse", "horse_rig"])
    hu = bpy.data.objects["horse"]
    hur = bpy.data.objects["horse_rig"]
    hur.location.x += HUMAN_X
    bpy.context.view_layer.update()

    # the rider, so the seat and the knee clearance are visible and not just
    # asserted in a log
    H.append(TEG, ["PSXRig_tegnar", "tg_umen_rider_body", "tg_umen_rider_muzzle",
                   "tg_umen_rider_ears", "tg_umen_rider_mantle",
                   "tg_umen_rider_lamellar", "tg_umen_rider_belt",
                   "tg_umen_rider_sabre"])
    arm = bpy.data.objects["PSXRig_tegnar"]
    H.seat_rider(arm, seat)

    tbm = H.barrel_metrics(tg)
    hbm = H.barrel_metrics(hu)
    tw, hw = H.withers_z(tg), H.withers_z(hu)
    kg = H.knee_gate(arm, tg)
    print(f"TEGNAR  withers {tw:.4f}  depth {tbm['depth']:.4f}  round {tbm['round']:.4f}  "
          f"half {tbm['half']:.4f}  belly {tbm['belly']:.4f}")
    print(f"HUMAN   withers {hw:.4f}  depth {hbm['depth']:.4f}  round {hbm['round']:.4f}  "
          f"half {hbm['half']:.4f}  belly {hbm['belly']:.4f}")

    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_WORKBENCH'
    sc.display.shading.light = 'STUDIO'
    sc.display.shading.color_type = 'TEXTURE'
    sc.display.shading.show_cavity = False
    sc.render.resolution_x, sc.render.resolution_y = RES
    sc.render.film_transparent = True
    sc.view_settings.view_transform = L.RENDER_VIEW_TRANSFORM

    TG_SET = [o.name for o in bpy.data.objects
              if o.type == 'MESH' and o.name != "horse"]
    HU_SET = ["horse"]

    def shoot(names, tag):
        keep = set(names)
        for o in bpy.data.objects:
            if o.type == 'MESH':
                o.hide_render = o.name not in keep
        dg = bpy.context.evaluated_depsgraph_get()
        pts = [bpy.data.objects[n].evaluated_get(dg).matrix_world @ Vector(c)
               for n in names for c in bpy.data.objects[n].bound_box]
        cx = (min(p.x for p in pts) + max(p.x for p in pts)) / 2
        cy = (min(p.y for p in pts) + max(p.y for p in pts)) / 2
        out = {}
        for vtag, az in VIEWS:
            for o in list(bpy.data.objects):
                if o.type in ('CAMERA', 'LIGHT'):
                    bpy.data.objects.remove(o, do_unlink=True)
            cd = bpy.data.cameras.new("C")
            cd.type = 'ORTHO'
            cd.ortho_scale = ORTHO
            cam = bpy.data.objects.new("C", cd)
            sc.collection.objects.link(cam)
            a = math.radians(az)
            # centre the frame on the SUBJECT in x/y but keep a FIXED ground
            # datum in z, so both animals sit on the same line in the sheet and
            # the height difference is legible instead of being centred away
            ctr = Vector((cx, cy, ORTHO * RES[1] / RES[0] / 2 - 0.05))
            cam.location = ctr + Vector((math.sin(a), -math.cos(a), 0)) * 30.0
            cam.rotation_euler = (ctr - cam.location).normalized().to_track_quat(
                '-Z', 'Y').to_euler()
            sc.camera = cam
            p = os.path.join(TMP, f"{tag}_{vtag}.png")
            sc.render.filepath = p
            bpy.ops.render.render(write_still=True)
            out[vtag] = p
        return out

    shots_tg = shoot(TG_SET, "tg")
    shots_hu = shoot(HU_SET, "hu")

    W, Hh = RES
    pad, header, foot = 8, 30, 120
    sheet = Image.new("RGB", (2 * (W + pad) + pad,
                              header + len(VIEWS) * (Hh + pad) + foot), (58, 58, 64))
    d = ImageDraw.Draw(sheet)
    d.text((pad + 4, 8), "TEGNAR HEAVY HORSE, rider seated (left)   |   the human horse "
                         "(right)   --  same orthographic scale, same ground line",
           fill=(238, 238, 238))
    for i, (tag, _) in enumerate(VIEWS):
        y = header + i * (Hh + pad)
        for j, shots in enumerate((shots_tg, shots_hu)):
            im = Image.open(shots[tag]).convert("RGBA")
            sheet.paste(im, (pad + j * (W + pad), y), im)
        d.text((pad + 6, y + Hh - 18), tag, fill=(230, 210, 160))

    y = header + len(VIEWS) * (Hh + pad) + 4
    lines = [
        "THE TWO NUMBERS HIS FIRST HORSE WAS REJECTED ON  (\"the real horse is flat as hell\"):",
        f"   BARREL DEPTH   tegnar {tbm['depth']:.4f} m   human {hbm['depth']:.4f} m   "
        f"= x{tbm['depth']/hbm['depth']:.4f} absolute, x{tbm['depth']/hbm['depth']/1.30:.4f} RELATIVE  (spec x1.15)",
        f"   CHEST ROUND    tegnar {tbm['round']:.4f} m   human {hbm['round']:.4f} m   "
        f"= x{tbm['round']/hbm['round']:.4f} absolute",
        f"   shoulder top   tegnar {tw:.4f} m   human {hw:.4f} m      belly line  "
        f"tegnar {tbm['belly']:.4f} m   human {hbm['belly']:.4f} m",
        f"   lateral half-width  tegnar {tbm['half']:.4f} m   human {hbm['half']:.4f} m   "
        f"= x{tbm['half']/hbm['half']/1.30:.4f} RELATIVE -- deliberately 1.00, so the rider's knees clear",
        f"   RIDER KNEE CLEARANCE  L {kg['Left']['clear_mm']:+.1f} mm   "
        f"R {kg['Right']['clear_mm']:+.1f} mm   (measured at the knee's own station, "
        f"not at the barrel's widest ring)",
    ]
    for k, t in enumerate(lines):
        d.text((pad + 4, y + k * 17), t,
               fill=(240, 220, 170) if k == 0 else (222, 222, 222))
    sheet.save(OUT)
    print("wrote", OUT, sheet.size)


if __name__ == "__main__":
    main()
