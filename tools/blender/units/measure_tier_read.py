"""DECREE LAW 3, AS A NUMBER: *an upgrade the player cannot see at 44 px is not
an upgrade.*

    blender -b --factory-startup --python measure_tier_read.py -- [out.png]

For every adjacent pair of tiers on the same unit, this renders both at ONE fixed
camera and measures what actually changes at the distance the judgement happens:

  * `silhouette`  -- alpha pixels that differ, as a fraction of the union.  This is
    the OUTLINE half of the law, and it is the half armour usually wins on:
    pauldrons and greaves change where the man's edge is.
  * `value`       -- mean |dL| over the union mask, 0-255.  The VALUE half.  A
    tier step that changes only colour and not outline still counts if it moves
    value; a step that moves neither does not count at all.

WHY THE WEAPON IS EXCLUDED.  It is identical on both sides of every step, and a
3.22 m lance is most of the frame -- including it divides every number by the
same large constant and makes a real change look small.  The helm IS included:
it is part of what the tier ladder is allowed to change.

WHY ONE FIXED CAMERA per unit and not per tier: a per-tier fit would rescale the
figure between the two images being compared, and then the measurement is of the
camera, not the kit.  The frame is solved once on the unit's LOWEST tier and both
sides of every step are rendered through it.

THRESHOLDS are reported, not enforced -- the decree gives the law, not a number,
and the only instrument that settles a borderline case is Caleb's eye.  The strip
this writes puts every pair side by side at 44 px so it can be settled by looking.
"""
import math
import os
import sys

import bpy
from mathutils import Vector, Euler

ROOT = r"D:\Projects\BP_RTS_Dark_Shadows"
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, r"tools\blender\pylibs"))
import unit_lib as L                                                # noqa: E402
import tier_ladder as TL                                            # noqa: E402

CFG_DIR = os.path.join(HERE, "configs")
ARGV = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = os.path.join(ROOT, ARGV[0] if ARGV else r"production\human_tier_read.png")
BLEND = os.path.join(ROOT, r"assets\models\units\human_empire\human_empire_units.blend")

RES = (220, 320)          # rendered, then downsampled to the squint height
SQUINT = 44
AZIM, ELEV = 40.0, 20.0   # the lineup's RTS angle


def configs():
    out = {}
    for f in sorted(os.listdir(CFG_DIR), key=lambda s: int(s.split("_")[0])):
        if f.endswith(".json"):
            c = L.load_config(os.path.join(CFG_DIR, f), ROOT)
            out[c["name"]] = c
    return out


def objects_of(cfg, with_gear=False):
    names = [cfg["body"]] + list(cfg.get("extra_meshes", []))
    if cfg.get("helm"):
        names.append(cfg["helm"]["name"])
    if with_gear:
        names += [g["name"] for g in cfg.get("gear_import", [])]
        names += [g["name"] for g in cfg.get("gear", [])]
    names += [n for n, _ in L.armour_pieces(cfg)]
    return [n for i, n in enumerate(names) if n not in names[:i]]


def setup_scene():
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
    return sc


def frame(names):
    dg = bpy.context.evaluated_depsgraph_get()
    pts = [bpy.data.objects[n].evaluated_get(dg).matrix_world @ Vector(c)
           for n in names for c in bpy.data.objects[n].bound_box]
    cx = (min(p.x for p in pts) + max(p.x for p in pts)) / 2.0
    cz = (min(p.z for p in pts) + max(p.z for p in pts)) / 2.0
    return cx, cz


def render(names, cx, cz, ortho, path):
    sc = bpy.context.scene
    for o in bpy.data.objects:
        if o.type == 'MESH':
            o.hide_render = o.name not in set(names)
    cd = bpy.data.cameras.new("c"); cd.type = 'ORTHO'; cd.ortho_scale = ortho
    cam = bpy.data.objects.new("c", cd); sc.collection.objects.link(cam); sc.camera = cam
    a, d = math.radians(AZIM), 6.0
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

    bpy.ops.wm.open_mainfile(filepath=BLEND)
    setup_scene()
    cfgs = configs()
    tmp = os.path.join(os.environ.get("TEMP", "."), "bp_tier_read")
    os.makedirs(tmp, exist_ok=True)

    ladders = []
    for unit, bloc, born, caps, built, add in TL.LADDER:
        tiers = sorted({built} | set(add))
        if len(tiers) < 2:
            continue
        ladders.append((unit, bloc, tiers))

    rows, shots = [], {}
    for unit, bloc, tiers in ladders:
        base = cfgs[unit]
        cx, cz = frame(objects_of(base))
        ortho = 2.05                     # a 1.8 m man plus headroom, same for all
        for t in tiers:
            name = unit if t == [r for r in TL.LADDER if r[0] == unit][0][4] \
                else "%s_t%d" % (unit, t)
            p = os.path.join(tmp, "%s_t%d.png" % (unit, t))
            render(objects_of(cfgs[name]), cx, cz, ortho, p)
            im = Image.open(p).convert("RGBA")
            sq = im.resize((max(1, int(SQUINT * RES[0] / RES[1])), SQUINT), Image.LANCZOS)
            shots[(unit, t)] = sq
        for a, b in zip(tiers, tiers[1:]):
            A = np.asarray(shots[(unit, a)]).astype(float)
            B = np.asarray(shots[(unit, b)]).astype(float)
            ma, mb = A[..., 3] > 128, B[..., 3] > 128
            union = ma | mb
            sil = float((ma ^ mb).sum()) / max(1, int(union.sum()))
            lum = lambda X: (X[..., :3] * np.array([0.2126, 0.7152, 0.0722])).sum(-1)
            val = float(np.abs(lum(A) - lum(B))[union].mean())
            rows.append((unit, bloc, a, b, sil, val,
                         int(ma.sum()), int(mb.sum())))

    print("%-26s %-11s step   silhouette-change   mean |dL|   px a -> b" % ("unit", "bloc"))
    for u, bl, a, b, sil, val, pa, pb in rows:
        print("%-26s %-11s t%d->t%d   %6.1f%%            %6.2f      %4d -> %4d"
              % (u, bl, a, b, sil * 100.0, val, pa, pb))

    # ---- the strip, so a borderline number can be settled by LOOKING ---------
    ZOOM = 6                 # the 44 px image, nearest-magnified so it can be SEEN
    W, PAD, LAB = shots[list(shots)[0]].size[0], 8, 15
    cols = max(len(t) for _u, _b, t in ladders)
    sheet = Image.new("RGB", (PAD + cols * (W * ZOOM + PAD), 30 + len(ladders) * (SQUINT * ZOOM + LAB + PAD)),
                      (38, 38, 42))
    d = ImageDraw.Draw(sheet)
    d.text((PAD, 6), "EQUIPMENT TIER LADDER AT 44 px  (decree law 3: an upgrade you "
                     "cannot see at 44 px is not an upgrade).  Weapon excluded -- it is "
                     "identical either side of every step.", fill=(255, 226, 150))
    for r, (unit, _bloc, tiers) in enumerate(ladders):
        y = 30 + r * (SQUINT * ZOOM + LAB + PAD)
        for c, t in enumerate(tiers):
            x = PAD + c * (W * ZOOM + PAD)
            im = shots[(unit, t)]
            bg = Image.new("RGBA", im.size, (78, 82, 92, 255))
            big = Image.alpha_composite(bg, im).convert("RGB").resize(
                (W * ZOOM, SQUINT * ZOOM), Image.NEAREST)
            sheet.paste(big, (x, y))
            lab = "%s t%d" % (unit.replace("human_", ""), t)
            if c:
                pr = [q for q in rows if q[0] == unit and q[3] == t][0]
                lab += "   sil %.0f%%  dL %.1f" % (pr[4] * 100.0, pr[5])
            d.text((x + 2, y + SQUINT * ZOOM + 1), lab, fill=(232, 232, 214))
    sheet.save(OUT)
    print("WROTE", OUT, sheet.size)


main()
