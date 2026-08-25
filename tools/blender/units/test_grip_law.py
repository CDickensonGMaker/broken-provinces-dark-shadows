"""Prove the GRIP LAW guard REFUSES.  Plain CPython -- no Blender needed.

    python tools/blender/units/test_grip_law.py

A guard that has only ever been seen to PASS is not a guard.  The defect this
whole law closes was itself a silent pass: `apply_grip_state.py` asked for a
resting hold, did not find one, printed a single line, and left seven signed
units' weapons on the generic builder transform.  So this file asserts the
REFUSALS first and the acceptances second.

It has already earned its place once: it caught `grip_law.place()` importing
`unit_lib` (and therefore `bpy`) above its refusal branches, which meant every
refusal path raised `ModuleNotFoundError` instead of `GripLawViolation`.  A guard
that fails for the wrong reason is a guard nobody can trust.
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import grip_law as GL

fails = 0


def expect_raise(label, fn):
    global fails
    try:
        fn()
    except GL.GripLawViolation as e:
        print("  [ok  ] %s\n         -> %s" % (label, str(e).split("\n")[0][:150]))
        return
    except Exception as e:                                            # noqa: BLE001
        print("  [FAIL] %s raised the WRONG type: %r" % (label, e))
        fails += 1
        return
    print("  [FAIL] %s did NOT raise -- the guard is a no-op" % label)
    fails += 1


print("=== the guard must REFUSE these")
# 1. a weapon object nobody has mastered
expect_raise("unknown weapon object -> master()",
             lambda: GL.master("he_totally_new_axe"))

# 2. a config carrying a weapon with no master
expect_raise("config with an unmastered weapon -> require_coverage()",
             lambda: GL.require_coverage(
                 {"name": "human_test", "gear_import": [
                     {"name": "he_test_warhammer", "glb": r"human\warhammer.glb",
                      "bone": "mixamorig:RightHand"}]}))

# 3. a NEW unit reaching for a class a signed unit already holds -> must inherit
expect_raise("new unit, class already mastered -> place() demands inheritance",
             lambda: GL.place("he_newguy_sword",
                              {"name": "human_newguy"},
                              {"name": "he_newguy_sword", "glb": r"human\arming_sword.glb",
                               "bone": "mixamorig:RightHand", "location": [0, 0, 0]},
                              None, bootstrap=False))

# 4. a brand-new class without the explicit bootstrap flag
expect_raise("brand-new class, no --bootstrap flag -> place() refuses",
             lambda: GL.place("he_newguy_flail",
                              {"name": "human_newguy"},
                              {"name": "he_newguy_flail", "glb": r"human\flail.glb",
                               "bone": "mixamorig:RightHand", "location": [0, 0, 0]},
                              None, bootstrap=False))

# 5. a variant that invents its own placement block
expect_raise("variant carrying its own grip block -> require_variant_inheritance()",
             lambda: GL.require_variant_inheritance(
                 [{"name": "human_town_shieldmen_t3", "variant_of": "human_town_shieldmen",
                   "gear_import": [{"name": "he_town_shieldmen_sword"},
                                   {"name": "he_town_shieldmen_shield"}],
                   "grip": {"he_town_shieldmen_sword": {"loc": [0, 0, 0],
                                                        "quat": [1, 0, 0, 0],
                                                        "bone": "mixamorig:RightHand"}}}]))

# 6. a variant naming a weapon its base does not hold
expect_raise("variant with a weapon set != base's -> require_variant_inheritance()",
             lambda: GL.require_variant_inheritance(
                 [{"name": "human_longblades_t4", "variant_of": "human_longblades",
                   "gear_import": [{"name": "he_longblades_greatsword"},
                                   {"name": "he_smuggled_dagger"}]}]))

print()
print("=== and it must NOT refuse the shipped roster")
try:
    _variants = [c for c in GL._configs().values() if c.get("variant_of")]
    GL.require_variant_inheritance(_variants)
    # COUNTED, not typed.  This line read "all 12 shipped variants" while the
    # roster had 15; a hard-coded count in a test message is a number that goes
    # quietly wrong the first time the roster grows, and this file exists
    # precisely because a guard nobody can trust is worse than no guard.
    print("  [ok  ] all %d shipped variants pass require_variant_inheritance()"
          % len(_variants))
except GL.GripLawViolation as e:
    print("  [FAIL] shipped roster refused: %s" % e)
    fails += 1

n = 0
for c in GL._configs().values():
    if c["name"].startswith("human"):
        try:
            GL.require_coverage(c)
            n += 1
        except GL.GripLawViolation as e:
            print("  [FAIL] %s refused: %s" % (c["name"], str(e).split("\n")[0]))
            fails += 1
print("  [ok  ] %d shipped human configs pass require_coverage()" % n)

# inheritance donor resolution -- the officers must resolve to HIS hand, never to
# another borrower, or a chain of borrowings could form and drift
src = GL.inherit_source(r"human\arming_sword.glb")
own = GL.load()["weapons"][src[0]]["provenance"]
ok = own.startswith("his hand --")
print("  [%s] arming_sword donor resolves to %s (%s)"
      % ("ok  " if ok else "FAIL", src[0], own[:40]))
fails += 0 if ok else 1

print()
print("GUARD TEST:", "PASS" if not fails else "FAIL (%d)" % fails)
sys.exit(1 if fails else 0)
