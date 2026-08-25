"""Apply the grip that belongs to a given animation STATE.

    blender -b --factory-startup --python apply_grip_state.py -- shoulder|attack

A weapon has one `matrix_basis`, and one offset cannot serve two carries: a
shouldered pole and a thrust put the hand at different points on the shaft at
different angles.  Caleb hit this the hard way -- he placed everything against the
shouldered idle, then re-placed against the attack beat, and the second pass
silently overwrote the first.  The halberd was correct only because he never
re-placed it.

So both holds are stored per unit:
    `grip`           -- his ATTACK hold
    `grip_shoulder`  -- his RESTING hold
and this switches the blend between them.  In the engine the same data becomes an
attachment offset chosen by animation state; here it is a build step so renders and
his live window show the correct hold for whatever is being judged.
"""
import json
import os
import sys

import bpy
from mathutils import Matrix, Quaternion, Vector

ROOT = r"D:\Projects\BP_RTS_Dark_Shadows"
BLEND = os.path.join(ROOT, r"assets\models\units\human_empire\human_empire_units.blend")
CFG_DIR = os.path.join(ROOT, r"tools\blender\units\configs")
ARGV = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
STATE = (ARGV[0] if ARGV else "attack").lower()
KEY = {"shoulder": "grip_shoulder", "rest": "grip_shoulder",
       "attack": "grip", "combat": "grip"}[STATE]


def main():
    bpy.ops.wm.open_mainfile(filepath=BLEND)
    applied, fell_back = [], []
    for f in sorted(os.listdir(CFG_DIR), key=lambda s: int(s.split("_")[0])):
        if not f.endswith(".json"):
            continue
        d = json.load(open(os.path.join(CFG_DIR, f)))
        if not d.get("name", "").startswith("human"):
            continue
        wanted = d.get(KEY) or {}
        other = d.get("grip" if KEY == "grip_shoulder" else "grip_shoulder") or {}
        for name in set(list(wanted) + list(other)):
            o = bpy.data.objects.get(name)
            if not o:
                continue
            g = wanted.get(name)
            if g is None:
                # no hold stored for this state -- leave whatever is there and SAY SO,
                # rather than silently showing the wrong carry
                fell_back.append(name)
                continue
            o.parent_bone = g["bone"]
            o.matrix_basis = (Matrix.Translation(Vector(g["loc"]))
                              @ Quaternion(g["quat"]).to_matrix().to_4x4())
            applied.append(name)
    bpy.context.view_layer.update()
    bpy.ops.wm.save_as_mainfile(filepath=BLEND)
    print("[%s] applied %d grips" % (STATE, len(applied)))
    for n in sorted(applied):
        print("   %s" % n)
    if fell_back:
        print("NO %s HOLD STORED (left as-is): %s" % (KEY, ", ".join(sorted(fell_back))))


main()
