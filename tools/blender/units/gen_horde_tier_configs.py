"""Write one config per HORDE ladder configuration, derived from the signed base.

    python gen_horde_tier_configs.py [--check]

Plain CPython -- no Blender.  Same shape as `gen_tier_configs.py` (the human
ladder), with three horde-specific differences, each with its reason:

  * `tone_rung`      a / b / c.  Variant `a` wears the canonical tone, `b` one
                     rung dark, `c` one rung bright.  It is recorded so a reader
                     can see WHY two variants differ without diffing piece lists.
  * `armour_tone`    carries the WHOLE blend's table, not just this variant's
                     materials, because both tone gates (`arm_horde.py` and
                     `verify_horde_units.py`) iterate `bpy.data.materials` and are
                     therefore blend-wide.  A config that listed only its own
                     materials would make every OTHER unit in the blend fail on a
                     material the ladder introduced.
  * `helm_rebuild`   any head piece on a horde figure is a duplicate-and-edit, not
                     a plain library import, so `unit_lib.run_gates` has to read
                     the tri count from the config instead of the manifest.

`grip`, `grip_shoulder`, `skin`, `uv_retarget`, `anim`, `derive_from` and
`hashes` are all REMOVED -- a variant is not a new figure.  `variant_of` is also
the build guard: `build_unit.py -- build` refuses a config that carries it.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import horde_tier_ladder as HL                                       # noqa: E402

CFG_DIR = os.path.join(HERE, "configs")
ARMOR_ROOT = r"D:\Projects\Asset COllector\armor"
CHECK = "--check" in sys.argv

#: copied straight through from the signed base config so the two cannot drift.
CARRY = ("blend", "body", "armature", "material", "sheet", "cell_table", "bones",
         "armature_scale", "xspan_preserved", "skeletal_torso", "luminance_ref",
         "exports_glb", "x_offset", "gear_import", "gear", "weapons",
         "extra_meshes", "ships_on")

#: the first free config number.  1..38 are the shipped roster.
FIRST = 40


def manifest():
    with open(os.path.join(ARMOR_ROOT, "manifest.json")) as f:
        return {r["object"]: r for r in json.load(f)["pieces"]}


def main():
    man = manifest()
    ok, rows = HL.check_grammar(man)
    assert ok, "ladder grammar FAILS -- refusing to write configs:\n" + "\n".join(
        "  %s %s" % (l, n) for g, l, n in rows if not g)
    print("[grammar] PASS (%d rows)" % len(rows))

    n = FIRST
    written = []
    for race in ("orc", "goblin"):
        u = HL.UNIT[race]
        with open(os.path.join(CFG_DIR, u["base_cfg"])) as f:
            src = json.load(f)
        table = HL.all_tone_targets(race)
        for rung, var, pieces in HL.variants(race):
            if HL.is_shipped(race, rung, var):
                print("[skip] %-22s is the SIGNED base unit -- never regenerated"
                      % HL.cfg_name(race, rung, var))
                continue
            prefix = HL.obj_prefix(race, rung, var)
            cfg = {"name": HL.cfg_name(race, rung, var), "variant_of": u["unit"],
                   "tone_rung": var}
            for k in CARRY:
                if k in src:
                    cfg[k] = src[k]
            cfg["armour"] = {"race": race, "tier": rung, "prefix": prefix,
                             "pieces": list(pieces)}
            head = [p for p in pieces if man["%s_%s" % (race, p)]["bone"]
                    == "mixamorig:Head"]
            if head:
                piece = man["%s_%s" % (race, head[0])]["piece"]
                shared = u["helm_share"].get(piece)
                cfg["armour_head_fit"] = {piece: "prebuilt"}
                cfg["helm_rebuild"] = {
                    "tool": ("tools/blender/units/build_horde_tiers.py -- the tier "
                             "ladder.  A horde head piece is NEVER a plain library "
                             "import: it is either a linked copy of the SIGNED helm "
                             "(mesh datablock shared, so it cannot drift from his) or "
                             "a sibling built by the approved helm's own recipe in "
                             "build_horde_tier_helms.py.  ORDER MATTERS -- arm_horde.py "
                             "and build_unit.py re-import the library piece and would "
                             "overwrite it."),
                    "objects": ["%s_%s" % (prefix, piece)],
                    "source": ("linked copy of %s (Caleb's signed helm, 8/24)" % shared
                               if shared else
                               "derived sibling of %s -- approved recipe, lapped left "
                               "plate omitted (research sec 2.3: t2's head is "
                               "featureless, the plate is a t3 arrival)"
                               % u["helm_share"].get("crude_cap", "the approved helm")),
                    "measured": {"tris": None},   # written by the builder
                }
            cfg["armour_tone"] = dict(table)
            cfg["armour_tone"]["rung_note"] = (
                "TONE RUNG %r.  One multiplicative factor (%.3f) on every jitterable "
                "sRGB-L target, so every measured ratio survives by construction -- "
                "including the 0.735 crude:pitted ratio Caleb's L 95 ruling preserved. "
                "Hue and saturation never move (one scalar on the LINEAR colour). "
                "arm_bright_iron and arm_linen_white are NOT jittered: they are the RIM "
                "values that carry the race's light end. THE WHOLE BLEND'S TABLE IS "
                "CARRIED HERE because both tone gates iterate bpy.data.materials."
                % (var, HL.TONE_RUNG[var]))
            cfg["notes"] = (
                "HORDE EQUIPMENT RUNG t%d (%s), intra-regiment look variant %r of "
                "%s.  Same body, rig, weapon and helm datablock as the signed unit -- "
                "only the armour object set and its tone rung differ.  Caleb 8/24: "
                "'every unit type gets 2-3 variants so its not visually too boring'. "
                "Grammar: %s.  Built by build_horde_tiers.py; NEVER by "
                "build_unit.py -- build, whose first act is to delete the objects a "
                "config names, which here is a signed body."
                % (rung, HL.RUNG_NAME[race][rung], var, u["unit"],
                   "orcs never wear a matched pair" if race == "orc"
                   else "goblins never wear an odd piece"))
            out = os.path.join(CFG_DIR, "%d_%s.json" % (n, cfg["name"]))
            n += 1
            written.append((os.path.basename(out), cfg["name"], prefix, len(pieces)))
            if not CHECK:
                with open(out, "w") as f:
                    json.dump(cfg, f, indent=1)
    for f, name, prefix, np in written:
        print("%-40s %-26s %-22s %d pieces" % (f, name, prefix, np))
    print("%d variant configs %s" % (len(written), "checked" if CHECK else "written"))

    # ---- the SIGNED base configs need the ladder's tone table -------------- #
    # NOT cosmetic.  `arm_horde.py` asserts that every `arm_*` material IN THE
    # BLEND has a target and refuses to run otherwise, and `verify_horde_units.py`
    # asserts `set(targets) == set(materials in the blend)`.  Both are blend-wide.
    # The ladder introduces `arm_pitted_iron` to the orc blend (his t4/t5 tassets
    # and warboss pauldrons are pitted) and six tone-rung siblings to each blend,
    # so without this the SIGNED units fail on materials they do not wear.
    for race in ("orc", "goblin"):
        u = HL.UNIT[race]
        p = os.path.join(CFG_DIR, u["base_cfg"])
        with open(p) as f:
            cfg = json.load(f)
        tone = cfg.setdefault("armour_tone", {})
        added = []
        for k, v in sorted(HL.all_tone_targets(race).items()):
            if tone.get(k) != v:
                added.append("%s %s->%s" % (k, tone.get(k), v))
            tone[k] = v
        tone["ladder_note_2026_08_24"] = (
            "THE TONE TABLE IS NOW THE WHOLE BLEND'S, not just this man's, and that is "
            "forced rather than chosen: both tone gates iterate bpy.data.materials, so "
            "a material the equipment ladder puts in this file must have a target here "
            "or arming THIS unit fails on a piece he does not wear. Added by "
            "tools/blender/units/gen_horde_tier_configs.py. "
            "SUPERSEDES the note above that says arm_pitted_iron 'must not be listed' -- "
            "that was true of a blend holding one orc in five pieces; the t4 tasset and "
            "the t5 warboss pauldrons are pitted iron and they are in this file now. It "
            "still holds the measured 0.735 crude:pitted ratio (69.9 / 95.0 = 0.7358). "
            "The _d / _b siblings are the INTRA-REGIMENT TONE RUNGS (Caleb 8/24, "
            "'2-3 variants so its not visually too boring'): one factor %.3f / %.3f on "
            "the luminance target, hue and saturation untouched, so every ratio in this "
            "table survives on every rung."
            % (HL.TONE_RUNG["b"], HL.TONE_RUNG["c"]))
        print("[base] %-18s tone targets: %d (%s)"
              % (u["base_cfg"], len(HL.all_tone_targets(race)),
                 ", ".join(added) if added else "already current"))
        if not CHECK:
            with open(p, "w") as f:
                json.dump(cfg, f, indent=1)


main()
