"""THE HORDE LADDER SHEET -- orc block over goblin block, rungs down, variants across.

    blender -b --factory-startup --python render_horde_tier_lineup.py
        [-- production/horde_tier_lineup.png]

Rows are EQUIPMENT RUNGS so the ladder reads vertically; columns are the 2-3
INTRA-REGIMENT VARIANTS so a regiment reads horizontally.  Both races are drawn
through ONE camera at ONE ortho scale, because the whole horde joke is a size and
tidiness inversion -- a per-race fit would rescale the goblin up to the orc's
height and delete the thing the sheet exists to show.

TWO NUMBERS UNDER EVERY CELL, both measured at 44 px, which is where the
judgement actually happens (decree law 3: *an upgrade you cannot see at 44 px is
not an upgrade*):

  `sil`  alpha pixels that differ from the rung BELOW, over the union -- the
         OUTLINE half.  Armour usually wins here: pauldrons and greaves move
         where the man's edge is.
  `dL`   mean |luminance difference| over that union -- the VALUE half.  A step
         that changes only tone still counts; one that moves neither does not.

And a third, printed only, that the human ladder never needed: the SAME pair
measured between the variants INSIDE a rung.  Caleb asked for variants so the
regiment is "not visually too boring", and the only way to know whether that
worked is to measure whether variant b and c differ from a at 44 px.  A variant
set whose members are identical at squint distance is decoration, not variety.

THE WEAPON IS IN THE PICTURE AND OUT OF THE MEASUREMENT.  It is identical in
every cell of a race, so including it in the numbers divides every one of them by
the same large constant; the choppa alone is 84 tris of silhouette.  The display
render carries it because that is what Caleb will see on the field.
"""
import json
import math
import os
import sys

import bpy
from mathutils import Euler, Vector

ROOT = r"D:\Projects\BP_RTS_Dark_Shadows"
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, r"tools\blender\pylibs"))
import unit_lib as L                                               # noqa: E402
import horde_tier_ladder as HL                                     # noqa: E402

CFG_DIR = os.path.join(HERE, "configs")
ARGV = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = os.path.join(ROOT, ARGV[0] if ARGV else r"production\horde_tier_lineup.png")

CELL = (250, 380)
MEAS = (200, 300)
SQUINT = 44
AZIM, ELEV = 40.0, 20.0       # the RTS angle
ORTHO = 2.20                  # one scale for BOTH races -- the inversion is the point


def cfg_path(name):
    for f in os.listdir(CFG_DIR):
        if f.endswith(".json") and f.split("_", 1)[1][:-5] == name:
            return os.path.join(CFG_DIR, f)
    raise KeyError(name)


def objects_of(cfg, with_weapon=True):
    names = [cfg["body"]] + list(cfg.get("extra_meshes", []))
    names += [n for n, _ in L.armour_pieces(cfg)]
    if with_weapon:
        names += [g["name"] for g in cfg.get("gear_import", [])]
    else:
        wp = set(cfg.get("weapons", {}))
        names = [n for n in names if n not in wp]
    return [n for i, n in enumerate(names) if n not in names[:i]]


def setup(sc):
    for o in list(bpy.data.objects):
        if o.type in ('CAMERA', 'LIGHT'):
            bpy.data.objects.remove(o, do_unlink=True)
    sc.render.engine = 'BLENDER_WORKBENCH'
    sc.display.shading.light = 'STUDIO'
    sc.display.shading.color_type = 'TEXTURE'
    sc.display.shading.show_cavity = False
    sc.render.film_transparent = True
    sc.view_settings.view_transform = L.RENDER_VIEW_TRANSFORM


def shoot(names, cx, cz, res, path):
    sc = bpy.context.scene
    keep = set(names)
    for o in bpy.data.objects:
        if o.type == 'MESH':
            o.hide_render = o.name not in keep
    sc.render.resolution_x, sc.render.resolution_y = res
    cd = bpy.data.cameras.new("c")
    cd.type = 'ORTHO'
    cd.ortho_scale = ORTHO
    cam = bpy.data.objects.new("c", cd)
    sc.collection.objects.link(cam)
    sc.camera = cam
    a = math.radians(AZIM)
    d = 6.0
    cam.location = Vector((cx + d * math.sin(a) * math.cos(math.radians(ELEV)),
                           -d * math.cos(a) * math.cos(math.radians(ELEV)),
                           cz + d * math.sin(math.radians(ELEV))))
    cam.rotation_euler = Euler((math.radians(90 - ELEV), 0, a), 'XYZ')
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam, do_unlink=True)


def main():
    import numpy as np
    from PIL import Image, ImageDraw

    tmp = os.path.join(os.environ.get("TEMP", "."), "bp_horde_tier")
    os.makedirs(tmp, exist_ok=True)
    cells, squints = {}, {}
    tri = {}

    for race in ("orc", "goblin"):
        u = HL.UNIT[race]
        bpy.ops.wm.open_mainfile(filepath=os.path.join(ROOT, u["blend"].replace("/", os.sep)))
        setup(bpy.context.scene)
        base = L.load_config(cfg_path(u["unit"]), ROOT)
        # ONE camera centre per race, solved on the BODY so a cape or a pauldron
        # cannot shift the man between rungs.  Everything else is common.
        body = bpy.data.objects[base["body"]]
        dg = bpy.context.evaluated_depsgraph_get()
        pts = [body.evaluated_get(dg).matrix_world @ Vector(c) for c in body.bound_box]
        cx = (min(p.x for p in pts) + max(p.x for p in pts)) / 2.0
        cz = (min(p.z for p in pts) + max(p.z for p in pts)) / 2.0
        for rung, var, _pieces in HL.variants(race):
            name = HL.cfg_name(race, rung, var)
            cfg = L.load_config(cfg_path(name), ROOT)
            key = (race, rung, var)
            p1 = os.path.join(tmp, "%s_%d%s.png" % (race, rung, var))
            p2 = os.path.join(tmp, "%s_%d%s_m.png" % (race, rung, var))
            shoot(objects_of(cfg, True), cx, cz, CELL, p1)
            shoot(objects_of(cfg, False), cx, cz, MEAS, p2)
            cells[key] = Image.open(p1).convert("RGBA")
            im = Image.open(p2).convert("RGBA")
            squints[key] = im.resize(
                (max(1, int(SQUINT * MEAS[0] / MEAS[1])), SQUINT), Image.LANCZOS)
            tri[key] = sum(
                sum(len(p.vertices) - 2 for p in bpy.data.objects[n].data.polygons)
                for n in objects_of(cfg, True))

    # ---- the 44 px numbers --------------------------------------------------
    def diff(a, b):
        A = np.asarray(squints[a]).astype(float)
        B = np.asarray(squints[b]).astype(float)
        ma, mb = A[..., 3] > 128, B[..., 3] > 128
        union = ma | mb
        n = max(1, int(union.sum()))
        sil = float((ma ^ mb).sum()) / n
        lum = lambda X: (X[..., :3] * np.array([0.2126, 0.7152, 0.0722])).sum(-1)
        val = float(np.abs(lum(A) - lum(B))[union].mean()) if union.any() else 0.0
        return sil * 100.0, val

    steps, spread, report = {}, {}, {"rungs": [], "variants": []}
    for race in ("orc", "goblin"):
        rungs = sorted({r for r, _v, _p in HL.variants(race)})
        for a, b in zip(rungs, rungs[1:]):
            s, v = diff((race, a, "a"), (race, b, "a"))
            steps[(race, b)] = (s, v)
            report["rungs"].append(dict(race=race, step="t%d->t%d" % (a, b),
                                        silhouette_pct=round(s, 1), mean_dL=round(v, 2)))
        for rung in rungs:
            vs = sorted({v for r, v, _p in HL.variants(race) if r == rung})
            for v in vs[1:]:
                s, dv = diff((race, rung, "a"), (race, rung, v))
                spread[(race, rung, v)] = (s, dv)
                report["variants"].append(dict(race=race, rung=rung, variant=v,
                                               vs="a", silhouette_pct=round(s, 1),
                                               mean_dL=round(dv, 2)))

    print("\nRUNG STEPS at 44 px (variant a to variant a, weapon excluded)")
    print("  %-8s %-10s %14s %10s" % ("race", "step", "silhouette", "mean |dL|"))
    for r in report["rungs"]:
        print("  %-8s %-10s %13.1f%% %10.2f"
              % (r["race"], r["step"], r["silhouette_pct"], r["mean_dL"]))
    print("\nVARIANT SPREAD at 44 px (each variant against 'a' of its own rung)")
    print("  %-8s %-6s %14s %10s" % ("race", "rung", "silhouette", "mean |dL|"))
    for r in report["variants"]:
        print("  %-8s t%d%s %13.1f%% %10.2f"
              % (r["race"], r["rung"], r["variant"], r["silhouette_pct"], r["mean_dL"]))

    # ---- the sheet ----------------------------------------------------------
    PAD, HDR, LAB, BAN = 8, 24, 30, 34
    SQW = squints[("orc", 1, "a")].size[0]
    cols = 3
    roww = PAD + cols * (CELL[0] + PAD)
    rowh = HDR + CELL[1] + LAB + PAD
    blocks = []
    for race in ("orc", "goblin"):
        blocks.append((race, sorted({r for r, _v, _p in HL.variants(race)})))
    H = PAD + sum(BAN + len(rs) * rowh + PAD for _r, rs in blocks)
    sheet = Image.new("RGB", (roww, H), (34, 34, 38))
    d = ImageDraw.Draw(sheet)
    y = PAD
    for race, rungs in blocks:
        u = HL.UNIT[race]
        d.rectangle([0, y, roww, y + BAN - 4], fill=(70, 58, 42))
        d.text((PAD, y + 4),
               "%s  --  %s.  %s"
               % (race.upper(), u["unit"],
                  "dwarf factory plate that does NOT fit: never a matched pair, "
                  "asymmetry grows with the rung" if race == "orc" else
                  "the same dwarf stores that DO fit: never an odd piece, "
                  "completeness grows with the rung"),
               fill=(255, 226, 150))
        d.text((PAD, y + 17),
               "rows = equipment rung   columns = intra-regiment look variants "
               "(a canonical tone / b one rung dark / c one rung bright)   "
               "strip under each cell is the same figure at 44 px",
               fill=(206, 196, 170))
        y += BAN
        for rung in rungs:
            vs = sorted({v for r, v, _p in HL.variants(race) if r == rung})
            st = steps.get((race, rung))
            d.rectangle([0, y, roww, y + HDR - 4], fill=(54, 54, 64))
            d.text((PAD, y + 5),
                   "t%d  %-14s   %s"
                   % (rung, HL.RUNG_NAME[race][rung],
                      ("step from t%d at 44 px:  silhouette %.1f%%   mean dL %.2f"
                       % (rung - 1, st[0], st[1])) if st else
                      "the bottom rung -- bare-headed, which is the biggest head "
                      "change the ladder has"),
                   fill=(255, 226, 150))
            for c, v in enumerate(vs):
                key = (race, rung, v)
                x = PAD + c * (CELL[0] + PAD)
                im = cells[key]
                bg = Image.new("RGBA", im.size, (78, 82, 92, 255))
                sheet.paste(Image.alpha_composite(bg, im).convert("RGB"), (x, y + HDR))
                sq = squints[key]
                sbg = Image.new("RGBA", sq.size, (78, 82, 92, 255))
                sheet.paste(Image.alpha_composite(sbg, sq).convert("RGB"),
                            (x + 2, y + HDR + CELL[1] + 2))
                lab = "t%d%s   %d tris" % (rung, v, tri[key])
                sp = spread.get(key)
                if sp:
                    lab += "   vs a: sil %.1f%%  dL %.2f" % sp
                elif HL.is_shipped(race, rung, v):
                    lab += "   SIGNED"
                d.text((x + SQW + 8, y + HDR + CELL[1] + 4), lab, fill=(232, 232, 214))
                d.text((x + SQW + 8, y + HDR + CELL[1] + 16),
                       ", ".join(p.split("_", 1)[1] for p in HL.LADDER[race][(rung, v)]
                                 if "helm" not in p and "cap" not in p)[:44],
                       fill=(170, 170, 160))
            y += rowh
        y += PAD
    sheet.save(OUT)
    with open(os.path.splitext(OUT)[0] + ".json", "w") as f:
        json.dump(report, f, indent=1)
    print("\nWROTE", OUT, sheet.size)


main()
