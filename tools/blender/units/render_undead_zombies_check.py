"""The contact sheet for Caleb's eye: `production/undead_zombies_check.png`.

    blender -b --factory-startup --python render_undead_zombies_check.py

RENDERS SHOW THE SHIPPING STATE.  Each row renders ONLY the objects that figure
actually ships -- its body plus its own armour, re-cuts and weapon, read out of
the config, never "everything under the rig" -- so a piece nobody wired in is
missing from the picture instead of being quietly filled in by a neighbour.

Three rows, because a new unit is only legible next to the line it joins: the
shipped `undead_skeleton` t1 first, then the two zombies.  Six columns: front,
the RTS three-quarter, side, back, a head close-up (the faces are the whole point
of this job), and the 44 px read, which is the size the player actually sees.
"""
import json
import math
import os
import sys

import bpy
from mathutils import Euler, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import unit_lib as L                                                # noqa: E402
import zombie_dressing as Z                                         # noqa: E402

BLEND = os.path.join(Z.ROOT, Z.BLEND)
OUT = os.path.join(Z.ROOT, "production", "undead_zombies_check.png")
SCRATCH = os.path.join(Z.ROOT, "production", "_zed_shots")
RES = (300, 460)
ORTHO = 2.05
ELEV = 20.0
HEAD_RES = (300, 300)
HEAD_ORTHO = 0.42

ROWS = [
    ("undead_skeleton (shipped t1, reference)", "2_undead_skeleton",
     ["ud_skeleton_body", "ud_skel_t1_grave_wrap", "ud_skel_t1_grave_belt",
      "ud_skeleton_sword"]),
    ("undead_gibbet_risen  (RECON 'farmer')", "68_undead_gibbet_risen", None),
    ("undead_gibbet_risen_b  (RECON 'rotted')", "69_undead_gibbet_risen_b", None),
]
VIEWS = [("front", 0.0), ("RTS 3/4", 40.0), ("side", 90.0), ("back", 180.0)]


def ship_set(cfg, fig):
    """Exactly what this unit ships, from its own config."""
    names = [cfg["body"]]
    names += [n for n, _ in L.armour_pieces(cfg)]
    names += ["%s_%s" % (fig["prefix"], r["piece"]) for r in cfg.get("recut", [])]
    names += list(cfg.get("extra_meshes", []))
    return names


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
    # Blender 5's default view transform crushes flat PSX textures -- always Standard
    sc.view_settings.view_transform = L.RENDER_VIEW_TRANSFORM
    return sc


def render(names, path, azim, res, ortho, head_only=False):
    sc = bpy.context.scene
    sc.render.resolution_x, sc.render.resolution_y = res
    want = set(names)
    for o in bpy.data.objects:
        if o.type == 'MESH':
            o.hide_render = o.name not in want
    dg = bpy.context.evaluated_depsgraph_get()
    pts = [bpy.data.objects[n].evaluated_get(dg).matrix_world @ Vector(c)
           for n in names for c in bpy.data.objects[n].bound_box]
    cx = (min(p.x for p in pts) + max(p.x for p in pts)) / 2.0
    cz = (min(p.z for p in pts) + max(p.z for p in pts)) / 2.0
    if head_only:
        # frame on the HEAD, measured off the body's own Head vertex group rather
        # than guessed from a fraction of stature
        body = bpy.data.objects[names[0]]
        gi = body.vertex_groups["mixamorig:Head"].index
        zs = [(body.matrix_world @ v.co).z for v in body.data.vertices
              if any(g.group == gi and g.weight > 0.5 for g in v.groups)]
        cz = (min(zs) + max(zs)) / 2.0
    cd = bpy.data.cameras.new("c")
    cd.type = 'ORTHO'
    cd.ortho_scale = ortho
    cam = bpy.data.objects.new("c", cd)
    sc.collection.objects.link(cam)
    sc.camera = cam
    a, d = math.radians(azim), 6.0
    cam.location = Vector((cx + d * math.sin(a) * math.cos(math.radians(ELEV)),
                           cx * 0 - d * math.cos(a) * math.cos(math.radians(ELEV)),
                           cz + d * math.sin(math.radians(ELEV))))
    cam.rotation_euler = Euler((math.radians(90 - ELEV), 0, a), 'XYZ')
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam, do_unlink=True)


def main():
    from PIL import Image, ImageDraw

    os.makedirs(SCRATCH, exist_ok=True)
    bpy.ops.wm.open_mainfile(filepath=BLEND)
    setup()

    shots = {}
    for label, cfgname, explicit in ROWS:
        cfg = L.load_config(os.path.join(Z.CONFIG_DIR, cfgname + ".json"))
        fig = next((f for f in Z.FIGURES if f["name"] == cfg["name"]), None)
        names = explicit if explicit else ship_set(cfg, fig)
        names = [n for n in names if n in bpy.data.objects]
        print("[row] %-42s %d objects: %s" % (label, len(names), names))
        for vname, azim in VIEWS:
            p = os.path.join(SCRATCH, "%s_%s.png" % (cfg["name"], vname.replace("/", "")))
            render(names, p, azim, RES, ORTHO)
            shots[(label, vname)] = p
        p = os.path.join(SCRATCH, "%s_head.png" % cfg["name"])
        render(names, p, 0.0, HEAD_RES, HEAD_ORTHO, head_only=True)
        shots[(label, "head")] = p

    # ---- the contact sheet -------------------------------------------------
    cols = [v for v, _ in VIEWS] + ["head", "44 px"]
    PAD, TOP, LEFT = 10, 54, 300
    cw = {c: (RES[0] if c in [v for v, _ in VIEWS] else HEAD_RES[0] if c == "head" else 176)
          for c in cols}
    W = LEFT + sum(cw[c] + PAD for c in cols) + PAD
    H = TOP + len(ROWS) * (RES[1] + PAD) + PAD + 40
    sheet = Image.new("RGB", (W, H), (24, 24, 28))
    d = ImageDraw.Draw(sheet)
    d.text((14, 14), "UNDEAD ARMY -- the two RECON zombies, re-dressed medieval.  "
                     "Workbench TEXTURE, Standard view transform, ortho 2.05, elev 20.  "
                     "Each row renders ONLY what that unit ships.", fill=(255, 225, 140))
    x = LEFT
    for c in cols:
        d.text((x + 4, 36), c, fill=(170, 200, 255))
        x += cw[c] + PAD
    y = TOP
    for label, cfgname, _ in ROWS:
        d.text((14, y + 8), label, fill=(255, 255, 255))
        cfg = json.load(open(os.path.join(Z.CONFIG_DIR, cfgname + ".json")))
        fig = next((f for f in Z.FIGURES if f["name"] == cfg["name"]), None)
        if fig:
            d.text((14, y + 26), "face %s / flesh %s" % (fig["face_cell"], fig["flesh_cell"]),
                   fill=(170, 170, 170))
            d.text((14, y + 44), fig["look"][:44], fill=(150, 150, 150))
            d.text((14, y + 60), fig["look"][44:92], fill=(150, 150, 150))
        x = LEFT
        for c in cols:
            if c == "44 px":
                src = Image.open(shots[(label, "RTS 3/4")]).convert("RGBA")
                bb = src.getbbox()
                fig44 = src.crop(bb) if bb else src
                s = 44.0 / max(fig44.size)
                small = fig44.resize((max(1, int(fig44.width * s)),
                                      max(1, int(fig44.height * s))), Image.LANCZOS)
                d.text((x + 2, y + 4), "%dx%d" % small.size, fill=(120, 120, 120))
                big = small.resize((small.width * 4, small.height * 4), Image.NEAREST)
                bg = Image.new("RGBA", big.size, (24, 24, 28, 255))
                bg.alpha_composite(big)
                sheet.paste(bg.convert("RGB"), (x + 4, y + 20))
                sm = Image.new("RGBA", small.size, (24, 24, 28, 255))
                sm.alpha_composite(small)
                sheet.paste(sm.convert("RGB"), (x + 4, y + 30 + big.height))
            else:
                im = Image.open(shots[(label, c)]).convert("RGBA")
                bg = Image.new("RGBA", im.size, (24, 24, 28, 255))
                bg.alpha_composite(im)
                sheet.paste(bg.convert("RGB"), (x, y))
            x += cw[c] + PAD
        y += RES[1] + PAD
    d.text((14, H - 30), "44 px column: the RTS 3/4 shot cropped to the figure and "
                         "resampled to 44 px on its long side -- shown at 4x and at 1:1.",
           fill=(140, 140, 140))
    sheet.save(OUT)
    print("[sheet]", OUT, sheet.size)
    for p in shots.values():
        if os.path.exists(p):
            os.remove(p)
    if os.path.isdir(SCRATCH) and not os.listdir(SCRATCH):
        os.rmdir(SCRATCH)


main()
