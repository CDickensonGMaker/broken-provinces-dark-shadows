"""Render a whole race's roster in a row, from the CONFIGS, at one fixed camera.

Config-driven on purpose: this is the sheet the next three races get for free.
Each figure is rendered on its own with the SAME orthographic scale and camera
azimuth and then composited, rather than pointing one camera down a row -- a
single oblique camera makes the far figures smaller and puts the near ones in
front of them, which is a picture of a queue, not a comparison.

The bottom band is the acceptance test: each figure shrunk to RTS thumbnail
height and blown back up nearest-neighbour.  Anything that collapses to a
featureless silhouette there fails whatever its gate line says.

    blender -b --factory-startup --python render_roster.py -- human production/human_roster.png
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
TMP = os.path.join(os.environ.get("TEMP", "."), "bp_roster")

#: metres of visible height.  2.30 clears the tallest thing any human carries --
#: the musket's muzzle reaches z 2.19 with its butt in the hand at 1.15 -- and
#: `ortho_scale` applies to the LARGER pixel dimension, so the frame's width is
#: ORTHO * res_x / res_y and must clear the 1.611 m T-pose span plus the shield's
#: outboard edge at x 0.913: 1.889 m at 460x560.
ORTHO, RES = 2.30, (460, 560)
ARGV = sys.argv[sys.argv.index("--") + 1:]
RACE, OUT = ARGV[0], os.path.join(ROOT, ARGV[1])


def units_for(race):
    out = []
    for f in sorted(os.listdir(CFG_DIR), key=lambda s: int(s.split("_")[0])):
        if not f.endswith(".json"):
            continue
        cfg = L.load_config(os.path.join(CFG_DIR, f), ROOT)
        if not cfg["name"].startswith(race):
            continue
        names = ([cfg["body"]] + list(cfg.get("extra_meshes", []))
                 + ([cfg["helm"]["name"]] if cfg.get("helm") else [])
                 + [g["name"] for g in cfg.get("gear_import", [])]
                 + [g["name"] for g in cfg.get("gear", [])]
                 + [n for n, _ in L.armour_pieces(cfg)])
        out.append((cfg["name"].replace(race + "_", ""), cfg["blend"],
                    [n for i, n in enumerate(names) if n not in names[:i]]))
    return out


def render_one(blend, names, tag, azim, elev=0.0):
    bpy.ops.wm.open_mainfile(filepath=os.path.join(ROOT, blend))
    keep = set(names)
    missing = [n for n in names if n not in bpy.data.objects]
    assert not missing, f"{blend}: {missing} not in the file"
    for o in bpy.data.objects:
        o.select_set(False)
        if o.type == 'MESH':
            o.hide_render = o.name not in keep      # every donor and sibling hidden
    bpy.context.view_layer.objects.active = None
    for o in list(bpy.data.objects):
        if o.type in ('CAMERA', 'LIGHT'):
            bpy.data.objects.remove(o, do_unlink=True)
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_WORKBENCH'
    sc.display.shading.light = 'STUDIO'
    sc.display.shading.color_type = 'TEXTURE'
    sc.display.shading.show_cavity = False
    sc.render.resolution_x, sc.render.resolution_y = RES
    sc.render.film_transparent = True
    sc.view_settings.view_transform = L.RENDER_VIEW_TRANSFORM   # never AgX
    dg = bpy.context.evaluated_depsgraph_get()
    pts = [bpy.data.objects[n].evaluated_get(dg).matrix_world @ Vector(c)
           for n in names for c in bpy.data.objects[n].bound_box]
    ctr = Vector(((min(p.x for p in pts) + max(p.x for p in pts)) / 2,
                  (min(p.y for p in pts) + max(p.y for p in pts)) / 2, ORTHO / 2))
    cd = bpy.data.cameras.new("C")
    cd.type = 'ORTHO'
    cd.ortho_scale = ORTHO
    cam = bpy.data.objects.new("C", cd)
    sc.collection.objects.link(cam)
    # ELEVATION matters more than it looks.  At elev 0 every flat prop is seen
    # edge-on: the crossbow -- 0.037 m thick and 0.65 m across -- rendered as a
    # single horizontal line and the heater shield as a bare outline.  20 degrees
    # is also roughly the angle the RTS camera will actually look down at these
    # men, so the lineup shows the read they have to survive.
    a, e = math.radians(azim), math.radians(elev)
    cam.location = ctr + Vector((math.sin(a) * math.cos(e),
                                 -math.cos(a) * math.cos(e), math.sin(e))) * 8.0
    cam.rotation_euler = (ctr - cam.location).normalized().to_track_quat('-Z', 'Y').to_euler()
    sc.camera = cam
    p = os.path.join(TMP, f"{tag}.png")
    sc.render.filepath = p
    bpy.ops.render.render(write_still=True)
    return p


def main():
    from PIL import Image, ImageDraw
    os.makedirs(TMP, exist_ok=True)
    figs = units_for(RACE)
    print(f"[roster] {len(figs)} units: {[f[0] for f in figs]}")
    shots = {}
    for i, (label, blend, names) in enumerate(figs):
        for view, az, el in (("q34", 40, 20), ("front", 0, 0)):
            shots[(i, view)] = render_one(blend, names, f"{i}_{view}", az, el)
            print(f"  {label:14s} {view:5s} {len(names)} objects")

    W, H = RES
    pad, header = 8, 26
    strip_h = 3 * 44 + 30
    sheet = Image.new("RGB", (len(figs) * (W + pad) + pad,
                              header + 2 * H + strip_h + 3 * pad), (58, 58, 64))
    d = ImageDraw.Draw(sheet)
    for i, (label, _, _) in enumerate(figs):
        x = pad + i * (W + pad)
        d.text((x + 6, 7), f"{i+1}. {label}", fill=(235, 235, 235))
        for r, view in enumerate(("q34", "front")):
            im = Image.open(shots[(i, view)]).convert("RGBA")
            sheet.paste(im, (x, header + r * (H + pad)), im)

    y = header + 2 * (H + pad) + pad
    d.text((pad, y + 4), "44 px  (RTS distance)", fill=(230, 210, 160))
    x = pad + 170
    for i in range(len(figs)):
        im = Image.open(shots[(i, "q34")]).convert("RGBA")
        c = im.crop(im.getbbox())
        s = c.resize((max(1, int(c.width * 44 / c.height)), 44), Image.LANCZOS)
        s = s.resize((s.width * 3, s.height * 3), Image.NEAREST)
        sheet.paste(s.convert("RGB"), (x, y + 24), s)
        x += s.width + 18
    sheet.save(OUT)
    print(f"[write] {OUT} {sheet.size}")


main()
