"""Swap every unit's armour for the current library build, and nothing else.

    blender -b --factory-startup --python refit_armour.py [-- dry]

Caleb asked for larger armour before the armoured tiers get built on top of it, and
the library now builds it larger.  Getting that onto the men could be done with
`build_unit.py -- build`, but that RE-DERIVES the whole figure, and the README's own
rule is to never `build` a unit he has signed off -- these fifteen carry his hand
placements, his poses and his livery.

So this deletes each armour object and re-imports that one piece from the library,
re-seating it with the same `place_armour` the builder uses.  Body, rig, UVs, grips,
weapons and clips are never touched.  Armour is separate objects by design, which is
what makes a swap this narrow possible at all.
"""
import os
import sys

import bpy

ROOT = r"D:\Projects\BP_RTS_Dark_Shadows"
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import unit_lib as L                                                  # noqa: E402

BLEND = os.path.join(ROOT, r"assets\models\units\human_empire\human_empire_units.blend")
CFG_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "configs")
DRY = "dry" in (sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])


def main():
    bpy.ops.wm.open_mainfile(filepath=BLEND)
    bpy.context.preferences.filepaths.save_version = 0

    cfgs = []
    for f in sorted(os.listdir(CFG_DIR), key=lambda s: int(s.split("_")[0])):
        if f.endswith(".json"):
            c = L.load_config(os.path.join(CFG_DIR, f), ROOT)
            if c["name"].startswith("human"):
                cfgs.append(c)

    # a rig left on a clip poses the body while bone-parented armour stays put, so
    # every standoff reading would be measured against a man in mid-stride
    for cfg in cfgs:
        a = bpy.data.objects.get(cfg["armature"])
        if a and a.animation_data:
            a.animation_data.action = None
    bpy.context.view_layer.update()

    swapped = 0
    for cfg in cfgs:
        unit = cfg["name"].replace("human_", "")
        pieces = L.armour_pieces(cfg)
        if not pieces:
            continue
        arm = bpy.data.objects[cfg["armature"]]
        body = bpy.data.objects[cfg["body"]]
        fp = L.fingerprint(body)
        print("[refit] %s" % unit)
        for name, rec in pieces:
            old = bpy.data.objects.get(name)
            oldv = len(old.data.vertices) if old else 0
            if old and not DRY:
                me = old.data
                bpy.data.objects.remove(old, do_unlink=True)
                if me.users == 0:
                    bpy.data.meshes.remove(me)
            if DRY:
                continue
            o = L.import_gear(os.path.join(L.ARMOUR_ROOT, rec["glb"].replace("/", os.sep)),
                              name)
            L.place_armour(o, arm, rec["bone"])
            fit = L.armour_fit(o, body)
            print("   %-26s %3d->%3d verts  inside %d/%d  standoff %.1f mm"
                  % (name, oldv, len(o.data.vertices), fit["inside"], fit["near"],
                     fit["worst_out_mm"]))
            swapped += 1
        fp2 = L.fingerprint(body)
        assert fp2 == fp, "%s: the body changed during an armour swap (%s -> %s)" % (
            unit, fp, fp2)

    print("[refit] %d pieces swapped" % swapped)
    if not DRY:
        bpy.ops.wm.save_as_mainfile(filepath=BLEND)
        print("[refit] saved", BLEND)


main()
