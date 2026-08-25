"""The roster laid out BY EQUIPMENT TIER, one row per tier, for Caleb's visual pass.

    blender -b --factory-startup --python render_tier_lineup.py -- human production/human_tier_lineup.png

Why by tier and not by unit id: the 2026-08-19 decree makes equipment tier the axis
the player SEES -- it owns the silhouette, while veterancy owns the card and the
banner.  A lineup sorted by id cannot answer the only question that matters here,
which is "does t2 read as better-equipped than t1 from across the field".  Rows are
tiers, so the ladder is read vertically, and each row carries its own 44 px squint
strip because that is the distance the judgement actually happens at.
"""
import math
import os
import sys

import bpy
from mathutils import Vector, Euler

ROOT = r"D:\Projects\BP_RTS_Dark_Shadows"
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, r"tools\blender\pylibs"))
import unit_lib as L                                              # noqa: E402

CFG_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "configs")
ARGV = sys.argv[sys.argv.index("--") + 1:]
RACE, OUT = ARGV[0], os.path.join(ROOT, ARGV[1])

CELL = (300, 430)
ORTHO = 2.30          # clears the tallest thing carried (the lance)
AZIM, ELEV = 40.0, 20.0   # the RTS angle -- at elevation 0 every flat prop is edge-on
SQUINT = 44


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
        names = [n for i, n in enumerate(names) if n not in names[:i]]
        tier = (cfg.get("armour") or {}).get("tier", 0)
        gear = {g["name"] for g in cfg.get("gear_import", [])} |                {g["name"] for g in cfg.get("gear", [])}
        out.append(dict(name=cfg["name"].replace(race + "_", ""), blend=cfg["blend"],
                        objs=names, gear=gear, tier=tier, tris=None))
    return out


def render_one(u, path):
    bpy.ops.wm.open_mainfile(filepath=os.path.join(ROOT, u["blend"]))
    keep = set(u["objs"])
    missing = [n for n in u["objs"] if n not in bpy.data.objects]
    assert not missing, "%s: %s missing" % (u["name"], missing)
    tris = 0
    for o in bpy.data.objects:
        if o.type == 'MESH':
            o.hide_render = o.name not in keep
            if o.name in keep:
                tris += sum(len(p.vertices) - 2 for p in o.data.polygons)
    u["tris"] = tris
    for o in list(bpy.data.objects):
        if o.type in ('CAMERA', 'LIGHT'):
            bpy.data.objects.remove(o, do_unlink=True)
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_WORKBENCH'
    sc.display.shading.light = 'STUDIO'
    sc.display.shading.color_type = 'TEXTURE'
    sc.display.shading.show_cavity = False
    sc.render.film_transparent = True
    sc.view_settings.view_transform = L.RENDER_VIEW_TRANSFORM
    sc.render.resolution_x, sc.render.resolution_y = CELL
    dg = bpy.context.evaluated_depsgraph_get()
    # FRAME ON THE FIGURE, NOT THE WEAPON.  Fitting the whole bounding box let the
    # knight's 3.22 m lance drive the ortho and shrank the man to half the size of
    # everyone beside him -- which defeats a lineup whose entire job is comparison.
    # Long weapons crop, exactly as they do on a unit card.
    frame = [n for n in u["objs"] if n not in u["gear"]] or u["objs"]
    pts = [bpy.data.objects[n].evaluated_get(dg).matrix_world @ Vector(c)
           for n in frame for c in bpy.data.objects[n].bound_box]
    cx = (min(p.x for p in pts) + max(p.x for p in pts)) / 2.0
    cz = (min(p.z for p in pts) + max(p.z for p in pts)) / 2.0
    # ORTHO is a FLOOR, not the answer: the knight's lance is 3.22 m and a fixed
    # 2.30 frame simply cut him in half.  Fit the actual bounds, then keep every
    # figure comparable by never going below the floor.
    a0 = math.radians(AZIM)
    right = Vector((math.cos(a0), math.sin(a0), 0.0))
    need_w = (max(p.dot(right) for p in pts) - min(p.dot(right) for p in pts)) * 1.08
    need_h = (max(p.z for p in pts) - min(p.z for p in pts)) * 1.08
    fit = max(need_h, need_w * CELL[1] / CELL[0])
    cd = bpy.data.cameras.new("c"); cd.type = 'ORTHO'
    cd.ortho_scale = max(ORTHO, fit)
    cam = bpy.data.objects.new("c", cd); sc.collection.objects.link(cam); sc.camera = cam
    a = math.radians(AZIM)
    d = 6.0
    cam.location = Vector((cx + d * math.sin(a) * math.cos(math.radians(ELEV)),
                           -d * math.cos(a) * math.cos(math.radians(ELEV)),
                           cz + d * math.sin(math.radians(ELEV))))
    cam.rotation_euler = Euler((math.radians(90 - ELEV), 0, a), 'XYZ')
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)


def main():
    units = units_for(RACE)
    tmp = os.path.join(os.environ.get("TEMP", "."), "bp_tier")
    os.makedirs(tmp, exist_ok=True)
    for u in units:
        u["png"] = os.path.join(tmp, u["name"] + ".png")
        render_one(u, u["png"])

    from PIL import Image, ImageDraw
    tiers = sorted({u["tier"] for u in units})
    PAD, HDR, LAB = 8, 26, 16
    wide = max(len([u for u in units if u["tier"] == t]) for t in tiers)
    W = PAD + wide * (CELL[0] + PAD)
    rowh = HDR + CELL[1] + LAB + SQUINT + PAD * 2
    H = PAD + len(tiers) * rowh
    sheet = Image.new("RGB", (W, H), (38, 38, 42))
    d = ImageDraw.Draw(sheet)
    TIERNAME = {0: "NO ARMOUR - the approved blueprint",
                1: "t1  smock + belt          (gate: none)",
                2: "t2  jerkin + bracers      (gate: Blacksmith)",
                3: "t3  mail + pauldrons      (gate: Armoury)",
                4: "t4  full plate            (gate: Plate Forge)",
                5: "t5  tabard + great helm   (AWARDED, not purchasable)"}
    for r, t in enumerate(tiers):
        y = PAD + r * rowh
        row = [u for u in units if u["tier"] == t]
        d.rectangle([0, y, W, y + HDR - 4], fill=(58, 58, 70))
        d.text((PAD, y + 6), "TIER %s   %s" % (t, TIERNAME.get(t, "")), fill=(255, 226, 150))
        for c, u in enumerate(row):
            x = PAD + c * (CELL[0] + PAD)
            im = Image.open(u["png"]).convert("RGBA")
            bg = Image.new("RGBA", im.size, (78, 82, 92, 255))
            sheet.paste(Image.alpha_composite(bg, im).convert("RGB"), (x, y + HDR))
            d.text((x + 2, y + HDR + CELL[1] + 2),
                   "%s   %d tris" % (u["name"], u["tris"]), fill=(232, 232, 214))
            sq = Image.alpha_composite(bg, im).convert("RGB")
            sq = sq.resize((max(1, int(SQUINT * CELL[0] / CELL[1])), SQUINT), Image.LANCZOS)
            sheet.paste(sq, (x + 2, y + HDR + CELL[1] + LAB))
    sheet.save(OUT)
    print("WROTE", OUT, sheet.size, "|", len(units), "units,", len(tiers), "tiers")


main()
