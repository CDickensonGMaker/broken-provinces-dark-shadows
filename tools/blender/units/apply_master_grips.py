"""Put every weapon in the human roster onto the placement CALEB'S HAND made,
and emit the MASTER GRIPS MANIFEST that every future build must source from.

    blender -b --factory-startup --python apply_master_grips.py -- [--apply] [--probe]

CALEB'S RULING 2026-08-24 (verbatim)
------------------------------------
    "you need to put the weapons exactly as they are for the fist level people
     into the their teird verions... otherwise whats the point of all that work
     i did... and all the other variants copy these same positions too."

WHAT THE AUDIT FOUND (`audit_grips.py`)
---------------------------------------
1. **The variant half of the ruling was already structurally satisfied.**  A tier
   variant config NAMES THE BASE UNIT'S WEAPON OBJECT, so there is exactly one
   `he_town_shieldmen_sword` datablock in the file and t2/t3/t4 cannot disagree
   about where it sits.  15 variant rows inherit by identity.  Asserted here, not
   assumed.
2. **Underneath it, seven weapons on SIGNED units were sitting at the BUILDER'S
   `gear_import` placement** -- the generic "stand the weapon vertically through
   the hand" transform from `unit_lib.place_gear`.  Every one measured an
   identical 13.76 mm from the right-hand midpoint, and that uniformity across
   five different units is the tell: a man's hand does not place five swords to
   within 0.00 mm of each other.  Renders confirmed it -- the tool's hold is a
   blade standing straight up through the fist; his holds are angled carries.
   `apply_grip_state.py` caused it: asked for the resting carry it applies
   `grip_shoulder` where one is stored and, where none is, prints a line and
   LEAVES THE OBJECT ALONE -- which on a freshly built object is the crude
   `place_gear` transform.  A silent fall-through onto tooling output is exactly
   what his ruling forbids.

THE HOLD PREFERENCE, and why there is no third branch
-----------------------------------------------------
  `grip_shoulder` if the unit stores one, else `grip`.
A shoulder hold exists only for weapons CARRIED at rest (poles, bows, the
matchlock, the lance).  A sword stores none because a sword is held in the hand,
so falling through to `grip` is not a compromise -- it is the only hold his hand
ever made for that object.  **A weapon with neither recorded is a HARD FAILURE**,
never a fall-back to `gear_import`.

THE FLOATING-WEAPON LAW (his, 2026-08-24) and how it is applied
---------------------------------------------------------------
Gate = `BVHTree.find_nearest` SURFACE distance from the hand bone's MIDPOINT.
Never nearest-vertex (2.15 mm of pure artefact on a 148-vert PSX prop), never
point-to-axis (meaningless on a 0.99 m blade whose axis runs through the man).
*"A weapon keeps its ANGLES; translation-only snap to the fist."*  So a hold that
floats is moved by a PURE WORLD TRANSLATION toward the fist until its surface
sits in the register -- and the pass asserts the rotation delta is 0.000 deg, so
"angles untouched" is measured, not claimed.

Only IN-HAND holds are gated.  A shouldered carry is NOT (his 8/19 ruling: gating
a shouldered pole on grip distance measures the wrong thing, and the gate was
wrong, not his placement).

INHERITANCE IS BYTE-COPY, and it happens AFTER the snap
-------------------------------------------------------
`human_lord_warden` and `human_hired_captain` were built today by tooling.  They
take `human_provincial_swords`' FINAL basis -- same armory GLB, same 41-bone rig,
so the raw `matrix_basis` transfers exactly -- copied after that unit's own snap,
so the roster carries ONE arming-sword hold and not three that drifted.
"""
import json
import math
import os
import sys
import time

import bpy
from mathutils import Matrix, Quaternion, Vector
from mathutils.bvhtree import BVHTree

ROOT = r"D:\Projects\BP_RTS_Dark_Shadows"
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import unit_lib as L                                                 # noqa: E402

BLEND = os.path.join(ROOT, r"assets\models\units\human_empire\human_empire_units.blend")
CFG_DIR = os.path.join(HERE, "configs")
MANIFEST = os.path.join(ROOT, r"production\WEAPON_GRIPS_MANIFEST.json")
ARGV = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
APPLY = "--apply" in ARGV

HAND_BONES = ("mixamorig:RightHand", "mixamorig:LeftHand")
#: his own tolerance, from `arm_undead_skeleton.py`
FIST_TOL_MM = 25.0
#: middle of the signed register (his swordsman hold 9.02, the undead 9.02,
#: his town-shieldmen shield 16.66) -- what a floater is snapped to.
FIST_TARGET_MM = 12.0

#: units built by TOOLING today, and the signed unit whose hold they inherit
#: VERBATIM.  Same armory GLB + same 41-bone rig = the raw basis transfers.
INHERIT = {
    "he_lord_warden_sword":   ("he_provincial_swords_sword", "human_provincial_swords"),
    "he_hired_captain_sword": ("he_provincial_swords_sword", "human_provincial_swords"),
}


def surface_to_fist(obj, arm, bone):
    dg = bpy.context.evaluated_depsgraph_get()
    ev = obj.evaluated_get(dg)
    me = ev.to_mesh()
    mw = ev.matrix_world
    tree = BVHTree.FromPolygons([mw @ v.co for v in me.vertices],
                                [list(p.vertices) for p in me.polygons],
                                all_triangles=False)
    ev.to_mesh_clear()
    pb = arm.pose.bones[bone]
    mid = (arm.matrix_world @ pb.head + arm.matrix_world @ pb.tail) * 0.5
    hit, nrm, idx, dist = tree.find_nearest(mid)
    return dist * 1000.0, mid, hit


def quat_delta_deg(a, b):
    """Angle between two rotations, in degrees -- by the CHORD, not by acos(dot).

    Two traps in one function:
      * q and -q are the SAME rotation, so a raw component compare reports 180
        deg on an identical grip;
      * `2*acos(dot)` is ill-conditioned near identity.  `matrix_basis` is float32
        storage, so reading the SAME unchanged matrix twice gives dot = 1 - 6e-8
        and acos turns that into **0.056 deg of pure noise** -- which is exactly
        what the first version of this pass reported, and it fired a
        translation-only assertion on a weapon that had not been touched.
    The chord form `2*asin(|a - s*b| / 2)` stays conditioned all the way to 0."""
    s = -1.0 if a.dot(b) < 0 else 1.0
    chord = (a - b * s).magnitude
    return math.degrees(2.0 * math.asin(min(1.0, chord * 0.5)))


def load_configs():
    cfgs, order = {}, []
    for f in sorted(os.listdir(CFG_DIR), key=lambda s: int(s.split("_")[0])):
        if f.endswith(".json"):
            c = json.load(open(os.path.join(CFG_DIR, f)))
            c["_file"] = f
            cfgs[c["name"]] = c
            order.append(c["name"])
    return cfgs, order


def resolve_hold(cfg, cfgs, obj_name):
    """(key, hold, owner_unit).  grip_shoulder, then grip.  None means FAIL."""
    owner_name = cfg.get("variant_of") or cfg["name"]
    owner = cfgs.get(owner_name, cfg)
    for key in ("grip_shoulder", "grip"):
        h = (owner.get(key) or {}).get(obj_name)
        if h is not None:
            return key, h, owner_name
        h = (cfg.get(key) or {}).get(obj_name)
        if h is not None:
            return key, h, cfg["name"]
    return None, None, owner_name


def set_basis(o, bone, loc, quat):
    """`matrix_basis` is NOT stored -- it is recomposed from `location`,
    `rotation_*` and `scale`.  On the default `XYZ` Euler mode the assignment
    round-trips through three Euler angles and comes back **0.056 deg different**,
    which is precisely the residue `audit_grips.py` measured on every object
    `apply_grip_state.py` had touched: 0.00 mm / 0.06 deg off a hold it had just
    written.  Tiny, but it means "verbatim" was never verbatim, and it compounds
    every time a grip is re-applied.  Quaternion mode decomposes a T@R matrix
    exactly, so the stored number and the live object agree bit for bit."""
    o.parent_bone = bone
    o.rotation_mode = 'QUATERNION'
    o.matrix_basis = (Matrix.Translation(Vector(loc))
                      @ Quaternion(quat).to_matrix().to_4x4())


def snap_to_fist(o, arm, target_mm, tol_mm):
    """PURE WORLD TRANSLATION toward the fist.  Returns (mm_moved, iterations).

    Assigning `matrix_world` on a bone-parented object makes Blender re-derive
    `matrix_basis` against the current parent frame, so prepending a translation
    to the world matrix is an exact translation-only edit of the basis -- the
    rotation block is carried through untouched, and the caller asserts it."""
    moved = Vector((0, 0, 0))
    for i in range(8):
        d, mid, hit = surface_to_fist(o, arm, o.parent_bone)
        if d <= tol_mm:
            break
        step = (mid - hit)
        if step.length < 1e-9:
            break
        t = step.normalized() * ((d - target_mm) / 1000.0)
        o.matrix_world = Matrix.Translation(t) @ o.matrix_world
        bpy.context.view_layer.update()
        moved += t
    return moved.length * 1000.0, i + 1


def main():
    bpy.ops.wm.open_mainfile(filepath=BLEND)
    bpy.context.preferences.filepaths.save_version = 0
    cfgs, order = load_configs()

    bodies = {o.name: (L.fingerprint(o), L.vhash(o), L.uvhash(o))
              for o in bpy.data.objects if o.name.endswith("_body")}
    print("[baseline] %d bodies fingerprinted" % len(bodies))

    # ---- the rest-pose precondition ----------------------------------------
    # A hand-parented weapon's fist distance is pose-INDEPENDENT (bone and prop
    # move together, proven on the skeleton at 9.0 mm across four clips), so this
    # is not required for correctness -- but a posed rig would make the render
    # that follows unreadable, so it is stated.
    posed = [o.name for o in bpy.data.objects if o.type == 'ARMATURE'
             and o.animation_data and o.animation_data.action]
    print("[rest] %d rigs carry an action" % len(posed))

    # ---- structural half of the ruling: variants share the base's OBJECT -----
    shared = {}
    for name in order:
        for g in list(cfgs[name].get("gear_import", [])) + list(cfgs[name].get("gear", [])):
            shared.setdefault(g["name"], []).append(name)
    bad = [(o, h) for o, h in shared.items()
           if len({cfgs[x].get("variant_of") or x for x in h}) != 1]
    assert not bad, "weapon objects shared across unrelated units: %s" % bad
    n_inh = sum(len(v) - 1 for v in shared.values() if len(v) > 1)
    print("[inherit] %d variant rows inherit a base unit's weapon object BY IDENTITY "
          "(one datablock, one basis -- cannot drift)" % n_inh)

    # ---- pass 1: his hold onto every object, floaters snapped ---------------
    rows, done, missing = [], {}, []
    for name in order:
        cfg = cfgs[name]
        arm = bpy.data.objects.get(cfg.get("armature", ""))
        for g in list(cfg.get("gear_import", [])) + list(cfg.get("gear", [])):
            o = bpy.data.objects.get(g["name"])
            if o is None or arm is None or g["name"] in done:
                continue
            if g["name"] in INHERIT:
                continue                       # pass 2 -- must copy the FINAL basis
            key, hold, owner = resolve_hold(cfg, cfgs, g["name"])
            if hold is None:
                missing.append((name, g["name"]))
                continue
            b0 = o.matrix_basis.copy()
            f0, _, _ = surface_to_fist(o, arm, o.parent_bone)
            set_basis(o, hold["bone"], hold["loc"], hold["quat"])
            bpy.context.view_layer.update()
            q_his = o.matrix_basis.to_quaternion()
            f1, _, _ = surface_to_fist(o, arm, o.parent_bone)

            in_hand = (o.parent_bone in HAND_BONES) and key == "grip"
            snap_mm, iters = 0.0, 0
            if in_hand and f1 > FIST_TOL_MM:
                snap_mm, iters = snap_to_fist(o, arm, FIST_TARGET_MM, FIST_TOL_MM)
            f2, _, _ = surface_to_fist(o, arm, o.parent_bone)
            d_ang = quat_delta_deg(q_his, o.matrix_basis.to_quaternion())
            assert d_ang < 0.01, ("snap rotated %s by %.6f deg -- the law is "
                                  "translation-only" % (g["name"], d_ang))
            done[g["name"]] = True
            rows.append(dict(
                unit=owner, weapon=g["name"], hold=key, bone=o.parent_bone,
                in_hand=in_hand, carried=(key == "grip_shoulder"),
                fist_before=round(f0, 2), fist_his=round(f1, 2), fist_after=round(f2, 2),
                snap_mm=round(snap_mm, 2), snap_iters=iters,
                from_builder_mm=round((b0.translation - o.matrix_basis.translation).length * 1000, 2),
                from_builder_deg=round(quat_delta_deg(b0.to_quaternion(),
                                                      o.matrix_basis.to_quaternion()), 2),
                loc=[round(v, 6) for v in o.matrix_basis.translation],
                quat=[round(v, 6) for v in o.matrix_basis.to_quaternion()],
                holders=sorted(shared[g["name"]]),
                provenance=("his hand -- %s (%s)" % (owner, key))
                           + ("  + %.1f mm translation-only fist snap" % snap_mm
                              if snap_mm else "")))

    assert not missing, ("no hold recorded by his hand for: %s -- a weapon MUST NOT "
                         "fall back to the builder's gear_import placement" % missing)

    # ---- pass 2: the tooling-built units inherit, BYTE-COPY -----------------
    final = {r["weapon"]: r for r in rows}
    for wname, (src_obj, src_unit) in INHERIT.items():
        o = bpy.data.objects.get(wname)
        if o is None:
            continue
        src = final[src_obj]
        cfg = next(cfgs[n] for n in order
                   if any(x["name"] == wname
                          for x in list(cfgs[n].get("gear_import", []))
                          + list(cfgs[n].get("gear", []))))
        arm = bpy.data.objects[cfg["armature"]]
        b0 = o.matrix_basis.copy()
        f0, _, _ = surface_to_fist(o, arm, o.parent_bone)
        set_basis(o, src["bone"], src["loc"], src["quat"])
        bpy.context.view_layer.update()
        f2, _, _ = surface_to_fist(o, arm, o.parent_bone)
        # byte-identity with the source, which is the whole point of the ruling
        assert [round(v, 6) for v in o.matrix_basis.translation] == src["loc"], \
            "%s did not take %s's translation verbatim" % (wname, src_obj)
        rows.append(dict(
            unit=cfg["name"], weapon=wname, hold=src["hold"], bone=o.parent_bone,
            in_hand=src["in_hand"], carried=src["carried"],
            fist_before=round(f0, 2), fist_his=round(f2, 2), fist_after=round(f2, 2),
            snap_mm=0.0, snap_iters=0,
            from_builder_mm=round((b0.translation - o.matrix_basis.translation).length * 1000, 2),
            from_builder_deg=round(quat_delta_deg(b0.to_quaternion(),
                                                  o.matrix_basis.to_quaternion()), 2),
            loc=list(src["loc"]), quat=list(src["quat"]),
            holders=sorted(shared[wname]),
            provenance="his hand via %s -- BYTE-COPY of %s (same armory GLB, same "
                       "41-bone rig)" % (src_unit, src_obj)))

    # ------------------------------------------------------------------ table
    print()
    print("%-30s %-28s %-14s %8s %8s %8s %8s %9s %9s" % (
        "master unit", "weapon object", "hold", "fist_was", "fist_his",
        "snap_mm", "fist_now", "moved_mm", "moved_deg"))
    print("-" * 140)
    for r in sorted(rows, key=lambda r: (r["carried"], r["weapon"])):
        print("%-30s %-28s %-14s %8.2f %8.2f %8.2f %8.2f %9.2f %9.2f%s" % (
            r["unit"], r["weapon"], r["hold"], r["fist_before"], r["fist_his"],
            r["snap_mm"], r["fist_after"], r["from_builder_mm"], r["from_builder_deg"],
            "   (carried -- not gated)" if r["carried"] else ""))

    hands = [r for r in rows if r["in_hand"]]
    floaters = [r for r in hands if r["fist_after"] > FIST_TOL_MM]
    print("\n[register] IN-HAND holds after the pass: n=%d  %.2f .. %.2f mm  mean %.2f"
          % (len(hands), min(r["fist_after"] for r in hands),
             max(r["fist_after"] for r in hands),
             sum(r["fist_after"] for r in hands) / len(hands)))
    for r in floaters:
        print("[FLOAT] %-28s %.2f mm > %.1f mm" % (r["weapon"], r["fist_after"], FIST_TOL_MM))

    moved = [n for n, sig in bodies.items()
             if (L.fingerprint(bpy.data.objects[n]), L.vhash(bpy.data.objects[n]),
                 L.uvhash(bpy.data.objects[n])) != sig]
    assert not moved, "this pass changed a BODY: %s" % moved
    print("[assert] all %d bodies bit-identical (fingerprint, vhash, uvhash)" % len(bodies))

    if not APPLY:
        print("\nDRY -- nothing written.  Re-run with `-- --apply`.")
        return
    assert not floaters, "refusing to save with %d floating weapon(s)" % len(floaters)

    # ------------------------------------------------------- the MANIFEST ----
    man = {
        "ruling": "Caleb 2026-08-24: \"you need to put the weapons exactly as they "
                  "are for the fist level people into the their teird verions... "
                  "otherwise whats the point of all that work i did... and all the "
                  "other variants copy these same positions too.\"",
        "law": "His hand-placed grips are MASTER DATA.  Every variant -- tier "
               "variant, new unit, race variant, any figure carrying a weapon class "
               "a signed unit already holds -- inherits the signed unit's "
               "matrix_basis VERBATIM.  No build may solve a grip a variant can "
               "inherit.  Enforced by tools/blender/units/grip_law.py; a build that "
               "cannot find a master here must FAIL LOUDLY, never fall back to "
               "unit_lib.place_gear.",
        "instrument": "BVHTree.find_nearest surface distance from the hand bone's "
                      "MIDPOINT.  Never nearest-vertex, never point-to-axis.  "
                      "In-hand tolerance %.1f mm, snap target %.1f mm.  A carried "
                      "(shouldered) hold is NOT gated on fist distance -- his 8/19 "
                      "ruling." % (FIST_TOL_MM, FIST_TARGET_MM),
        "generated": time.strftime("%Y-%m-%d %H:%M:%S"),
        "generated_by": "tools/blender/units/apply_master_grips.py -- --apply",
        "blend": os.path.relpath(BLEND, ROOT).replace("\\", "/"),
        "weapons": {},
    }
    for r in sorted(rows, key=lambda r: r["weapon"]):
        man["weapons"][r["weapon"]] = {
            "master_unit": r["unit"],
            "bone": r["bone"],
            "loc": r["loc"],
            "quat": r["quat"],
            "hold": r["hold"],
            "in_hand": r["in_hand"],
            "fist_mm": r["fist_after"],
            "snap_mm": r["snap_mm"],
            "provenance": r["provenance"],
            "held_by": r["holders"],
        }
    with open(MANIFEST, "w") as f:
        json.dump(man, f, indent=1)
    print("[manifest]", MANIFEST, "--", len(man["weapons"]), "weapons")

    for o in bpy.data.objects:
        o.select_set(False)
    bpy.context.view_layer.objects.active = None
    bpy.ops.wm.save_as_mainfile(filepath=BLEND, compress=True)
    print("[saved]", BLEND)


main()
