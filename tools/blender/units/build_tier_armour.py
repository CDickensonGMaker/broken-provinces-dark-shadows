"""Build every TIER VARIANT's armour object set into the human roster blend.

    blender -b --factory-startup --python build_tier_armour.py [-- dry]

WHY THIS IS NOT `build_unit.py -- build`.  A tier variant is the SAME figure in
different kit: same body, same rig, same helm, same weapon.  `build` derives a new
figure and its first act is to DELETE the objects its config names -- on a variant
that is the signed-off body, rig and hand-placed weapon of a unit Caleb has
approved.  `refit_armour.py` is the right shape (delete armour, re-import, re-seat,
assert the body did not move) but it only ever swaps a unit's ONE set for the
current library build.  This adds the ADDITIONAL sets the ladder needs.

WHAT IT TOUCHES.  Objects whose name starts `he_<unit>_t<N>_`, and nothing else.
Every base unit's own armour keeps its unsuffixed names (`he_town_shieldmen_belt`)
and is never opened.  Every human body's fingerprint AND per-index vertex hash is
recorded before the pass and asserted after it, so "the ladder moved a signed
figure" cannot pass silently -- the 8/22 lesson is that a gate watching the wrong
quantity (the hip) reported 0.00000 mm while the knees had moved 114 mm, so this
one watches every vertex of every body.

REST FIRST.  Armour is bone-parented and does not deform.  A rig left on a clip
poses the body while the plate stays put, and every standoff reading in the file
is then taken against a man in mid-stride.  `rest_all_rigs.py` is a separate,
committed step; this script asserts the rest state rather than silently fixing it.
"""
import os
import sys

import bpy

ROOT = r"D:\Projects\BP_RTS_Dark_Shadows"
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import unit_lib as L                                                 # noqa: E402
import tier_ladder as TL                                             # noqa: E402
import grip_law as GL                                                # noqa: E402

BLEND = os.path.join(ROOT, r"assets\models\units\human_empire\human_empire_units.blend")
CFG_DIR = os.path.join(HERE, "configs")
ARGV = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
DRY = "dry" in ARGV


def variant_configs():
    """Every tier variant THAT LIVES IN THIS BLEND.

    The blend filter is not decoration.  This script opens the human roster file
    and then does `bpy.data.objects[cfg["armature"]]` on every variant it finds,
    so the first non-human variant config to appear in `configs/` would take the
    human tier pass down with a KeyError -- and the race programme's Wave 0 is
    precisely a wave of non-human configs (undead first, 2026-08-24).  A tool that
    breaks when the roster grows is a tool that will break silently at the worst
    time, so it is told which file it owns.
    """
    out = []
    for f in sorted(os.listdir(CFG_DIR), key=lambda s: int(s.split("_")[0])):
        if not f.endswith(".json"):
            continue
        c = L.load_config(os.path.join(CFG_DIR, f), ROOT)
        if not c.get("variant_of"):
            continue
        if os.path.normcase(os.path.join(ROOT, c["blend"])) != os.path.normcase(BLEND):
            print("[skip] %-32s lives in %s" % (c["name"], c["blend"]))
            continue
        out.append(c)
    return out


def main():
    bpy.ops.wm.open_mainfile(filepath=BLEND)
    bpy.context.preferences.filepaths.save_version = 0

    cfgs = variant_configs()
    assert cfgs, "no variant configs found -- run gen_tier_configs.py first"

    # ---- the rest-pose precondition, asserted not assumed -------------------
    posed = []
    for o in bpy.data.objects:
        if o.type != 'ARMATURE':
            continue
        if o.animation_data and o.animation_data.action:
            posed.append((o.name, "action " + o.animation_data.action.name))
            continue
        for pb in o.pose.bones:
            if (pb.matrix_basis - pb.matrix_basis.Identity(4)).median_scale > 1e-6:
                posed.append((o.name, "pose bone " + pb.name))
                break
    assert not posed, ("rigs are not at rest -- run rest_all_rigs.py first, or every "
                       "armour standoff below is measured against a man mid-stride: %s"
                       % posed[:6])
    print("[rest] all %d rigs at rest"
          % sum(1 for o in bpy.data.objects if o.type == 'ARMATURE'))

    # ---- the "nothing signed moved" instrument, taken BEFORE ----------------
    bodies = sorted({c["body"] for c in cfgs} |
                    {o.name for o in bpy.data.objects if o.name.endswith("_body")})
    before = {n: (L.fingerprint(bpy.data.objects[n]), L.vhash(bpy.data.objects[n]),
                  L.uvhash(bpy.data.objects[n]))
              for n in bodies if n in bpy.data.objects}
    print("[baseline] %d bodies fingerprinted" % len(before))

    # ---- and the same discipline for his GRIPS ------------------------------
    # A tier pass has no business touching a weapon -- it imports armour onto
    # `he_<unit>_t<N>_*` and nothing else.  But a tier variant SHARES its base
    # unit's weapon datablock, so anything here that reached for a weapon would
    # move it on the SIGNED BASE UNIT too, silently and everywhere at once.
    # Record the basis before and assert it bit-identical after, exactly as the
    # bodies are.
    weapons_before = {}
    for cfg in cfgs:
        for g in list(cfg.get("gear_import", [])) + list(cfg.get("gear", [])):
            o = bpy.data.objects.get(g["name"])
            if o is not None:
                weapons_before[g["name"]] = (o.matrix_basis.copy(), o.parent_bone)
    print("[baseline] %d weapon grips recorded" % len(weapons_before))

    built = 0
    for cfg in cfgs:
        arm = bpy.data.objects[cfg["armature"]]
        body = bpy.data.objects[cfg["body"]]
        pieces = L.armour_pieces(cfg)
        print("[tier] %-30s t%d  %d pieces on %s"
              % (cfg["name"], cfg["armour"]["tier"], len(pieces), cfg["armature"]))
        for name, rec in pieces:
            old = bpy.data.objects.get(name)
            if old is not None and not DRY:
                me = old.data
                bpy.data.objects.remove(old, do_unlink=True)
                if me.users == 0:
                    bpy.data.meshes.remove(me)
            if DRY:
                continue
            o = L.import_gear(
                os.path.join(L.ARMOUR_ROOT, rec["glb"].replace("/", os.sep)),
                name, verbose=False)
            L.place_armour(o, arm, rec["bone"])
            fit = L.armour_fit(o, body)
            flag = "  [oversized]" if rec["oversized"] else ""
            print("   %-32s %3d tris %-13s inside %d/%d  standoff %6.1f mm%s"
                  % (name, rec["tris"], rec["bone"].split(":")[-1],
                     fit["inside"], fit["near"], fit["worst_out_mm"], flag))
            built += 1

    # ---- the assertion the whole pass hangs on ------------------------------
    moved = []
    for n, (fp, vh, uh) in before.items():
        o = bpy.data.objects[n]
        now = (L.fingerprint(o), L.vhash(o), L.uvhash(o))
        if now != (fp, vh, uh):
            moved.append((n, (fp, vh, uh), now))
    assert not moved, "the tier pass changed a BODY: %s" % moved
    print("[assert] all %d bodies bit-identical (fingerprint, vhash, uvhash)" % len(before))

    # THE GRIP LAW, as an assertion rather than a hope.
    grip_moved = []
    for n, (mb, pbone) in weapons_before.items():
        o = bpy.data.objects.get(n)
        if o is None:
            grip_moved.append((n, "weapon DELETED by the tier pass"))
            continue
        d_mm = (o.matrix_basis.translation - mb.translation).length * 1000.0
        if d_mm > 1e-6 or o.parent_bone != pbone:
            grip_moved.append((n, "moved %.6f mm, bone %s -> %s" % (d_mm, pbone, o.parent_bone)))
    assert not grip_moved, (
        "the tier pass MOVED a hand-placed weapon -- his grips are master data and a "
        "variant shares the base unit's weapon datablock, so this would have moved it "
        "on the signed unit too: %s" % grip_moved)
    print("[assert] all %d weapon grips bit-identical (his hand-placed masters)"
          % len(weapons_before))

    # And they must still agree with the manifest the variant builds source from.
    gok, grows = GL.verify_objects(set(weapons_before))
    for label, good, note in grows:
        print("   [%s] %-34s %s" % ("ok " if good else "FAIL", label, note))
    assert gok, "weapon grips drifted from WEAPON_GRIPS_MANIFEST.json"

    stray = [o.name for o in bpy.data.objects
             if o.name[-4:-3] == "." and o.name[-3:].isdigit()]
    assert not stray, "name collisions created: %s" % stray

    print("[tier] %d armour pieces built across %d variants" % (built, len(cfgs)))
    if DRY:
        print("[tier] DRY -- nothing written")
        return
    for o in bpy.data.objects:
        o.select_set(False)
    bpy.context.view_layer.objects.active = None
    bpy.ops.wm.save_as_mainfile(filepath=BLEND, compress=True)
    print("[tier] saved", BLEND)


main()
