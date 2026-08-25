"""Apply a horde config's `armour_tone` targets to its blend.  Dry by default.

    blender -b --factory-startup --python apply_horde_tone.py -- <config.json> [--apply]

WHY THIS EXISTS SEPARATELY FROM arm_horde.py
--------------------------------------------
`arm_horde.py` owns the whole arming pass -- gear import from the armory, grip
transfer, armour placement, head fits -- and its tone block is the last stage of
that.  Retoning is a ONE-NUMBER change and re-running the whole arming pass to
deliver it puts the choppa import, the grip solve and ten armour placements back
in the blast radius of an edit that touches nothing but a base colour.  So the
tone stage is lifted out here, verbatim: same absolute targets read from the same
place in the same config, same linear-scalar solve, same assertions.  Running
either tool converges to the same numbers, which is the point of the targets
being ABSOLUTE rather than multipliers.

`tone_armour_materials.py` still cannot do this job.  Its `TARGET_L` covers six
`arm_*` materials and not one is a horde material, so pointed at a horde blend it
trips its own `assert rows`.  That is recorded in blender_notes.md and is why the
horde's numbers live in the configs as per-unit data.

ONE SCALAR ON THE LINEAR COLOUR.  It moves V and leaves H and S alone.  A
per-channel exponent bleached a whole roster once and only the render caught it.
`diffuse_color` is written to match because Workbench TEXTURE shading reads the
VIEWPORT colour for an untextured slot and would otherwise keep showing the old
value in every review render while the node tree said otherwise.
"""
import json
import os
import sys

import bpy

COEF = (0.2126, 0.7152, 0.0722)
ROOT = r"D:\Projects\BP_RTS_Dark_Shadows"


def to_srgb(x):
    return x * 12.92 if x <= 0.0031308 else 1.055 * max(x, 0.0) ** (1 / 2.4) - 0.055


def srgb_lum(rgb):
    return sum(c * to_srgb(v) for c, v in zip(COEF, rgb)) * 255.0


def solve_scale(rgb, target):
    """sRGB luminance is monotone in a linear scalar, so bisect rather than invert."""
    lo, hi = 1e-4, 60.0
    for _ in range(90):
        mid = (lo + hi) / 2
        if srgb_lum([c * mid for c in rgb]) < target:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    cfg_path = argv[0]
    apply = "--apply" in argv
    if not os.path.isabs(cfg_path):
        cfg_path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "configs", cfg_path)
    cfg = json.load(open(cfg_path, encoding="utf-8"))
    blend = os.path.join(ROOT, cfg["blend"].replace("/", os.sep))
    bpy.ops.wm.open_mainfile(filepath=blend)

    tone = {k: v for k, v in (cfg.get("armour_tone") or {}).items()
            if isinstance(v, (int, float))}
    assert tone, f"{cfg['name']}: no numeric `armour_tone` targets in the config"

    assert cfg["body"] in bpy.data.objects, (
        f"{cfg['body']} is not in {blend} -- wrong config for this file")
    print(f"{cfg['name']}  ->  {os.path.basename(blend)}")
    print(f"  body luminance reference for this figure: the config records "
          f"{cfg.get('luminance_ref')}")

    seen, rows = set(), []
    for m in sorted(bpy.data.materials, key=lambda m: m.name):
        if not m.name.startswith("arm_"):
            continue
        assert m.name in tone, (
            f"{m.name} is in this blend and has NO tone target -- an untoned "
            f"library material reads as a white slab (arm_steel shipped at "
            f"L 194.5 against a body benchmark of 89.1)")
        seen.add(m.name)
        bsdf = next((n for n in m.node_tree.nodes
                     if n.type == 'BSDF_PRINCIPLED'), None)
        assert bsdf, f"{m.name} has no Principled node"
        inp = bsdf.inputs["Base Color"]
        assert not inp.is_linked, (
            f"{m.name}: Base Color is LINKED, so `default_value` is inert and "
            f"setting it changes nothing (global ledger, 2026-08-14 lesson 8)")
        rgb = list(inp.default_value[:3])
        before = srgb_lum(rgb)
        k = solve_scale(rgb, tone[m.name])
        new = [min(1.0, c * k) for c in rgb]
        after = srgb_lum(new)
        pieces = sorted(o.name for o in bpy.data.objects
                        if o.type == 'MESH' and m.name in
                        [s.material.name for s in o.material_slots if s.material])
        if apply:
            inp.default_value = (*new, 1.0)
            m.diffuse_color = (*new, 1.0)
        rows.append((m.name, before, after, tone[m.name], k, rgb, new, pieces))

    print(f"\n  {'material':18s} {'L before':>9s} {'L after':>8s} {'target':>7s} "
          f"{'scale':>7s}   linear before -> after")
    for n, b, a, t, k, r0, r1, pieces in rows:
        print(f"  {n:18s} {b:9.1f} {a:8.1f} {t:7.1f} {k:7.3f}   "
              f"{tuple(round(c,4) for c in r0)} -> {tuple(round(c,4) for c in r1)}")
        print(f"    on {len(pieces)}: {pieces}")
    missing = set(tone) - seen
    if missing:
        print(f"  [note] target with no material in this blend: {sorted(missing)}")
    for n, b, a, t, k, r0, r1, p in rows:
        assert abs(a - t) < 0.6, f"{n} landed at {a:.1f}, wanted {t}"

    if not apply:
        print("\n[dry] nothing written.  Re-run with --apply.")
        return
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_mainfile(filepath=bpy.data.filepath, compress=True)
    b1 = bpy.data.filepath + "1"
    if os.path.exists(b1):
        os.remove(b1)
    print(f"\n  [saved] {bpy.data.filepath}")


main()
