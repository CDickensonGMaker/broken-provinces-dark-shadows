"""THE GRIP LAW -- a build may not solve a weapon placement it can inherit.

CALEB'S RULING 2026-08-24 (verbatim)
------------------------------------
    "you need to put the weapons exactly as they are for the fist level people
     into the their teird verions... otherwise whats the point of all that work
     i did... and all the other variants copy these same positions too."

His hand-placed grips are MASTER DATA.  This module is the only sanctioned way a
build is allowed to put a weapon in a hand, and every entry point it exposes
RAISES rather than returning a default.  There is deliberately no
`get_or_default`, no `try/except` swallow and no "best effort" branch, because the
defect this closes was a silent fall-through: `apply_grip_state.py` asked for a
resting hold, found none stored, printed one line, and left seven signed units'
weapons on `unit_lib.place_gear`'s generic "stand it vertically through the fist"
transform.  Every one measured an identical 13.76 mm from the right hand -- five
different units agreeing to 0.00 mm is the signature of tooling, not of a hand --
and the renders showed a blade standing straight up through the fist where his
own hold is an angled carry.  A quiet fallback is how "all that work i did"
disappears.

THE MANIFEST is `production/WEAPON_GRIPS_MANIFEST.json`, written only by
`tools/blender/units/apply_master_grips.py -- --apply`.  It is keyed by WEAPON
OBJECT because that is what carries a `matrix_basis`; each entry names the unit
whose hand made it, the hold state, the measured fist distance and every config
that holds the object.

HOW A NEW FIGURE GETS A GRIP -- in this order, and nothing else:
  1. it holds an object a manifest entry already covers  -> `apply()`;
  2. its weapon CLASS (armory GLB stem) is already mastered by a signed unit on
     the same rig -> `inherit_source()` names the donor, and the build must
     byte-copy it and record `source` in the config, per the 8/22 mounted-knight
     precedent;
  3. neither -> **`GripLawViolation`.**  Caleb places it, `apply_master_grips.py`
     harvests it, and only then does the figure build.  Tooling does not get to
     invent a hold.

THE FRAME THE LADDER IS EXPRESSED IN -- amendment, Caleb 2026-08-24
-------------------------------------------------------------------
    "i feel like the weapons arent in the same spots as i had orignally placed
     in the humans hands."

Rungs 1 and 2 above are stated in terms of `matrix_basis`, which is expressed in
the BONE-PARENT frame.  That silently assumes the hand bone sits inside the hand
MESH the same way on the donor and the inheritor.  It usually does.  On the ORC
it does not -- bone midpoint to hand-mesh centroid 50.48 mm against the human's
23.93, palm normal 12.5 deg off, because the hunch was baked with
`armature_apply` and the width treatment moved hand vertices afterwards -- so a
rung-2 quaternion copy put his angles 6.671 deg out and floated his choppa
29.44 mm from the visible palm.  He authors against the hand he can SEE.

    THE DATUM FOR A CROSS-RACE TRANSFER IS THE PALM FRAME.
    tools/blender/units/palm_frame.py.

The bone frame stays a legal SHORTCUT, but only once
`palm_frame.palm_matches_bone()` has proved the bone-to-mesh relationship is the
same on both figures.  It holds for the goblin, lizard, skeleton, barrow warden
and tegnar -- whose bone-to-mesh distances are EXACTLY the human's 23.93 mm times
their rig scale -- and fails for the orc alone.

A SECOND failure mode this ladder cannot see is an AXIS-CONVENTION change: his
he_spearman_spear is a 29-vert box on local Z, both armory shafts are 148 verts
on local Y, and a rung-2 quaternion copy carried that 90 deg straight through and
pointed the goblin's spear at the ground on a rig whose bone frame was perfectly
legal.  Compare the LONG AXIS and the FLAT (`palm_frame.weapon_axes`), never raw
local axes.

Neither defect could be caught by the instrument named below, because a surface
distance cannot see an angle: the goblin's attack hold measured 24.57 mm from the
fist -- inside tolerance, quoted as proof -- while its shaft was 90 deg wrong.
Gate the ANGLE as well, with `tools/blender/units/gate_palm_grips.py`.

Plain CPython except `apply()`, which imports `bpy` lazily so the guard can be
unit-tested and run from `--check` paths outside Blender.
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
MANIFEST = os.path.join(ROOT, "production", "WEAPON_GRIPS_MANIFEST.json")
CFG_DIR = os.path.join(HERE, "configs")

WRITER = "tools/blender/units/apply_master_grips.py -- --apply"


class GripLawViolation(AssertionError):
    """Raised loudly.  Never caught inside this module."""


def load():
    if not os.path.exists(MANIFEST):
        raise GripLawViolation(
            "no grip manifest at %s -- run `%s` before building anything that "
            "carries a weapon.  The manifest IS the master data; a build that "
            "cannot read it must stop, not guess." % (MANIFEST, WRITER))
    return json.load(open(MANIFEST))


def master(weapon_obj, man=None):
    """The manifest entry for a weapon OBJECT, or raise."""
    man = man or load()
    e = man["weapons"].get(weapon_obj)
    if e is None:
        raise GripLawViolation(
            "%s has no master grip in %s.  Do NOT solve one: either it inherits "
            "from a signed unit (see grip_law.inherit_source) or Caleb places it "
            "and `%s` harvests it." % (weapon_obj, os.path.basename(MANIFEST), WRITER))
    return e


def weapon_class(glb):
    """`human\\arming_sword.glb` -> `arming_sword`.  A hold is master data for a
    CLASS: his hold on an arming sword is his hold on every arming sword this
    41-bone rig carries."""
    return os.path.splitext(os.path.basename(str(glb).replace("\\", "/")))[0]


def _configs():
    out = {}
    for f in os.listdir(CFG_DIR):
        if f.endswith(".json"):
            c = json.load(open(os.path.join(CFG_DIR, f)))
            out[c["name"]] = c
    return out


def class_masters(cfgs=None, man=None):
    """weapon class -> [(weapon_obj, master_unit)] already covered by the manifest."""
    cfgs = cfgs or _configs()
    man = man or load()
    obj_class = {}
    for c in cfgs.values():
        for g in list(c.get("gear_import", [])) + list(c.get("gear", [])):
            if g.get("glb"):
                obj_class[g["name"]] = weapon_class(g["glb"])
    out = {}
    for obj, e in man["weapons"].items():
        k = obj_class.get(obj)
        if k:
            out.setdefault(k, []).append((obj, e["master_unit"]))
    return out


def inherit_source(glb, cfgs=None, man=None):
    """Who a NEW figure must byte-copy its hold from for this weapon class.

    Returns (weapon_obj, master_unit) or None.  Prefers a hold placed by his own
    hand for that unit over one already borrowed, so a chain of borrowings cannot
    form and drift from the original."""
    man = man or load()
    cands = class_masters(cfgs, man).get(weapon_class(glb), [])
    if not cands:
        return None
    own = [c for c in cands
           if man["weapons"][c[0]]["provenance"].startswith("his hand --")]
    return (own or cands)[0]


def require_coverage(cfg, man=None):
    """Every weapon a config names must have a master.  Raises, listing the
    donor the offender should be inheriting from."""
    man = man or load()
    cfgs = _configs()
    bad = []
    for g in list(cfg.get("gear_import", [])) + list(cfg.get("gear", [])):
        if g["name"] not in man["weapons"]:
            src = inherit_source(g.get("glb", ""), cfgs, man)
            bad.append((g["name"], weapon_class(g.get("glb", "?")), src))
    if bad:
        lines = []
        for name, klass, src in bad:
            if src:
                lines.append("%s (%s) -- INHERIT from %s, placed by his hand for %s; "
                             "byte-copy its loc/quat into the config's `grip` block "
                             "with a `source` note" % (name, klass, src[0], src[1]))
            else:
                lines.append("%s (%s) -- no signed unit holds this class; CALEB must "
                             "place it and `%s` must harvest it" % (name, klass, WRITER))
        raise GripLawViolation(
            "%s carries weapon(s) with no master grip. A build MUST NOT solve one:\n  "
            % cfg.get("name", "?") + "\n  ".join(lines))
    return True


def require_variant_inheritance(cfgs_list):
    """A variant must name its base unit's weapon OBJECT, never a copy of it.

    One datablock means one `matrix_basis`, so t2/t3/t4 cannot disagree about
    where the sword sits -- inheritance by identity, which is the strongest form
    of "copy these same positions" there is.  A variant that invented its own
    weapon object would be a second placement able to drift, so it is refused."""
    all_cfgs = _configs()
    bad = []
    for cfg in cfgs_list:
        base = cfg.get("variant_of")
        if not base:
            continue
        b = all_cfgs.get(base)
        if b is None:
            bad.append((cfg["name"], "names variant_of=%s which does not exist" % base))
            continue
        mine = {g["name"] for g in list(cfg.get("gear_import", [])) + list(cfg.get("gear", []))}
        theirs = {g["name"] for g in list(b.get("gear_import", [])) + list(b.get("gear", []))}
        if mine != theirs:
            bad.append((cfg["name"], "weapon objects %s != base %s's %s"
                        % (sorted(mine), base, sorted(theirs))))
        for key in ("grip", "grip_shoulder", "grip_mounted"):
            if cfg.get(key):
                bad.append((cfg["name"], "carries its own `%s` block -- a variant "
                            "inherits, it does not hold placement data" % key))
    if bad:
        raise GripLawViolation(
            "variant configs violate the inheritance law:\n  "
            + "\n  ".join("%s: %s" % b for b in bad))
    return True


# ------------------------------------------------------------------- bpy ----

def apply(weapon_obj_name, man=None, verbose=True):
    """Put the object on its master grip.  The ONLY sanctioned placement call.

    Quaternion rotation mode is forced: `matrix_basis` is recomposed from the
    object's rotation channels, and on the default XYZ Euler mode a T@R
    assignment comes back a measurable fraction of a degree different -- so
    "verbatim" would not have been verbatim."""
    import bpy
    from mathutils import Matrix, Quaternion, Vector
    e = master(weapon_obj_name, man)
    o = bpy.data.objects.get(weapon_obj_name)
    if o is None:
        raise GripLawViolation("%s is in the manifest but not in this blend"
                               % weapon_obj_name)
    o.rotation_mode = 'QUATERNION'
    o.parent_bone = e["bone"]
    o.matrix_basis = (Matrix.Translation(Vector(e["loc"]))
                      @ Quaternion(e["quat"]).to_matrix().to_4x4())
    if verbose:
        print("  [grip law] %-28s <- %s  (%s, fist %.2f mm)"
              % (weapon_obj_name, e["master_unit"], e["hold"], e["fist_mm"]))
    return e


def apply_config(cfg, verbose=True):
    """Every weapon a config names, onto its master grip.  Refuses first."""
    man = load()
    require_coverage(cfg, man)
    out = []
    for g in list(cfg.get("gear_import", [])) + list(cfg.get("gear", [])):
        out.append(apply(g["name"], man, verbose))
    return out


def place(obj_name, cfg, g, arm, bootstrap=False, verbose=True):
    """THE ONLY sanctioned way a BUILD may put a weapon on a bone.

    Replaces the bare `unit_lib.place_gear(...)` call that used to sit in
    `build_unit.cmd_build`.  That call solved a placement out of the config's
    `location` / `rotation_deg` every single time, which is how a signed grip
    gets overwritten by the generic "stand it vertically through the fist"
    transform without anybody being told.  Three outcomes, in order:

      1. the manifest masters this OBJECT      -> `apply()`, verbatim;
      2. a signed unit masters its CLASS       -> **raise**; it must inherit, and
                                                  the message names the donor;
      3. nothing anywhere masters the class    -> raise UNLESS `bootstrap=True`.

    Case 3 is the only chicken-and-egg in the law: Caleb cannot place a weapon
    that has never been imported, so a genuinely new class has to reach the blend
    on the crude transform once.  That is gated behind an EXPLICIT
    `--bootstrap-new-weapon-class` flag and shouts, rather than being a silent
    default -- an unflagged build still fails loudly, which is the requirement.
    """
    # NB: `unit_lib` (and therefore `bpy`) is imported ONLY in the bootstrap
    # branch below.  Importing it here made every refusal path raise
    # ModuleNotFoundError outside Blender, so the guard could not be tested and,
    # worse, would have failed for a reason that had nothing to do with the grip.
    man = load()
    if obj_name in man["weapons"]:
        return apply(obj_name, man, verbose)

    src = inherit_source(g.get("glb", ""), None, man)
    if src:
        raise GripLawViolation(
            "%s (%s) carries weapon class `%s`, which %s already holds on a grip "
            "placed by Caleb's own hand (object `%s`).  A build MUST NOT solve a "
            "grip it can inherit -- byte-copy %s's loc/quat into %s's config as a "
            "`grip` block with a `source` note, then re-run `%s` to harvest it."
            % (obj_name, cfg.get("name", "?"), weapon_class(g.get("glb", "?")),
               src[1], src[0], src[0], cfg.get("name", "?"), WRITER))

    if not bootstrap:
        raise GripLawViolation(
            "%s (%s) carries weapon class `%s`, which NO signed unit holds, so "
            "there is no master grip to inherit and this build refuses to invent "
            "one.  If this really is a brand-new class, re-run with "
            "`--bootstrap-new-weapon-class` to import it on the crude armory "
            "transform; Caleb then places it and `%s` makes it master data."
            % (obj_name, cfg.get("name", "?"), weapon_class(g.get("glb", "?")), WRITER))

    import unit_lib as L
    dx = cfg.get("x_offset", 0.0)
    loc = (g["location"][0] + dx, g["location"][1], g["location"][2])
    obj = __import__("bpy").data.objects[obj_name]
    L.place_gear(obj, arm, g["bone"], loc, g.get("rotation_deg", (0, 0, 0)))
    print("  [grip law] *** BOOTSTRAP *** %s placed on the CRUDE armory transform. "
          "This is NOT a grip.  Caleb must place it and `%s` must harvest it "
          "before this figure ships." % (obj_name, WRITER))
    return None


# ---------------------------------------------------------------- the gate ---

def verify_objects(names=None, tol_mm=0.01, tol_deg=0.01):
    """REGRESSION GATE: every mastered weapon in THIS blend still sits exactly on
    its manifest grip.  Returns (ok, rows) in `unit_lib.run_gates` shape.

    This is the check that would have caught the original defect while it was
    still one unit instead of seven: the manifest is what a variant build writes,
    so manifest-vs-blend drift means the guard itself would move his weapons.

    Angle by the CHORD, never `2*acos(dot)`: q and -q are the same rotation (a raw
    component compare reports 180 deg on an identical grip) and acos is
    ill-conditioned near identity on float32 -- the same unchanged matrix read
    twice gives 0.056 deg of pure noise, which an earlier table reported as real.
    """
    import bpy
    from mathutils import Quaternion, Vector
    import math
    man = load()
    rows = []
    for w, e in sorted(man["weapons"].items()):
        if names is not None and w not in names:
            continue
        o = bpy.data.objects.get(w)
        if o is None:
            rows.append(("grip %s" % w, False, "not in this blend"))
            continue
        m = o.matrix_basis
        d_mm = (m.translation - Vector(e["loc"])).length * 1000.0
        q, eq = m.to_quaternion(), Quaternion(e["quat"])
        s = -1.0 if q.dot(eq) < 0 else 1.0
        d_deg = math.degrees(2.0 * math.asin(min(1.0, (q - eq * s).magnitude * 0.5)))
        bone_ok = (o.parent_bone == e["bone"])
        ok = d_mm <= tol_mm and d_deg <= tol_deg and bone_ok
        rows.append(("grip %s" % w, ok,
                     "%.4f mm / %.4f deg vs %s%s"
                     % (d_mm, d_deg, e["master_unit"],
                        "" if bone_ok else "  BONE %s != %s" % (o.parent_bone, e["bone"]))))
    return all(r[1] for r in rows), rows


if __name__ == "__main__":
    man = load()
    print("manifest: %d weapons, generated %s" % (len(man["weapons"]), man["generated"]))
    cfgs = _configs()
    for k, v in sorted(class_masters(cfgs, man).items()):
        print("  %-16s %s" % (k, ", ".join("%s(%s)" % (o, u) for o, u in v)))
    require_variant_inheritance([c for c in cfgs.values() if c.get("variant_of")])
    print("variant inheritance: OK")
    for c in cfgs.values():
        if c["name"].startswith("human"):
            require_coverage(c, man)
    print("coverage: OK on every human config")
