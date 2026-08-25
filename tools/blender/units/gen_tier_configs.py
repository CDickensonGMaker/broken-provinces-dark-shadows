"""Write one config per NEW tier configuration, derived from its base unit's own.

    python gen_tier_configs.py [--check]

Plain CPython -- no Blender.  A variant config is the base config with:

  * `variant_of`  the base config's `name` (this is also the BUILD GUARD:
                  `build_unit.py -- build` refuses a config that carries it,
                  because `build`'s first act is to delete the objects a config
                  names and a variant names a body Caleb has signed off);
  * `armour`      the ladder's piece set for this tier, under a tier-suffixed
                  object prefix (`he_town_shieldmen_t4_*`), so the base unit's
                  own signed armour objects are never touched or renamed;
  * `skin`, `garment_cell`, `uv_retarget`, `grip*`, `anim`, `derive_from`
                  REMOVED -- a variant is not a new figure and must not appear to
                  the sheet composer as one.

Everything else (blend, body, armature, material, sheet, helm, gear, x_offset,
luminance_ref) is copied VERBATIM from the base so the two cannot drift.  The
helm and weapon objects are SHARED with the base unit: the variant names them so
`run_gates` checks them and the renderers include them, and nothing builds them
twice.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import tier_ladder as TL                                             # noqa: E402

CFG_DIR = os.path.join(HERE, "configs")
CHECK = "--check" in sys.argv

#: keys copied straight through from the base config
CARRY = ("blend", "body", "armature", "material", "sheet", "cell_table", "bones",
         "armature_scale", "xspan_preserved", "skeletal_torso", "luminance_ref",
         "exports_glb", "x_offset", "gear_import", "gear", "weapons", "extra_meshes")

#: the first free config number.  Existing roster is 1..19.
FIRST = 20


def base_configs():
    out = {}
    for f in os.listdir(CFG_DIR):
        if f.endswith(".json"):
            c = json.load(open(os.path.join(CFG_DIR, f)))
            out[c["name"]] = (f, c)
    return out


def main():
    bases = base_configs()
    n = FIRST
    written = []
    for unit, tier, prefix in TL.variants():
        srcf, src = bases[unit]
        cfg = {"name": "%s_t%d" % (unit, tier), "variant_of": unit}
        for k in CARRY:
            if k in src:
                cfg[k] = src[k]
        if src.get("helm"):
            h = src["helm"]
            # name + bone ONLY.  The helm OBJECT is the base unit's and is shared;
            # carrying the `ops`/`fit` block would look like a build recipe and
            # invite something to rebuild a helm that already exists (and the
            # 8/19 trap is that bone-parenting silently wipes a helm's scale).
            cfg["helm"] = {"name": h["name"], "bone": h.get("bone", "mixamorig:Head"),
                           "shared_with": unit}
        cfg["armour"] = {"race": "human", "tier": tier, "prefix": prefix,
                         "pieces": list(TL.PIECES[tier])}
        row = [r for r in TL.LADDER if r[0] == unit][0]
        cfg["notes"] = ("EQUIPMENT TIER %d of %s (%s bloc, born t%d, caps t%d).  "
                        "Same body, rig, helm and weapon as the base unit -- only the "
                        "armour object set differs, which is exactly what the model "
                        "layer swaps on `equipment_tier`.  Built by "
                        "build_tier_armour.py; NEVER by build_unit.py -- build."
                        % (tier, unit, row[1], row[2], row[3]))
        out = os.path.join(CFG_DIR, "%d_%s_t%d.json" % (n, unit, tier))
        n += 1
        written.append((os.path.basename(out), cfg["name"], prefix))
        if not CHECK:
            with open(out, "w") as f:
                json.dump(cfg, f, indent=1)
    for f, name, prefix in written:
        print("%-42s %-30s %s" % (f, name, prefix))
    print("%d variant configs %s" % (len(written), "checked" if CHECK else "written"))


main()
