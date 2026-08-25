"""Renders of the showcase, from the SAVED review scene.  Writes files only.

    blender -b production/human_review_scene.blend --factory-startup \
        -P tools/blender/units/render_showcase.py

Outputs
    production/showcase_check.png   wide master + one close strip per race and the
                                    mounted rank, at the project's RTS angle
    production/showcase_44px.png    the whole field at map zoom -- the scale where
                                    a figure is 44 px tall, which is the size the
                                    player actually judges these units at

Nothing is saved back.  `hide_render` is used to isolate each strip and is put
back before the next one, and the blend is never written.

The angle is not invented: AZIM 40 / ELEV 20 ortho is `measure_tier_read.py:51`,
"the lineup's RTS angle", and every tier-read number in the ledger was measured
through it.
"""
import bpy
import os
import sys
import math
import json
from mathutils import Vector, Euler

ROOT = r"D:\Projects\BP_RTS_Dark_Shadows"
OUT_CHECK = os.path.join(ROOT, "production", "showcase_check.png")
OUT_44 = os.path.join(ROOT, "production", "showcase_44px.png")
REPORT = os.path.join(ROOT, "production", "showcase_render_report.json")
TMP = os.path.join(os.environ.get("TEMP", "."), "bp_showcase")

AZIM, ELEV = 40.0, 20.0
FRAME = 113                # one of the staging tool's own contact-sample frames
PX_PER_M_44 = 44.0 / 1.8   # a 1.8 m man is 44 px -- the project's squint height
# A close row has to be CLOSE.  The first version rendered each block into an
# 1800 x 300 strip; a 66 m ladder in 1800 px is 27 px/m, so the "close row" put
# the men at 49 px -- barely over the 44 px squint height the OTHER render is for.
# Fixing the metres-per-pixel instead of the pixel box is what makes it a close
# row: 48 px/m puts a 1.8 m man at 86 px and a 2.93 m Tegnar at 140.
PX_PER_M_STRIP = 48.0
MASTER_W, MASTER_H = 1800, 820
SHEET_W = 1800
STRIP_H_MAX = 620
LABEL_H = 28

# name -> (title, predicate on the ROOT object name)
STRIPS = [
    ("HUMAN EMPIRE  the roster line, y=0  (HE_* base clips ARE the human personality)",
     lambda n: n in {
         "PSXRig_spearman", "PSXRig_swordsman", "PSXRig_sword_shield", "PSXRig_archer",
         "PSXRig_crossbowman", "PSXRig_musketeer", "PSXRig_siege_crew",
         "PSXRig_spearman_armoured", "PSXRig_knight", "PSXRig_village_levy",
         "PSXRig_provincial_spears", "PSXRig_provincial_swords",
         "PSXRig_town_shieldmen", "PSXRig_hooked_polearms", "PSXRig_longblades"}),
    ("UNDEAD  roster line y=8 -- UD_* shamble layer, + the two Gibbet-Risen (x15, x21)",
     lambda n: n in {"PSXRig_skeleton", "PSXRig_skeleton.001", "PSXRig_skeleton.002",
                     "PSXRig_barrowward", "PSXRig_vespera", "undead_horse_rig"}
     or n.startswith("ZB_")),
    ("UNDEAD LADDER  y=10 attack family, y=13 movement family",
     lambda n: n.startswith("UL_")),
    ("ORCS  HL_ ladder y=19, all on OR_sword_idle (the horde agent's clip, verified not re-pointed)"
     "  + his carriage master at x0 y16",
     lambda n: n.startswith("HL_orc") or n == "PSXRig_orc"),
    ("GOBLINS  HL_ ladder y=21.3 on GB_spear_idle  + his master figure at x3 y16",
     lambda n: n.startswith("HL_goblin") or n == "PSXRig_goblin"),
    ("LIZARDMEN  shipped pair y=24 and the three rungs y=26/28/30 -- LZ_* tail-wiggle layer",
     lambda n: n.startswith("LL_") or n in {"PSXRig_lizard", "drake_rig"}),
    ("TEGNAR  shipped figure y=32 and the three rungs y=34/36/38 -- TG_* heavy layer",
     lambda n: n.startswith("TG_") or n in {"PSXRig_tegnar", "tg_heavy_horse_rig",
                                            "TGref_PSXRig_spearman"}),
    ("MOUNTED RANK  one cavalry unit per race, y=-28  (human / undead / lizard / tegnar / goblin / orc)",
     lambda n: n.startswith("CR_")),
]


RENDERABLE = ('MESH', 'FONT', 'CURVE', 'SURFACE', 'META')


def roots():
    """renderable object -> its root object name.

    FONT objects matter and the first pass missed them: this scene carries 3D
    ground labels (`TLtxt_*`, `TGtxt_*`, `label_*`) that are FONT, not MESH, so a
    `if o.type == 'MESH'` isolation left every one of them switched on and each
    close row came out with three other blocks' captions floating through it.
    """
    out = {}
    for o in bpy.context.scene.objects:
        if o.type not in RENDERABLE:
            continue
        r = o
        while r.parent is not None:
            r = r.parent
        out[o.name] = r.name
    return out


def setup():
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_WORKBENCH'
    sc.display.shading.light = 'STUDIO'
    sc.display.shading.color_type = 'TEXTURE'
    sc.display.shading.show_cavity = False
    sc.display.shading.show_object_outline = False
    sc.display.shading.background_type = 'VIEWPORT'
    sc.display.shading.background_color = (0.34, 0.35, 0.38)
    sc.render.film_transparent = False
    sc.world = sc.world or bpy.data.worlds.new("w")
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_mode = 'RGB'
    sc.render.resolution_percentage = 100
    sc.frame_set(FRAME)


def cam_basis():
    a = math.radians(AZIM)
    e = math.radians(ELEV)
    fwd = Vector((-math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), -math.sin(e)))
    right = Vector((math.cos(a), math.sin(a), 0.0)).normalized()
    up = right.cross(fwd).normalized()
    return fwd, right, up


def frame_and_render(names, path, res_x, res_y, px_per_m=None, pad=0.35,
                     keep_text=False):
    """Point an ortho camera at exactly `names` and write `path`."""
    sc = bpy.context.scene
    r2r = roots()
    keep = set(names)
    saved = {}
    for o in bpy.context.scene.objects:
        if o.type in RENDERABLE:
            saved[o.name] = o.hide_render
            if keep_text and o.type != 'MESH':
                o.hide_render = False
            else:
                o.hide_render = r2r.get(o.name) not in keep
    dg = bpy.context.evaluated_depsgraph_get()
    pts = []
    for o in bpy.context.scene.objects:
        if o.type not in RENDERABLE or o.hide_render or o.type != 'MESH':
            continue
        ev = o.evaluated_get(dg)
        mw = ev.matrix_world
        pts += [mw @ Vector(c) for c in ev.bound_box]
    if not pts:
        for n, v in saved.items():
            bpy.data.objects[n].hide_render = v
        return None
    fwd, right, up = cam_basis()
    us = [p.dot(right) for p in pts]
    vs = [p.dot(up) for p in pts]
    ws = [p.dot(fwd) for p in pts]
    cu, cv = (min(us) + max(us)) / 2.0, (min(vs) + max(vs)) / 2.0
    wide = (max(us) - min(us)) + pad * 2
    high = (max(vs) - min(vs)) + pad * 2

    if px_per_m is not None:
        res_x = int(math.ceil(wide * px_per_m))
        res_y = int(math.ceil(high * px_per_m))
    else:
        # keep the requested pixel box; grow the view so nothing is cropped
        if wide / res_x > high / res_y:
            high = wide * res_y / res_x
        else:
            wide = high * res_x / res_y
    sc.render.resolution_x, sc.render.resolution_y = res_x, res_y

    dist = (max(ws) - min(ws)) + 40.0
    centre = right * cu + up * cv + fwd * (min(ws) - 20.0)
    cd = bpy.data.cameras.new("_showcase_cam")
    cd.type = 'ORTHO'
    cd.ortho_scale = wide if res_x >= res_y else high
    cd.clip_start, cd.clip_end = 0.01, dist + 200.0
    cam = bpy.data.objects.new("_showcase_cam", cd)
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.location = centre
    cam.rotation_euler = Euler((math.radians(90 - ELEV), 0.0, math.radians(AZIM)), 'XYZ')
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam, do_unlink=True)
    bpy.data.cameras.remove(cd)
    for n, v in saved.items():
        bpy.data.objects[n].hide_render = v
    return dict(path=path, res=[res_x, res_y], ortho_m=round(wide, 3),
                figures=len(keep))


def main():
    from PIL import Image, ImageDraw, ImageFont
    os.makedirs(TMP, exist_ok=True)
    setup()
    rep = {"frame": FRAME, "azim": AZIM, "elev": ELEV, "strips": []}

    all_roots = sorted(set(roots().values()))

    # ---- the wide master ----------------------------------------------------
    m = frame_and_render(all_roots, os.path.join(TMP, "master.png"),
                         MASTER_W, MASTER_H, pad=1.0, keep_text=True)
    rep["master"] = m
    print("[master]", m)

    tiles = []
    for title, pred in STRIPS:
        names = [n for n in all_roots if pred(n)]
        p = os.path.join(TMP, "strip_%d.png" % len(tiles))
        r = frame_and_render(names, p, 0, 0, px_per_m=PX_PER_M_STRIP, pad=0.6)
        rep["strips"].append(dict(title=title, figures_named=len(names),
                                  **(r or {})))
        print("[strip]", title, r)
        tiles.append((title, p))

    # ---- the 44 px map-zoom pass -------------------------------------------
    f = frame_and_render(all_roots, OUT_44, 0, 0, px_per_m=PX_PER_M_44, pad=1.0)
    rep["map_zoom"] = f
    rep["map_zoom"]["px_per_m"] = round(PX_PER_M_44, 3)
    print("[44px]", f)

    # ---- compose ------------------------------------------------------------
    try:
        font = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 18)
    except Exception:
        font = ImageFont.load_default()
    master = Image.open(os.path.join(TMP, "master.png")).convert("RGB")
    master = master.resize((MASTER_W, int(master.height * MASTER_W / master.width)))
    H = master.height + LABEL_H
    strips = []
    for title, p in tiles:
        im = Image.open(p).convert("RGB")
        # scale down only if it does not fit; never scale UP (that would fake a
        # resolution the render does not have)
        s = min(1.0, SHEET_W / im.width, STRIP_H_MAX / im.height)
        if s < 1.0:
            im = im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))),
                           Image.LANCZOS)
        strips.append((title, im))
        H += im.height + LABEL_H

    sheet = Image.new("RGB", (SHEET_W, H), (22, 22, 26))
    d = ImageDraw.Draw(sheet)
    y = 0
    d.text((8, 6), "BP RTS DARK SHADOWS  --  ALL FIVE ARMIES ANIMATED  --  "
                   "frame %d of 1..300, RTS angle azim %g / elev %g"
           % (FRAME, AZIM, ELEV), font=font, fill=(235, 235, 210))
    y += LABEL_H
    sheet.paste(master, ((SHEET_W - master.width) // 2, y))
    y += master.height
    for title, im in strips:
        d.text((8, y + 5), title, font=font, fill=(235, 220, 160))
        y += LABEL_H
        sheet.paste(im, ((SHEET_W - im.width) // 2, y))
        y += im.height
    sheet.save(OUT_CHECK)
    print("[compose]", OUT_CHECK, sheet.size)
    rep["out"] = [OUT_CHECK, OUT_44]
    rep["bytes"] = {OUT_CHECK: os.path.getsize(OUT_CHECK),
                    OUT_44: os.path.getsize(OUT_44)}

    for f in os.listdir(TMP):                 # the owner's disk runs near full
        os.remove(os.path.join(TMP, f))
    os.rmdir(TMP)
    with open(REPORT, "w") as fh:
        json.dump(rep, fh, indent=1)
    print("REPORT", REPORT)


main()
