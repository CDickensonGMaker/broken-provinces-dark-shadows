"""THE PANEL CALEB JUDGES: face fix before/after, the tier ladder, the look
variants, and every one of them at 44 px.

    blender -b --factory-startup --python render_tegnar_tier_lineup.py

Writes `production\\tegnar_tier_lineup.png`.  Reads `tegnar_units.blend` and
`production/tegnar_tier_manifest.json` from disk -- so the panel can only ever
depict a state that exists on disk, which is the standing rule after a render
once showed a helm that had already been overwritten.

RENDERS MUST SHOW THE SHIPPING STATE (memory: `renders-must-show-the-shipping-state`).
Every figure below is ISOLATED to exactly the object set the manifest names for
that tier and variant -- nothing else in the file is visible -- so what he sees
is what the exporter would bake.

FLAT.  `show_specular_highlight = False`: Workbench's studio specular measured a
bitumen-black board at L 35.6 face-on and L 105.0 in three-quarter on 8/24, a 3x
lift depicting nothing, because these assets ship to a flat shader.

The BEFORE head is `production/_tegnar_before/head_before_2026-08-24.png`, cut
from the 8/24 `tegnar_check.png` before this pass overwrote it.  It is the only
surviving picture of the face he rejected and it is kept deliberately.
"""
import json
import math
import os
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
import tegnar_spec as TS                                        # noqa: E402

ROOT = r"D:\Projects\BP_RTS_Dark_Shadows"
BLEND = os.path.join(ROOT, r"assets\models\units\tegnar\tegnar_units.blend")
HUMAN = os.path.join(ROOT, r"assets\models\units\human_empire\human_empire_units.blend")
MANIFEST = os.path.join(ROOT, "production", "tegnar_tier_manifest.json")
BEFORE = os.path.join(ROOT, "production", "_tegnar_before",
                      "head_before_2026-08-24.png")
OUT = os.path.join(ROOT, "production", "tegnar_tier_lineup.png")
TMP = os.path.join(os.environ.get("TEMP", "."), "bp_tegnar_lineup")

FIG = 300               # px per full-figure render
HEAD = 340


def setup(sc):
    sc.render.engine = 'BLENDER_WORKBENCH'
    sh = sc.display.shading
    sh.light = 'STUDIO'
    sh.color_type = 'TEXTURE'
    sh.show_specular_highlight = False
    sc.render.film_transparent = True
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_mode = 'RGBA'


def shoot(sc, cam, ctr, span, res, deg, path):
    cam.data.ortho_scale = span
    a = math.radians(deg)
    cam.location = ctr + Vector((math.sin(a) * 12.0, -math.cos(a) * 12.0, 0.0))
    cam.rotation_euler = (math.radians(90), 0.0, a)
    sc.render.resolution_x = sc.render.resolution_y = res
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    return path


def main():
    bpy.ops.wm.open_mainfile(filepath=BLEND)
    with open(MANIFEST) as f:
        man = json.load(f)
    sc = bpy.context.scene
    setup(sc)
    for o in bpy.data.objects:
        if o.type == 'ARMATURE':
            o.hide_render = True

    cam_d = bpy.data.cameras.new("c")
    cam_d.type = 'ORTHO'
    cam = bpy.data.objects.new("c", cam_d)
    sc.collection.objects.link(cam)
    sc.camera = cam

    os.makedirs(TMP, exist_ok=True)
    H = TS.TEGNAR_H
    fig_ctr = Vector((0.0, 0.0, H * 0.5))
    fig_span = H * 1.12

    def isolate(names):
        keep = set(names)
        for o in bpy.data.objects:
            if o.type == 'MESH':
                o.hide_render = o.name not in keep

    shots = {}
    for key in ("t1a", "t2a", "t3a", "t1b", "t2b", "t3b", "t1c", "t2c", "t3c"):
        isolate(man["sets"][key]["objects"])
        shots[key] = [shoot(sc, cam, fig_ctr, fig_span, FIG, d,
                            os.path.join(TMP, f"{key}_{i}.png"))
                      for i, d in enumerate((0.0, 40.0))]
        print(f"  shot {key}: {man['sets'][key]['tris']} tris, "
              f"{len(man['sets'][key]['objects'])} objects")

    # the head, after -- isolated to t2a so it is the shipping head
    isolate(man["sets"]["t2a"]["objects"])
    zs = []
    for n in ("tg_umen_rider_muzzle", "tg_umen_rider_helm", "tg_umen_rider_ears"):
        o = bpy.data.objects[n]
        zs += [(o.matrix_world @ v.co).z for v in o.data.vertices]
    hz1, hz0 = max(zs), min(zs) - 0.16
    hspan = (hz1 - hz0) * 1.18
    hctr = Vector((0.0, 0.0, (hz0 + hz1) * 0.5))
    heads = [shoot(sc, cam, hctr, hspan, HEAD, d,
                   os.path.join(TMP, f"head_{i}.png"))
             for i, d in enumerate((0.0, 35.0, 90.0))]

    # ---- compose ------------------------------------------------------------
    sys.path.insert(0, os.path.join(ROOT, r"tools\blender\pylibs"))
    from PIL import Image, ImageDraw
    pad = 10
    W = 2020
    sheet = Image.new("RGB", (W, 1500), (52, 52, 56))
    d = ImageDraw.Draw(sheet)

    d.text((pad, 8), f"TEGNAR  --  FACE FIX, TIER LADDER, LOOK VARIANTS   |   "
                     f"stature {TS.TEGNAR_H:.4f} m (his +20 %, was 2.4384)   |   "
                     f"rig {TS.SCALE}   |   heavy horse x{TS.HORSE_REL}",
           fill=(245, 235, 205))

    # --- ROW 1: the face, before and after
    y = 30
    d.text((pad, y), "1  THE FACE.  His words: \"still kinda have a dog face and it "
                     "looks like they have abs on their face\"", fill=(235, 200, 140))
    y += 18
    bef = Image.open(BEFORE).convert("RGB").resize((HEAD, HEAD), Image.LANCZOS)
    sheet.paste(bef, (pad, y))
    d.text((pad + 4, y + HEAD - 30), "BEFORE (8/24 shipped)", fill=(255, 190, 170))
    d.text((pad + 4, y + HEAD - 16), "muzzle 103.5 mm proud = 44.6% of head h",
           fill=(255, 190, 170))
    x = pad + HEAD + pad
    for i, p in enumerate(heads):
        im = Image.open(p).convert("RGBA")
        sheet.paste(im, (x, y), im)
        d.text((x + 4, y + HEAD - 30),
               ["AFTER front", "AFTER three-quarter", "AFTER profile"][i],
               fill=(170, 255, 190))
        x += HEAD + pad
    facts = [
        "muzzle DELETED -- measured, it cost 22% of the face's own",
        "  horizontal structure at 44 px (sd 25.84->23.63)",
        "brow shelf only: 14.0 mm proud, 122.8 mm wide = 8.77 wide-to-proud",
        "  (gate >= 1.60; the 8/24 muzzle was 1.05, a snout by definition)",
        "covers 7.5% of the head's front island (was 70%)",
        "head depth 220.2 / height 232.2 = 0.948 (was 1.334; covers 1.00)",
        "",
        "\"abs\": the mask's lit polys sampled HIDE and its dark polys",
        "HIDE_DK -- both TORSO FRONT crops, painted rectus blocks.",
        "Now FACE_LIT / FACE_DK / SKULL, cut from the FACE painting's",
        "own brow band, socket band and cranium, gated for banding.",
        "",
        "and the FACE cell source rect was mis-registered by 7 px and",
        "then stretched 1.97x vertically.  Now 1.004x, asserted.",
    ]
    for i, t in enumerate(facts):
        d.text((x + 6, y + 6 + i * 15), t, fill=(215, 215, 210))

    # --- ROW 2: the tier ladder
    y += HEAD + pad + 6
    d.text((pad, y), "2  THE TIER LADDER.  His words: \"tegners have larger than "
                     "usual armors they make\"  --  self-forged OVERSIZE, matched "
                     "pairs, clean edges", fill=(235, 200, 140))
    y += 18
    x = pad
    for tier, label in (("t1", "t1 OUTRIDER  (no helm, bone-white wrap)"),
                        ("t2", "t2 UMEN RIDER  (comb helm, cloak)"),
                        ("t3", "t3 STANDARD-SWORN  (oversize slabs+bracers)")):
        t = man["tiers"][tier]
        x0 = x
        for p in shots[tier + "a"]:
            im = Image.open(p).convert("RGBA")
            sheet.paste(im, (x, y), im)
            x += FIG - 44
        x += 34
        d.text((x0 + 8, y + FIG - 34), label, fill=(230, 205, 150))
        d.text((x0 + 8, y + FIG - 20),
               f"{man['sets'][tier+'a']['tris']} tris   kit "
               f"{t['kit_width_px_at_44']:.1f} px   head top "
               f"{t['head_top_px_at_44']:.1f} px  of a 44 px figure",
               fill=(200, 200, 195))

    # --- ROW 3: the look variants (t3, where there is most to see)
    y += FIG + pad
    d.text((pad, y), "3  LOOK VARIANTS, 3 per tier.  His words: \"every unit type "
                     "gets 2-3 intra-regiment look variants so its not visually too "
                     "boring\"  --  t3 shown", fill=(235, 200, 140))
    y += 18
    x = pad
    for v, note in (("a", "a  base: HIDE hide, oxblood cloak, chest band"),
                    ("b", "b  HIDE_B hide, CLOAK_B/YOKE_B, NO chest band"),
                    ("c", "c  HIDE_C hide, YOKE_B, NO CLOAK")):
        im = Image.open(shots["t3" + v][0]).convert("RGBA")
        sheet.paste(im, (x, y), im)
        d.text((x + 4, y + FIG - 18), note, fill=(210, 210, 205))
        x += FIG - 40
    # and the three hide tones side by side at t1, where the body shows most
    x += 40
    for v in ("a", "b", "c"):
        im = Image.open(shots["t1" + v][1]).convert("RGBA")
        sheet.paste(im, (x, y), im)
        d.text((x + 4, y + FIG - 18), f"t1{v}", fill=(210, 210, 205))
        x += FIG - 40

    # --- ROW 4: 44 px, which is the instrument
    y += FIG + pad
    d.text((pad, y), "4  AT 44 px AND 96 px -- the acceptance sizes.  A tier that "
                     "only reads at 300 px is not a tier.", fill=(235, 200, 140))
    y += 20
    x = pad
    for px, zoom in ((96, 2), (44, 3)):
        for key in ("t1a", "t2a", "t3a", "t3b", "t3c"):
            im = Image.open(shots[key][0]).convert("RGBA")
            w = int(round(px * 1.12))          # the render is 1.12x figure height
            sm = im.resize((w, w), Image.LANCZOS)
            big = sm.resize((w * zoom, w * zoom), Image.NEAREST)
            sheet.paste(big, (x, y + 14), big)
            d.text((x, y), f"{key} @{px}", fill=(205, 205, 200))
            x += w * zoom + 12
        x += 26

    # --- the head at 96 and 44 too
    y += 96 * 2 + 40
    d.text((pad, y), "   the HEAD at those sizes (the head is 0.677 m of a "
                     f"{TS.TEGNAR_H:.2f} m figure):", fill=(205, 205, 200))
    x = pad + 430
    for px in (96, 44):
        w = max(6, int(round(px * 0.677 / TS.TEGNAR_H)))
        for i, p in enumerate(heads):
            im = Image.open(p).convert("RGBA").resize((w, w), Image.LANCZOS)
            big = im.resize((w * 7, w * 7), Image.NEAREST)
            sheet.paste(big, (x, y - 4), big)
            x += w * 7 + 12
        x += 30

    sheet.save(OUT)
    print(f"wrote {OUT} {sheet.size} ({os.path.getsize(OUT):,} B)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
