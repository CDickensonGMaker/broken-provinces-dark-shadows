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
#:
#: THE UNDEAD BLOCK (2026-08-24) comes from `war_room/analysis/race_armor_research.md`
#: section 1.3, which states its value register in absolute sRGB terms and is
#: therefore directly expressible here:
#:   * "Bone stays the brightest thing on the field. L 150-200 highs on the skull
#:     and ribs" -> the bone PLAQUE armour sits at the bottom of that band (150) so
#:     it never out-shouts the skull it is worn over, and the duller grey-bone
#:     pieces separate from it at 112;
#:   * "ONE dark step only: the iron/stone plate at L 55-75.  Do not add a second
#:     dark" -> `arm_blacked_iron` 65, and it is the only entry below 100;
#:   * "Vespera's faction desaturates one step further: linen at L 130-150" ->
#:     `arm_linen_pale` 140, against Viktor's dirtier grave-cloth at 100;
#:   * "Verdigris (approx. RGB 92 128 112) is the undead's only chroma and it
#:     appears on fittings, never on a garment" -> sRGB L 119.2 by that RGB.  The
#:     HUE is set once by `arm_undead_depth.py`; this pass only moves V, so
#:     re-running it converges instead of bleaching the accent out.
TARGET_L = {
    "arm_steel": 130.0,
    "arm_mail": 105.0,
    "arm_leather": 92.0,
    "arm_leather_dk": 74.0,
    "arm_cloth": 95.0,
    "arm_gold": 140.0,
    # undead.  `arm_bone` was 150 for one render and it was wrong: at 150 the
    # plaque armour out-shone EVERY bone cell on the undead atlas (skull cap
    # 122.4, leg 135.4, arm 108.3), so the grave-goods harness read brighter than
    # the man wearing it and section 1.3's "bone stays the brightest thing on the
    # field" was being satisfied by the ARMOUR instead of by the bone.  134 lands
    # it just inside the body's own brightest bone cell -- fresh grave-goods
    # against a weathered skull, which is also the tone-match law's own logic.
    "arm_bone": 134.0,
    "arm_bone_grey": 104.0,
    "arm_rust_shell": 65.0,
    "arm_blacked_iron": 65.0,
    "arm_rag": 100.0,
    "arm_linen_pale": 140.0,
    "arm_verdigris": 119.2,
    # --- THE UNDEAD RUST REGISTER (2026-08-24, Caleb: undead tiers are "more rag
    # tag rusty armor").  Research section 1.3 permits exactly ONE dark step, at
    # L 55-75, and forbids a second dark.  So the tier ladder is a walk DOWN that
    # single band and never out of it -- t1 71.5 mean, t2 65.0, t3 60.3 -- with
    # per-variant jitter inside the rung.  Every entry keeps `arm_rust_shell`'s
    # ochre hue (sRGB 128,78,46); only V moves, so the bone (104/134) stays the
    # brightest read and no second chroma enters the race.
    #   pale 73  the least-corroded piece on the ladder, scrounged at t1
    #   worn 70  t1c harness / t2b harness
    #   dark 60  t2c, the warden's one borrowed iron piece, AND the arrow shafts
    #   deep 56  t3c, the bottom of the permitted band
    "arm_rust_pale": 73.0,
    "arm_rust_worn": 70.0,
    "arm_rust_dark": 60.0,
    "arm_rust_deep": 56.0,
    # Vespera's older shroud.  Section 1.3 bands her linen at L 130-150 and the
    # shipped `arm_linen_pale` sits at 140; 132 is one step older, still inside.
    "arm_linen_dim": 132.0,
    # Arrow flights.  `arm_rag`'s value and hue exactly -- the arrows introduce NO
    # new colour to a fenced palette -- but its own datablock so it can be
    # double-sided without making every grave-cloth piece double-sided.
    "arm_fletch": 100.0,
    # --- LIZARDMEN (2026-08-24), research section 3.4.  The fen register is
    # "two values, high separation, both against olive": bitumen-black at
    # L 30-45 and bone/tooth at L 175-200, so the race reads BANDED at 44 px
    # rather than tinted.  Black is safe here only because a bone edge and the
    # pale belly are guaranteed light neighbours -- do not copy it to the horde.
    #
    # `arm_bone_tooth` EXISTS BECAUSE ONE KEY CANNOT SERVE TWO RACES.  The
    # library ships lizard bracers/circlet on `arm_bone`, which the undead block
    # above pins to 150 for a stated reason ("never out-shout the skull").  The
    # lizard's light step is a DIFFERENT register (tooth and jaw, 175-200) worn
    # over a mid-olive body, not over bone.  `arm_lizard_spearman.py` renames the
    # lizard blend's copy on import so both numbers can be right at once.
    "arm_fiber": 38.0,
    "arm_scale": 42.0,
    "arm_bone_tooth": 185.0,
    #: the t2 reed-bundle pavise, same bitumen register as the quilted jacket
    "wpn_reed_bitumen": 38.0,
    # --- the LIZARD LADDER's three additions (2026-08-24, `lizard_ladder.py`).
    # `arm_shell` is turtle CARAPACE -- keratin horn, not bone -- so it must never
    # out-shout the tooth trim at 185.  Parked at the bottom of the light band so
    # the race still reads as TWO values (bitumen ~40, bone 150-200) against a
    # mid-olive body, rather than as a grey ramp.
    "arm_shell": 150.0,
    # bog iron: the only forged metal the fen has, and the rank itself.  BELOW the
    # body benchmark of 89.1 on purpose -- SEC.3.4 makes the pale belly the outline's
    # bottom edge, so the cuirass has to be the dark mass sitting above it.  It is
    # not a second bitumen: 78 against 38 is a full stop of separation, and the
    # piece always carries a tooth hem, which is its guaranteed light neighbour.
    "arm_bog_iron": 78.0,
    # research SEC.3.4 gives this one as a COLOUR, not a value: "the lizard's accent
    # is OCHRE-RUST (approx. RGB 168 96 44)".  107.6 is that RGB's own sRGB
    # luminance, so toning to it PINS the research's colour instead of drifting off
    # it.  Sun-disc brow-band and shield boss ONLY -- it is how a player counts the
    # Sunscale in a formation.
    "arm_ochre_rust": 107.6,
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


# GUARDED so `TARGET_L`, `srgb_lum` and `solve_scale` can be IMPORTED.  Bare
# `main()` at module scope meant `import tone_armour_materials` opened a blend,
# re-toned it and saved it -- and raised `ValueError: '--' is not in list` first
# on any caller that had no `--` in argv.  A race build that wants these numbers
# must be able to read them without running the tool, or the numbers get copied
# into a second file and the two drift.
if __name__ == "__main__":
    main()
