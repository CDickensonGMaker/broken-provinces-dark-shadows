"""Put a unit's LIVERY on its untextured cloth armour (tabard, cloak, surcoat).

    blender -b --factory-startup --python livery_armour_cloth.py -- <blend> [--dry]

WHY.  Decree section IV law 7 -- *"Faction colour is an ACCENT, not a garment.
Tabard, sash, shield device, banner"* -- names the TABARD as the first place the
colour goes.  The armour library ships `t5_tabard` and `t5_cloak` on `arm_cloth`,
a flat untextured Principled material, because the library reviews its work on a
grey stage body and has no idea which unit will wear a piece.  Rendered, the Lord
Warden's whole torso came out one grey slab from collar to knee and the livery he
was composed with was completely hidden behind it.  A grey tabard is the exact
inverse of the law.

WHAT IT DOES.  One material per unit per colour, `arm_livery_<colour>`, holding
the SAME RGB the sheet composer's `LIVERY_COLOURS` uses -- one table, so a man's
cloth armour and his painted garment cannot drift apart.  Assigned to the objects
a config's `armour_livery` block names.  Absolute, therefore idempotent: the
material is (re)written to the table's value every run, never scaled by what is
already there.

WHY NOT `tone_armour_materials.py`.  That brings the library's palette into the
roster's VALUE band, one scalar per shared material.  This is a per-unit HUE
assignment and the two must not be the same pass: toning a livery would drag every
unit's colour toward one luminance and undo the point of a bold hue.  The livery
colours are already chosen to sit inside the value band (red L95, gold L136,
black L71 -- see the composer's own comments), so nothing needs toning afterwards.
"""
import json
import os
import sys

import bpy

ROOT = r"D:\Projects\BP_RTS_Dark_Shadows"
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import unit_lib as L                                                # noqa: E402

ARGV = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
DRY = "--dry" in ARGV
BLEND = os.path.join(ROOT, [a for a in ARGV if not a.startswith("--")][0])
CFG_DIR = os.path.join(HERE, "configs")

#: imported by name rather than copied, so there is ONE livery table in the tree
sys.path.insert(0, HERE)


def livery_colours():
    """`compose_human_sheet.LIVERY_COLOURS` without importing Blender-hostile deps."""
    src = open(os.path.join(HERE, "compose_human_sheet.py")).read()
    ns = {}
    start = src.index("LIVERY_COLOURS = {")
    end = src.index("}", start) + 1
    exec(src[start:end], ns)                                        # noqa: S102
    return ns["LIVERY_COLOURS"]


def srgb_to_linear(c):
    c = c / 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def main():
    bpy.ops.wm.open_mainfile(filepath=BLEND)
    bpy.context.preferences.filepaths.save_version = 0
    COLOURS = livery_colours()

    done = 0
    for f in sorted(os.listdir(CFG_DIR), key=lambda s: int(s.split("_")[0])):
        if not f.endswith(".json"):
            continue
        cfg = L.load_config(os.path.join(CFG_DIR, f), ROOT)
        blk = cfg.get("armour_livery")
        if not blk:
            continue
        colour = blk["colour"]
        assert colour in COLOURS, "%s: no livery colour %r in the composer's table" % (
            cfg["name"], colour)
        rgb = COLOURS[colour]
        mname = "arm_livery_" + colour
        mat = bpy.data.materials.get(mname) or bpy.data.materials.new(mname)
        mat.use_nodes = True
        bsdf = next((n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
        if bsdf is None:
            mat.node_tree.nodes.clear()
            out = mat.node_tree.nodes.new("ShaderNodeOutputMaterial")
            bsdf = mat.node_tree.nodes.new("ShaderNodeBsdfPrincipled")
            mat.node_tree.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
        lin = tuple(srgb_to_linear(c) for c in rgb)
        bsdf.inputs["Base Color"].default_value = lin + (1.0,)
        bsdf.inputs["Roughness"].default_value = 1.0
        bsdf.inputs["Metallic"].default_value = 0.0
        if "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = 0.0
        # Workbench TEXTURE shading falls back to the VIEWPORT colour on an
        # untextured slot; without this every review render keeps showing grey.
        mat.diffuse_color = lin + (1.0,)

        names = {n for n, rec in L.armour_pieces(cfg)
                 if rec["piece"] in blk["pieces"]}
        assert names, "%s: armour_livery names %s, none of which it wears" % (
            cfg["name"], blk["pieces"])
        for n in sorted(names):
            o = bpy.data.objects[n]
            was = o.data.materials[0].name if o.data.materials else "<none>"
            if not DRY:
                o.data.materials.clear()
                o.data.materials.append(mat)
            print("  %-34s %-14s -> %-20s sRGB %s" % (n, was, mname, rgb))
            done += 1
    print("[livery] %d cloth pieces re-materialled" % done)
    if DRY:
        print("[livery] DRY -- nothing written")
        return
    bpy.ops.wm.save_as_mainfile(filepath=BLEND, compress=True)
    print("[livery] saved", BLEND)


main()
