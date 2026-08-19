"""Bring the shared armour library's flat palette into the roster's value band.

WHY THIS EXISTS.  The armour library is deliberately texture-free -- 17 flat
`arm_*` Principled materials, zero images, which is what keeps every piece a
2.6-14 KB GLB and the texture budget trivially satisfied.  Its palette was
authored and reviewed against a FLAT GREY STAGE BODY (`ARMOR_README` section 9:
"the review renders use a flat grey stage body, because the library strips the
unit sheets on arrival"), so nothing in that process could have caught how it
sits against a painted man.

MEASURED on the first armoured roster render, sRGB luminance:

    arm_steel      195      the roster's own body benchmark is  89.1
    arm_mail       159      wpn_steel (already shipping)       203
    arm_leather    128
    arm_leather_dk  98

At 2.2x the value of everything it is worn over, a 48-tri cuirass stops being
armour and becomes a blank white slab stuck to a chest -- it read as the single
loudest thing on every figure and it flattened the two units whose clothing had
just been fixed.  Steel SHOULD be the brightest thing on a soldier; under one
light a polished plate against a wool coat is nearer 1.3-1.5x, not 2.2x.

WHAT IT DOES.  One scalar per material, applied to the LINEAR base colour, solved
so the material's sRGB luminance hits an absolute target.  One scalar moves V and
leaves H and S alone -- the same law the garment lift had to learn the hard way
(a per-channel exponent bleached the whole roster and only the render caught it).
`diffuse_color` is written to match, because Workbench TEXTURE shading falls back
to the VIEWPORT colour for an untextured slot and would otherwise keep showing
the old value in every review render.

ABSOLUTE TARGETS, THEREFORE IDEMPOTENT.  This is the pipeline's own law
(`SKELETAL_TORSO_TARGETS` is the pattern): expressed as "x0.66 of whatever is in
the file" a second run would darken the armour twice with nothing in the file to
say so.  Re-running this converges instead.

THIS IS THE ROSTER'S COPY, NOT THE LIBRARY.  `D:\\Projects\\Asset COllector\\armor`
is read-only and is not touched; only the materials inside the unit blend move.
The right long-term home for these numbers is the library itself, or the shared
armoury texture atlas the weapons pass is deciding on -- recorded as debt in the
roster README rather than fixed in two places.

    blender -b --factory-startup --python tone_armour_materials.py -- <blend> [--dry]
"""
import os
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import unit_lib as L                                            # noqa: E402

#: absolute sRGB luminance targets, chosen against the roster's own body
#: benchmark (L 89.1) rather than in the abstract:
#:   steel   the brightest thing a man wears, but ~1.45x cloth, not 2.2x
#:   mail    oiled rings read DARKER than plate -- it is the t3 tier's whole read
#:   leather sits in the cloth band; a jerkin is not meant to out-shout a tabard
#:   cloth   tabards/cloaks hang over the garment and must not beat it
TARGET_L = {
    "arm_steel": 130.0,
    "arm_mail": 105.0,
    "arm_leather": 92.0,
    "arm_leather_dk": 74.0,
    "arm_cloth": 95.0,
    "arm_gold": 140.0,
}
COEF = (0.2126, 0.7152, 0.0722)


def to_srgb(x):
    return x * 12.92 if x <= 0.0031308 else 1.055 * max(x, 0.0) ** (1 / 2.4) - 0.055


def srgb_lum(rgb):
    return sum(c * to_srgb(v) for c, v in zip(COEF, rgb)) * 255.0


def solve_scale(rgb, target):
    """Scale in LINEAR space; sRGB luminance is monotone in it, so bisect."""
    lo, hi = 1e-4, 40.0
    for _ in range(80):
        mid = (lo + hi) / 2
        if srgb_lum([c * mid for c in rgb]) < target:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    blend, dry = argv[0], "--dry" in argv
    ROOT = r"D:\Projects\BP_RTS_Dark_Shadows"
    bpy.ops.wm.open_mainfile(
        filepath=blend if os.path.isabs(blend) else os.path.join(ROOT, blend))
    rows, missing = [], []
    for name, target in TARGET_L.items():
        m = bpy.data.materials.get(name)
        if m is None:
            missing.append(name)
            continue
        bsdf = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
        assert bsdf, f"{name} has no Principled node"
        inp = bsdf.inputs["Base Color"]
        assert not inp.is_linked, (
            f"{name}: Base Color is LINKED, so `default_value` is inert and setting it "
            f"changes nothing (global ledger, 2026-08-14 lesson 8).  Unlink first.")
        rgb = list(inp.default_value[:3])
        before = srgb_lum(rgb)
        k = solve_scale(rgb, target)
        new = [min(1.0, c * k) for c in rgb]
        after = srgb_lum(new)
        if not dry:
            inp.default_value = (*new, 1.0)
            # Workbench TEXTURE shading reads the VIEWPORT colour for an untextured
            # slot, not the node graph -- without this every review render keeps
            # showing the old value while the node tree says otherwise.
            m.diffuse_color = (*new, 1.0)
        rows.append((name, m.users, before, after, k, rgb, new))
    print(f"{'material':16s} {'use':>3} {'L before':>9} {'L after':>8} {'scale':>7}  "
          f"linear before -> after")
    for n, u, b, a, k, r0, r1 in rows:
        print(f"{n:16s} {u:3d} {b:9.1f} {a:8.1f} {k:7.3f}  "
              f"{tuple(round(c,3) for c in r0)} -> {tuple(round(c,3) for c in r1)}")
    if missing:
        print(f"[note] not in this blend, nothing to do: {missing}")
    assert rows, "no arm_* material in this blend -- wrong file?"
    for n, _, _, a, _, _, _ in rows:
        assert abs(a - TARGET_L[n]) < 0.6, f"{n} landed at {a:.1f}, wanted {TARGET_L[n]}"
    if dry:
        print("[dry] nothing written")
        return
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_mainfile(filepath=bpy.data.filepath, compress=True)
    b1 = bpy.data.filepath + "1"
    if os.path.exists(b1):
        os.remove(b1)
    print(f"[saved] {bpy.data.filepath}")


main()
