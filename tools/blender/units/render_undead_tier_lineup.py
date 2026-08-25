"""THE UNDEAD LADDER AND ITS VARIANTS, rendered and MEASURED at 44 px.

    blender -b --factory-startup --python render_undead_tier_lineup.py -- [out.png]

Writes `production/undead_tier_lineup.png`: one row per rung, the rung's variants
side by side, and every figure's 44 px squint beside its full render so the
decree's own acceptance instrument is in the same picture as the thing it judges.

    decree law 3 / synthesis SEC.IV.3 -- "an upgrade the player cannot see at 44 px
    is not an upgrade."

TWO RENDERS PER FIGURE, ON PURPOSE
----------------------------------
  * WITH gear, for the picture.  Caleb's standing rule is that a render must show
    the SHIPPING state, and the shipping state of a Barrow Warden includes his
    sword, his shield and his crest helm.
  * WITHOUT gear, for the NUMBERS.  `measure_tier_read.py` excludes the weapon
    because it is identical either side of every step and a 0.96 m sword is a
    third of the frame -- including it divides every measurement by the same
    large constant and makes a real change look small.

The step numbers are `measure_tier_read.py`'s, unchanged: `silhouette` is the
fraction of the union mask whose alpha differs, `value` is mean |dL| over the
union.  A step that moves neither does not count.

ONE CAMERA SCALE FOR EVERY FIGURE (ortho 2.05, the human ladder's own), each
figure centred on its own bounds -- so the comparison is of KIT and not of
framing.  Across a RUNG that is exact (same body, same rig, same place); across
the t2 -> t3 step the two figures stand on different rigs 3 m apart, so they are
centred independently and that is stated rather than hidden.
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

CFG_DIR = os.path.join(HERE, "configs")
BLEND = os.path.join(ROOT, r"assets\models\units\undead_army\undead_army_units.blend")
ARGV = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = os.path.join(ROOT, ARGV[0] if ARGV else r"production\undead_tier_lineup.png")

RES = (220, 320)
SQUINT = 44
ZOOM = 3
AZIM, ELEV = 40.0, 20.0
ORTHO = 2.05

#: THE READ IS MEASURED ON FOUR FACINGS, NOT ONE.  `measure_tier_read.py` uses a
#: single 40-degree three-quarter, which is right for a human ladder whose steps
#: are symmetric.  This ladder's whole register is ASYMMETRY -- one pauldron gone,
#: one rerebrace, an arrow in one thigh -- and these units ship into an
#: EIGHT-DIRECTION sprite atlas, so a single azimuth systematically understates a
#: one-sided change.  Measured: dropping the Barrow Warden's right femur pauldron
#: moves 2.3 % of silhouette at azimuth 40 and 12.0 % at azimuth 220, because at
#: 40 degrees that shoulder is the FAR one and the torso covers its outline.  The
#: mean over four facings is the number quoted; the worst and best are printed.
READ_AZIMS = (40.0, 130.0, 220.0, 310.0)

#: (row label, [(config name, variant letter, caption)])
ROWS = [
    ("t1  RISEN", [
        ("undead_skeleton_t1", "a", "wrap + cord belt"),
        ("undead_skeleton_t1_b", "b", "no belt; loose rag, 1 bracer + 1 pauldron"),
        ("undead_skeleton_t1_c", "c", "+ harness, 1 arrow"),
    ]),
    ("t2  BARROW-SWORN", [
        ("undead_skeleton_t2", "a", "full: helm, gorget, tassets"),
        ("undead_skeleton_t2_b", "b", "NO HELM, 1 rerebrace, pauldron"),
        ("undead_skeleton_t2_c", "c", "helm, no tasset/gorget, 2 arrows"),
    ]),
    ("t3  BARROW WARDEN", [
        ("undead_barrowward", "a", "full bone harness + crest"),
        ("undead_barrowward_b", "b", "NO CREST, 1 poleyn, 2 arrows"),
        ("undead_barrowward_c", "c", "ONE PAULDRON, cloak, 3 arrows"),
    ]),
    ("v1  VESPERA RISEN", [
        ("undead_vespera_risen", "a", "linen wrap + cord"),
        ("undead_vespera_risen_b", "b", "unbound, looser + older linen"),
    ]),
    ("v2  VESPERA SHROUDED", [
        ("undead_vespera_shrouded", "a", "wrap, cord, cloak"),
        ("undead_vespera_shrouded_b", "b", "+ winding bands (front read)"),
    ]),
]

#: the steps worth a number.  (label, from, to)
STEPS = [
    ("TIER  t1a -> t2a", "undead_skeleton_t1", "undead_skeleton_t2"),
    ("TIER  t2a -> t3a", "undead_skeleton_t2", "undead_barrowward"),
    ("VAR   t1a -> t1b", "undead_skeleton_t1", "undead_skeleton_t1_b"),
    ("VAR   t1a -> t1c", "undead_skeleton_t1", "undead_skeleton_t1_c"),
    ("VAR   t2a -> t2b", "undead_skeleton_t2", "undead_skeleton_t2_b"),
    ("VAR   t2a -> t2c", "undead_skeleton_t2", "undead_skeleton_t2_c"),
    ("VAR   t3a -> t3b", "undead_barrowward", "undead_barrowward_b"),
    ("VAR   t3a -> t3c", "undead_barrowward", "undead_barrowward_c"),
    ("VAR   v1a -> v1b", "undead_vespera_risen", "undead_vespera_risen_b"),
    ("VAR   v2a -> v2b", "undead_vespera_shrouded", "undead_vespera_shrouded_b"),
    ("TIER  v1a -> v2a", "undead_vespera_risen", "undead_vespera_shrouded"),
]


def configs():
    out = {}
    for f in sorted(os.listdir(CFG_DIR)):
        if not f.endswith(".json"):
            continue
        c = L.load_config(os.path.join(CFG_DIR, f), ROOT)
        if os.path.normcase(os.path.join(ROOT, c["blend"])) == os.path.normcase(BLEND):
            out[c["name"]] = c
    return out


def objects_of(cfg, with_gear):
    names = [cfg["body"]] + list(cfg.get("extra_meshes", []))
    names += [n for n, _ in L.armour_pieces(cfg)]
    # A REBUILT HELM IS NOT ALWAYS AN ARMOUR PIECE.  `ud_barrowward_crest_helm` is
    # named only in the config's `helm_rebuild` block -- it is not in `pieces` and
    # not in `extra_meshes` -- so every renderer that walked those two lists has
    # been rendering the Barrow Warden BARE-HEADED since the crest was built.
    names += list((cfg.get("helm_rebuild") or {}).get("objects", []))
    if cfg.get("helm"):
        names.append(cfg["helm"]["name"])
    if with_gear:
        names += [g["name"] for g in cfg.get("gear_import", [])]
        names += [g["name"] for g in cfg.get("gear", [])]
    seen, out = set(), []
    for n in names:
        if n not in seen and n in bpy.data.objects:
            seen.add(n)
            out.append(n)
    return out


def setup():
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


def render(names, path, azim=AZIM):
    sc = bpy.context.scene
    for o in bpy.data.objects:
        if o.type == 'MESH':
            o.hide_render = o.name not in set(names)
    dg = bpy.context.evaluated_depsgraph_get()
    pts = [bpy.data.objects[n].evaluated_get(dg).matrix_world @ Vector(c)
           for n in names for c in bpy.data.objects[n].bound_box]
    cx = (min(p.x for p in pts) + max(p.x for p in pts)) / 2.0
    cz = (min(p.z for p in pts) + max(p.z for p in pts)) / 2.0
    cd = bpy.data.cameras.new("c")
    cd.type = 'ORTHO'
    cd.ortho_scale = ORTHO
    cam = bpy.data.objects.new("c", cd)
    sc.collection.objects.link(cam)
    sc.camera = cam
    a, d = math.radians(azim), 6.0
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
    setup()
    cfgs = configs()
    tmp = os.path.join(os.environ.get("TEMP", "."), "bp_undead_lineup")
    os.makedirs(tmp, exist_ok=True)

    shots, squints, tri = {}, {}, {}
    wanted = [n for _lbl, cells in ROWS for n, _l, _c in cells]
    for name in wanted:
        c = cfgs[name]
        geared = objects_of(c, True)
        bare = objects_of(c, False)
        p = os.path.join(tmp, name + ".png")
        render(geared, p)
        shots[name] = Image.open(p).convert("RGBA")
        for az in READ_AZIMS:
            p2 = os.path.join(tmp, "%s_bare_%d.png" % (name, int(az)))
            render(bare, p2, az)
            im = Image.open(p2).convert("RGBA")
            squints[(name, az)] = im.resize(
                (max(1, int(SQUINT * RES[0] / RES[1])), SQUINT), Image.LANCZOS)
        squints[name] = squints[(name, AZIM)]
        tri[name] = sum(sum(len(pp.vertices) - 2 for pp in bpy.data.objects[n].data.polygons)
                        for n in geared)
        print("[render] %-28s %2d meshes geared / %2d bare   %4d tris"
              % (name, len(geared), len(bare), tri[name]))

    lum = lambda X: (X[..., :3] * np.array([0.2126, 0.7152, 0.0722])).sum(-1)
    print("\n%-20s %-24s %-22s %s"
          % ("step", "silhouette (mean/worst)", "mean |dL| (mean/worst)", "px a -> b"))
    steps = {}
    for label, a, b in STEPS:
        sils, vals = [], []
        for az in READ_AZIMS:
            A = np.asarray(squints[(a, az)]).astype(float)
            B = np.asarray(squints[(b, az)]).astype(float)
            ma, mb = A[..., 3] > 128, B[..., 3] > 128
            union = ma | mb
            sils.append(float((ma ^ mb).sum()) / max(1, int(union.sum())))
            vals.append(float(np.abs(lum(A) - lum(B))[union].mean()))
        A = np.asarray(squints[(a, AZIM)]).astype(float)
        B = np.asarray(squints[(b, AZIM)]).astype(float)
        pa, pb = int((A[..., 3] > 128).sum()), int((B[..., 3] > 128).sum())
        steps[label] = (sum(sils) / len(sils), sum(vals) / len(vals),
                        max(sils), max(vals), pa, pb)
        print("%-20s %7.1f %% / %5.1f %%        %6.2f / %6.2f        %4d -> %4d"
              % (label, steps[label][0] * 100, max(sils) * 100,
                 steps[label][1], max(vals), pa, pb))

    # ---- the sheet ----------------------------------------------------------
    SW, SH = squints[wanted[0]].size
    CELL_W = RES[0] + SW * ZOOM + 26
    CELL_H = RES[1] + 46
    cols = max(len(cells) for _l, cells in ROWS)
    W = 16 + cols * CELL_W
    H = 54 + len(ROWS) * (CELL_H + 12) + 20 * (len(STEPS) + 2)
    sheet = Image.new("RGB", (W, H), (34, 34, 38))
    d = ImageDraw.Draw(sheet)
    d.text((14, 10), "UNDEAD TIER LADDER + REGIMENT VARIANTS   (Caleb 8/24: \"more rag "
                     "tag rusty armor and maybe some arrows sticking out of them\" / "
                     "\"make variants of each type of unit\")", fill=(255, 226, 150))
    d.text((14, 28), "every figure at ortho 2.05 from the RTS angle (azim 40, elev 20); "
                     "the strip to its right is the SAME figure at 44 px, weapon "
                     "excluded -- decree law 3's own instrument",
           fill=(170, 176, 186))

    y = 54
    for label, cells in ROWS:
        d.text((14, y - 2), label, fill=(240, 226, 180))
        for i, (name, letter, cap) in enumerate(cells):
            x = 16 + i * CELL_W
            bg = Image.new("RGBA", shots[name].size, (74, 78, 88, 255))
            big = Image.alpha_composite(bg, shots[name]).convert("RGB")
            sheet.paste(big, (x, y + 14))
            sq = squints[name]
            sbg = Image.new("RGBA", sq.size, (74, 78, 88, 255))
            s = Image.alpha_composite(sbg, sq).convert("RGB").resize(
                (SW * ZOOM, SQUINT * ZOOM), Image.NEAREST)
            sheet.paste(s, (x + RES[0] + 10, y + 14 + RES[1] - SQUINT * ZOOM))
            d.text((x + 2, y + 14 + RES[1] + 2), "%s   %s" % (letter, cap),
                   fill=(232, 232, 214))
            d.text((x + 2, y + 14 + RES[1] + 14), "%d tris" % tri[name],
                   fill=(150, 190, 150))
        y += CELL_H + 12

    d.text((16, y + 2), "44 px READ, averaged over FOUR facings (azim 40/130/220/310) "
                        "because this ladder's register is asymmetry and the unit ships "
                        "into an 8-direction atlas.  worst facing in brackets.",
           fill=(255, 226, 150))
    y += 20
    for label, _a, _b in STEPS:
        sil, val, sil_w, val_w, pa, pb = steps[label]
        col = (150, 210, 150) if (sil >= 0.06 or val >= 8.0) else (230, 180, 120)
        d.text((16, y), "%-20s  silhouette %5.1f %% (best facing %5.1f %%)   "
                        "mean |dL| %6.2f (%6.2f)   %4d -> %4d px at azim 40"
               % (label, sil * 100.0, sil_w * 100.0, val, val_w, pa, pb), fill=col)
        y += 18

    sheet.save(OUT)
    print("\nWROTE", OUT, sheet.size)


main()
