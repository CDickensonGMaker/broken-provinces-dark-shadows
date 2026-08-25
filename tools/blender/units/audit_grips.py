"""AUDIT every weapon grip in the human roster blend against the SIGNED master data.

    blender -b --factory-startup --python audit_grips.py [-- --json <out>]

CALEB'S RULING 2026-08-24
------------------------
    "you need to put the weapons exactly as they are for the fist level people
     into the their teird verions... otherwise whats the point of all that work
     i did... and all the other variants copy these same positions too."

So: his hand-placed grips on the base/signed roster are the MASTER DATA.  Every
variant -- tier variant, new unit, race variant, any figure carrying a weapon
class a signed unit already holds -- inherits the signed unit's placement
VERBATIM.  This script never fixes anything; it MEASURES and TABLES, so the fix
pass has a before/after it did not write itself.

WHAT IS MEASURED, per weapon object
-----------------------------------
  * `matrix_basis`      -- the pose-independent grip socket (translation + quat)
  * against `expected`  -- the grip block that OWNS this placement.  For a base
                          unit that is its own `grip`; for a variant it is the
                          base unit's, resolved through `variant_of`; for a unit
                          with a borrowed grip it is the config's recorded source.
  * `d_mm` / `d_deg`    -- translation and angle delta between the two
  * `fist_mm`           -- FLOATING-WEAPON LAW: `BVHTree.find_nearest` surface
                          distance from the parent bone's MIDPOINT.  Never
                          nearest-vertex (a ~150-vert PSX prop puts its nearest
                          VERTEX 2.15 mm off its nearest SURFACE), never
                          point-to-axis (meaningless on a 0.99 m blade whose axis
                          runs through the man).
  * `shared`            -- the object is the SAME datablock the base unit holds
                          (a tier variant names the base's weapon, so there is
                          one object and the basis is inherited by identity).

The signed-roster fist register is 9-14 mm; anything far outside that on a HAND
bone is reported so it cannot pass silently.  Shouldered/carried poles are NOT
gated on fist distance (his 8/19 ruling -- the gate was the wrong instrument, not
his placement); they are printed with a `carry` note instead.
"""
import json
import math
import os
import sys

import bpy
from mathutils import Matrix, Quaternion, Vector
from mathutils.bvhtree import BVHTree

ROOT = r"D:\Projects\BP_RTS_Dark_Shadows"
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import unit_lib as L                                                 # noqa: E402

BLEND = os.path.join(ROOT, r"assets\models\units\human_empire\human_empire_units.blend")
CFG_DIR = os.path.join(HERE, "configs")
ARGV = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = None
if "--json" in ARGV:
    OUT = ARGV[ARGV.index("--json") + 1]

#: bones a weapon is HELD in.  Anything else (forearm, spine, shoulder) is a
#: carry/strap and its fist distance is informational only.
HAND_BONES = ("mixamorig:RightHand", "mixamorig:LeftHand")


def surface_to_fist(obj, arm, bone):
    """Nearest SURFACE distance from the bone's MIDPOINT, in world metres."""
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
    return dist, mid, hit


def quat_angle_deg(a, b):
    """Smallest rotation between two quaternions, in degrees -- by the CHORD.

    q and -q are the SAME rotation, so a raw component compare reports 180 deg on
    an identical grip.  And `2*acos(dot)` is ill-conditioned near identity:
    `matrix_basis` is float32, so the same unchanged matrix read twice gives
    dot = 1 - 6e-8 and acos inflates it to **0.056 deg of pure noise** -- which
    this table reported as a real deviation until it was measured."""
    s = -1.0 if a.dot(b) < 0 else 1.0
    return math.degrees(2.0 * math.asin(min(1.0, (a - b * s).magnitude * 0.5)))


def basis_of(obj):
    m = obj.matrix_basis
    return m.translation.copy(), m.to_quaternion()


def weapon_class(glb):
    """`human\\arming_sword.glb` -> `arming_sword`.  The class is what a grip is
    MASTER DATA for -- his hold on an arming sword is his hold on every arming
    sword this rig carries."""
    return os.path.splitext(os.path.basename(glb.replace("\\", "/")))[0]


def load_configs():
    out = {}
    order = []
    for f in sorted(os.listdir(CFG_DIR), key=lambda s: int(s.split("_")[0])):
        if not f.endswith(".json"):
            continue
        c = json.load(open(os.path.join(CFG_DIR, f)))
        out[c["name"]] = c
        c["_file"] = f
        order.append(c["name"])
    return out, order


def candidate_states(cfg, cfgs, g):
    """Every placement this object could legitimately be sitting at, so a
    deviation is IDENTIFIED rather than merely counted.

    A weapon has one `matrix_basis` and this roster stores several holds for it
    (`grip` = his attack hold, `grip_shoulder` = his resting hold,
    `grip_mounted` = his saddle hold) plus the crude `gear_import` placement the
    builder writes before any of them.  Reporting "deviates" without saying
    WHICH state the object is in is how a good file gets 'fixed' into a bad one."""
    owner = cfgs.get(cfg.get("variant_of") or cfg["name"], cfg)
    out = {}
    for key in ("grip", "grip_shoulder", "grip_mounted"):
        d = (owner.get(key) or {}).get(g["name"])
        if d is None and owner is not cfg:
            d = (cfg.get(key) or {}).get(g["name"])
        if d is not None:
            out[key] = (Vector(d["loc"]), Quaternion(d["quat"]), d["bone"])
    return out


def gear_import_basis(g, cfg, arm):
    """What `build_unit.cmd_build` -> `L.place_gear` would write, exactly."""
    dx = cfg.get("x_offset", 0.0)
    loc = (g["location"][0] + dx, g["location"][1], g["location"][2])
    rot = g.get("rotation_deg", (0, 0, 0))
    world = (Matrix.Translation(loc)
             @ __import__("mathutils").Euler(
                 [math.radians(a) for a in rot], 'XYZ').to_matrix().to_4x4())
    pb = arm.pose.bones[g["bone"]]
    m = ((arm.matrix_world @ pb.matrix
          @ Matrix.Translation((0, pb.bone.length, 0))).inverted() @ world)
    return m.translation.copy(), m.to_quaternion()


def expected_grip(cfg, cfgs, obj_name):
    """(grip_dict, provenance, owner_unit) -- who OWNS this placement.

    A variant carries no grip block by design (gen_tier_configs strips it), and
    it names the BASE unit's weapon object, so the base's grip is the master.
    A borrowed grip records its own source in the block."""
    g = (cfg.get("grip") or {}).get(obj_name)
    if g is not None:
        src = g.get("source")
        if src:
            return g, "borrowed: " + src.split(" -- ")[0], cfg["name"]
        return g, "his hand (own config)", cfg["name"]
    base = cfg.get("variant_of")
    if base and base in cfgs:
        bg = (cfgs[base].get("grip") or {}).get(obj_name)
        if bg is not None:
            return bg, "his hand via " + base, base
    return None, "NONE RECORDED", None


def main():
    bpy.ops.wm.open_mainfile(filepath=BLEND)
    cfgs, order = load_configs()

    rows = []
    for name in order:
        cfg = cfgs[name]
        if not name.startswith(("human", "he_")):
            continue
        arm = bpy.data.objects.get(cfg.get("armature", ""))
        gears = list(cfg.get("gear_import", [])) + list(cfg.get("gear", []))
        for g in gears:
            o = bpy.data.objects.get(g["name"])
            rec = dict(unit=name, file=cfg["_file"], variant_of=cfg.get("variant_of"),
                       weapon=g["name"], wclass=weapon_class(g.get("glb", "?")),
                       cfg_bone=g.get("bone"))
            if o is None or arm is None:
                rec.update(status="MISSING OBJECT" if o is None else "MISSING ARMATURE")
                rows.append(rec)
                continue
            loc, quat = basis_of(o)
            rec.update(obj_bone=o.parent_bone, parent=o.parent.name if o.parent else None,
                       loc=[round(v, 5) for v in loc],
                       quat=[round(v, 5) for v in quat])
            exp, prov, owner = expected_grip(cfg, cfgs, g["name"])
            rec["provenance"] = prov
            rec["grip_owner"] = owner
            if exp is not None:
                el, eq = Vector(exp["loc"]), Quaternion(exp["quat"])
                rec["d_mm"] = round((loc - el).length * 1000.0, 3)
                rec["d_deg"] = round(quat_angle_deg(quat, eq), 3)
                rec["bone_ok"] = (o.parent_bone == exp["bone"])
                rec["expected_loc"] = [round(v, 5) for v in el]
                rec["expected_quat"] = [round(v, 5) for v in eq]
            else:
                rec["d_mm"] = rec["d_deg"] = None
                rec["bone_ok"] = None
            # who else holds this exact object (a tier variant SHARES it)
            rec["held_by"] = sorted(
                n for n in order
                if any(x["name"] == g["name"]
                       for x in list(cfgs[n].get("gear_import", []))
                       + list(cfgs[n].get("gear", []))))
            # WHICH stored state is this object actually sitting at?
            cands = candidate_states(cfg, cfgs, g)
            try:
                gl, gq = gear_import_basis(g, cfg, arm)
                cands["gear_import"] = (gl, gq, g["bone"])
            except Exception:                                        # noqa: BLE001
                pass
            match = {}
            for k, (cl, cq, cb) in cands.items():
                match[k] = [round((loc - cl).length * 1000.0, 2),
                            round(quat_angle_deg(quat, cq), 2)]
            rec["state_deltas"] = match
            best = min(match, key=lambda k: match[k][0] + match[k][1]) if match else None
            rec["state"] = best if best and (match[best][0] < 1.0 and match[best][1] < 1.0) \
                else "UNKNOWN"
            try:
                d, mid, hit = surface_to_fist(o, arm, o.parent_bone)
                rec["fist_mm"] = round(d * 1000.0, 2)
            except Exception as e:                                   # noqa: BLE001
                rec["fist_mm"] = None
                rec["fist_error"] = str(e)
            rec["hand_bone"] = o.parent_bone in HAND_BONES
            rec["status"] = "ok"
            rows.append(rec)

    # ------------------------------------------------------------------ table
    print()
    print("=== GRIP AUDIT -- %s" % BLEND)
    print("%-30s %-28s %-16s %8s %8s %8s  %s"
          % ("unit", "weapon object", "class", "d_mm", "d_deg", "fist_mm", "provenance"))
    print("-" * 150)
    bad = []
    for r in rows:
        if r["status"] != "ok":
            print("%-30s %-28s %-16s %8s %8s %8s  %s"
                  % (r["unit"], r["weapon"], r["wclass"], "-", "-", "-", r["status"]))
            bad.append(r)
            continue
        d = "-" if r["d_mm"] is None else "%.3f" % r["d_mm"]
        a = "-" if r["d_deg"] is None else "%.3f" % r["d_deg"]
        f = "-" if r["fist_mm"] is None else "%.2f" % r["fist_mm"]
        flag = ""
        if r["d_mm"] is not None and (r["d_mm"] > 0.01 or r["d_deg"] > 0.01):
            flag = "  <== DEVIATES"
            bad.append(r)
        elif r["d_mm"] is None:
            flag = "  <== NO MASTER GRIP"
            bad.append(r)
        if not r["hand_bone"]:
            flag += "  (carry bone, fist informational)"
        print("%-30s %-28s %-16s %8s %8s %8s  %-12s %s%s"
              % (r["unit"], r["weapon"], r["wclass"], d, a, f,
                 r.get("state", "?"), r["provenance"], flag))

    print()
    print("=== WHICH STORED STATE EACH OBJECT IS ACTUALLY SITTING AT")
    print("%-30s %-28s %-12s  %s" % ("unit", "weapon object", "state", "deltas mm/deg vs each stored hold"))
    print("-" * 150)
    for r in rows:
        if r.get("status") != "ok":
            continue
        sd = r.get("state_deltas", {})
        txt = "  ".join("%s %.1f/%.1f" % (k, v[0], v[1]) for k, v in sorted(sd.items()))
        print("%-30s %-28s %-12s  %s" % (r["unit"], r["weapon"], r.get("state", "?"), txt))

    # ---------------------------------------------------- fist register
    reg = [r["fist_mm"] for r in rows
           if r.get("status") == "ok" and r.get("hand_bone") and r.get("fist_mm") is not None
           and r["provenance"].startswith("his hand (own config)")]
    if reg:
        print()
        print("[register] signed-roster hand grips: n=%d  fist %.2f .. %.2f mm  mean %.2f"
              % (len(reg), min(reg), max(reg), sum(reg) / len(reg)))
    outliers = [r for r in rows if r.get("hand_bone") and r.get("fist_mm") is not None
                and not (reg and min(reg) - 1.0 <= r["fist_mm"] <= max(reg) + 1.0)]
    for r in outliers:
        print("[fist] %-30s %-28s %6.2f mm  OUTSIDE the signed register"
              % (r["unit"], r["weapon"], r["fist_mm"]))

    print()
    print("%d weapon placements audited, %d deviate or lack a recorded master"
          % (len(rows), len(bad)))

    if OUT:
        with open(OUT, "w") as f:
            json.dump({"blend": BLEND, "rows": rows,
                       "register_mm": [min(reg), max(reg)] if reg else None}, f, indent=1)
        print("[json]", OUT)


main()
