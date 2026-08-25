"""THE ARROWS, close up, from four sides.  Floater hunt, not decoration.

    blender -b --factory-startup --python render_undead_arrow_check.py -- [out.png]

The lineup renders a 1.8 m man into 320 px, where a 9 mm arrow shaft is 1.4 px
wide -- wide enough to measure and far too narrow to JUDGE.  This frames each
arrow-carrying variant tight and turns it four ways, because the failure an arrow
build has is the one you get from the angle you did not look at: a shaft that
enters cleanly from the front and hangs in mid-air from the side.
"""
import math
import os
import sys

import bpy
from mathutils import Vector, Euler

ROOT = r"D:\Projects\BP_RTS_Dark_Shadows"
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import unit_lib as L                                                # noqa: E402
import undead_ladder as UL                                          # noqa: E402

CFG_DIR = os.path.join(HERE, "configs")
BLEND = os.path.join(ROOT, r"assets\models\units\undead_army\undead_army_units.blend")
ARGV = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = os.path.join(ROOT, ARGV[0] if ARGV else r"production\undead_arrow_check.png")

RES = (260, 340)
ANGLES = [("front", 0.0), ("3/4", 45.0), ("side", 90.0), ("back", 180.0)]
ELEV = 8.0


def main():
    from PIL import Image, ImageDraw
    bpy.ops.wm.open_mainfile(filepath=BLEND)
    sc = bpy.context.scene
    for o in list(bpy.data.objects):
        if o.type in ('CAMERA', 'LIGHT'):
            bpy.data.objects.remove(o, do_unlink=True)
    sc.render.engine = 'BLENDER_WORKBENCH'
    sc.display.shading.light = 'STUDIO'
    sc.display.shading.color_type = 'TEXTURE'
    sc.display.shading.show_cavity = False
    sc.render.film_transparent = True
    sc.view_settings.view_transform = L.RENDER_VIEW_TRANSFORM
    sc.render.resolution_x, sc.render.resolution_y = RES

    n = UL.FIRST_CFG_NO
    rows = []
    for v in UL.VARIANTS:
        c = L.load_config(os.path.join(CFG_DIR, "%d_%s.json" % (n, v["name"])), ROOT)
        n += 1
        if c.get("arrows"):
            rows.append((v, c))

    tmp = os.path.join(os.environ.get("TEMP", "."), "bp_undead_arrows")
    os.makedirs(tmp, exist_ok=True)
    shots = {}
    for v, c in rows:
        names = ([c["body"]] + list(c.get("extra_meshes", []))
                 + [nm for nm, _ in L.armour_pieces(c)]
                 + [g["name"] for g in c.get("gear_import", [])]
                 + list((c.get("helm_rebuild") or {}).get("objects", [])))
        names = [x for i, x in enumerate(names) if x not in names[:i] and x in bpy.data.objects]
        for o in bpy.data.objects:
            if o.type == 'MESH':
                o.hide_render = o.name not in set(names)
        # FRAME ON THE ARROWS, not on the man -- the point of this sheet is the
        # 450 mm object, so the camera is solved around the arrows plus 0.35 m.
        dg = bpy.context.evaluated_depsgraph_get()
        pts = [bpy.data.objects[a["name"]].evaluated_get(dg).matrix_world @ Vector(cn)
               for a in c["arrows"] for cn in bpy.data.objects[a["name"]].bound_box]
        cx = (min(p.x for p in pts) + max(p.x for p in pts)) / 2.0
        cy = (min(p.y for p in pts) + max(p.y for p in pts)) / 2.0
        cz = (min(p.z for p in pts) + max(p.z for p in pts)) / 2.0
        span = max(max(p[i] for p in pts) - min(p[i] for p in pts) for i in range(3))
        ortho = max(0.55, span + 0.45)
        for label, az in ANGLES:
            cd = bpy.data.cameras.new("c")
            cd.type = 'ORTHO'
            cd.ortho_scale = ortho
            cam = bpy.data.objects.new("c", cd)
            sc.collection.objects.link(cam)
            sc.camera = cam
            a, d = math.radians(az), 6.0
            cam.location = Vector((cx + d * math.sin(a) * math.cos(math.radians(ELEV)),
                                   cy - d * math.cos(a) * math.cos(math.radians(ELEV)),
                                   cz + d * math.sin(math.radians(ELEV))))
            cam.rotation_euler = Euler((math.radians(90 - ELEV), 0, a), 'XYZ')
            p = os.path.join(tmp, "%s_%s.png" % (c["name"], label.replace("/", "")))
            sc.render.filepath = p
            bpy.ops.render.render(write_still=True)
            bpy.data.objects.remove(cam, do_unlink=True)
            shots[(c["name"], label)] = Image.open(p).convert("RGBA")
        print("[arrows] %-28s %d arrows, ortho %.2f m" % (c["name"], len(c["arrows"]), ortho))

    W = 14 + len(ANGLES) * (RES[0] + 8)
    H = 40 + len(rows) * (RES[1] + 34)
    sheet = Image.new("RGB", (W, H), (34, 34, 38))
    d = ImageDraw.Draw(sheet)
    d.text((12, 10), "ARROWS -- close, four ways.  One 18-tri arrow mesh, duplicate-"
                     "edited off he_spearman_spear, instanced 9 times.  450 mm object, "
                     "360-442 mm proud.", fill=(255, 226, 150))
    y = 34
    for v, c in rows:
        for i, (label, _az) in enumerate(ANGLES):
            x = 12 + i * (RES[0] + 8)
            im = shots[(c["name"], label)]
            bg = Image.new("RGBA", im.size, (74, 78, 88, 255))
            sheet.paste(Image.alpha_composite(bg, im).convert("RGB"), (x, y + 14))
            d.text((x + 2, y + 2), label, fill=(180, 186, 196))
        d.text((12, y + 14 + RES[1] + 2), "%s   %d arrows: %s"
               % (c["name"], len(c["arrows"]),
                  ", ".join(a["bone"].split(":")[-1] for a in c["arrows"])),
               fill=(232, 232, 214))
        y += RES[1] + 34
    sheet.save(OUT)
    print("WROTE", OUT, sheet.size)


main()
