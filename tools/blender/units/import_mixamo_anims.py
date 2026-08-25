"""Bring the Mixamo melee/archery clips onto the Human Empire rig.

    blender -b --factory-startup --python import_mixamo_anims.py

RECON's library covers everything a rifle carry can express, which under Caleb's
"long tip weapons are held like a rifle" rule is most of the roster.  What it
cannot cover is the melee idioms -- RECON is a rifle game, it has no sword swing
and no bow draw.  Those come from Mixamo.

WHY THIS NEEDS NO RETARGET EITHER: a Mixamo FBX downloaded WITHOUT SKIN carries
the standard `mixamorig:*` skeleton, and PSXRig uses the same names.  Mixamo's is
a SUPERSET (65 bones to our 41 -- extra fingers and toes), so channels addressing
bones we do not have are dropped rather than retargeted.  Nothing is re-solved.

Downloading without skin also matters for a second reason: uploading our character
to Mixamo's auto-rigger would RE-RIG it and we would lose the 41-bone layout that
every unit and every armour piece is parented to.
"""
import os
import sys

import bpy

ROOT = r"D:\Projects\BP_RTS_Dark_Shadows"
BLEND = os.path.join(ROOT, r"assets\models\units\human_empire\human_empire_units.blend")
SRC = os.path.join(ROOT, r"assets\anim\mixamo")

CLIPS = {
    "sword_shield_idle.fbx":  "HE_sword_idle",
    "sword_shield_slash.fbx": "HE_sword_attack",
    "great_sword_idle.fbx":   "HE_twohand_idle",
    "great_sword_slash.fbx":  "HE_twohand_attack",
    "bow_draw.fbx":           "HE_bow_draw",
    "bow_aim.fbx":            "HE_bow_aim",
    # the core set an RTS unit actually needs -- walk, run, block, death
    "sword_shield_walk.fbx":  "HE_sword_walk",
    "sword_shield_run.fbx":   "HE_sword_run",
    "sword_shield_block.fbx": "HE_sword_block",
    "sword_shield_death.fbx": "HE_sword_death",
    "great_sword_walk.fbx":   "HE_twohand_walk",
    # Mixamo's first Great Sword Idle moves the right hand 25 mm across 49 frames --
    # Caleb read that as "the great sword guy doesnt have an animation" and he was
    # right, it is a frozen stance.  This is a second variant to compare.
    "great_sword_idle_b.fbx": "HE_twohand_idle_b",
    # ATTACK VARIANTS.  Forty men swinging in perfect unison is the single thing
    # that reads as cheap in an RTS, so each melee idiom gets several.
    "sword_slash_b.fbx":      "HE_sword_attack_b",
    "sword_slash_c.fbx":      "HE_sword_attack_c",
    "sword_slash_d.fbx":      "HE_sword_attack_d",
    "sword_attack_b.fbx":     "HE_sword_attack_e",
    "great_sword_slash_b.fbx": "HE_twohand_attack_b",
    "great_sword_slash_c.fbx": "HE_twohand_attack_c",
    # the POLEARM thrust: Mixamo has no spear clip, but `Bayonet Stab` is exactly a
    # long-tip thrust delivered from a rifle carry, which is Caleb's carry rule
    "polearm_thrust.fbx":     "HE_polearm_thrust",
    # the archer's release
    "bow_loose.fbx":          "HE_bow_loose",
}


def channelbags(act):
    for layer in act.layers:
        for strip in layer.strips:
            for cb in getattr(strip, "channelbags", []):
                yield cb


def bone_of(fc):
    return fc.data_path.split('"')[1] if 'pose.bones["' in fc.data_path else None


def fix_hips(act, scale=0.01):
    """Mixamo hips translation arrives in the SOURCE RIG'S CENTIMETRES.

    Measured: imported raw, `HE_sword_idle` put the hips at world z **-15.11 m**
    -- underground -- and `HE_twohand_attack` displaced them 14.27 m across the
    clip.  The rotation channels are unit-agnostic and perfectly fine; it is only
    the hips LOCATION that carries units.  So scale it to metres, then pin the
    axis that travels and keep the other two, which are the sway and the bob.

    Which axis travels is measured per clip, not assumed -- across these six it is
    Hips[2] on three, Hips[0] on two and Hips[1] on one.
    """
    hips = [fc for cb in channelbags(act) for fc in cb.fcurves
            if bone_of(fc) == "mixamorig:Hips" and fc.data_path.endswith(".location")
            and fc.keyframe_points]
    if not hips:
        return None, 0.0
    for fc in hips:
        for kp in fc.keyframe_points:
            kp.co[1] *= scale
            kp.handle_left[1] *= scale
            kp.handle_right[1] *= scale
        fc.update()

    def rng(fc):
        v = [kp.co[1] for kp in fc.keyframe_points]
        return max(v) - min(v)

    fc = max(hips, key=rng)
    travelled = rng(fc)
    base = fc.keyframe_points[0].co[1]
    for kp in fc.keyframe_points:
        d = kp.co[1] - base
        kp.co[1] = base
        kp.handle_left[1] -= d
        kp.handle_right[1] -= d
    fc.update()
    return fc.array_index, travelled


def main():
    bpy.ops.wm.open_mainfile(filepath=BLEND)
    rig = bpy.data.objects["PSXRig_spearman"]
    ours = {b.name for b in rig.data.bones}

    rows = []
    for fname, newname in CLIPS.items():
        path = os.path.join(SRC, fname)
        if not os.path.exists(path):
            print("  MISSING", fname); continue
        if newname in bpy.data.actions:
            bpy.data.actions.remove(bpy.data.actions[newname])   # re-runnable

        before_obj = set(bpy.data.objects)
        before_act = set(bpy.data.actions)
        bpy.ops.import_scene.fbx(filepath=path)
        new_acts = [a for a in bpy.data.actions if a not in before_act]
        new_objs = [o for o in bpy.data.objects if o not in before_obj]
        assert len(new_acts) == 1, "%s brought %d actions" % (fname, len(new_acts))
        act = new_acts[0]
        act.name = newname
        act.use_fake_user = True

        # drop channels for bones this rig does not have -- Mixamo's skeleton is a
        # SUPERSET, so these are extra fingers/toes, not a mismatch to solve
        dropped = set()
        for cb in channelbags(act):
            for fc in list(cb.fcurves):
                b = bone_of(fc)
                if b is not None and b not in ours:
                    dropped.add(b)
                    cb.fcurves.remove(fc)
        idx, travelled = fix_hips(act)
        kept = {bone_of(fc) for cb in channelbags(act) for fc in cb.fcurves}
        kept.discard(None)

        for o in new_objs:                      # the imported rig/mesh is scaffolding
            bpy.data.objects.remove(o, do_unlink=True)

        f0, f1 = act.frame_range
        rows.append((newname, fname, int(f1 - f0) + 1, len(kept), len(dropped),
                     idx, travelled))

    for nm, src, frames, kept, dropped, idx, tr in rows:
        print("  %-20s <- %-24s %3d frames, %2d bones kept, %2d dropped, "
              "hips scaled to m, Hips[%s] travel %.2f m pinned"
              % (nm, src, frames, kept, dropped, idx, tr))
    for me in list(bpy.data.meshes):
        if me.users == 0:
            bpy.data.meshes.remove(me)
    for a in list(bpy.data.armatures):
        if a.users == 0:
            bpy.data.armatures.remove(a)
    bpy.ops.wm.save_as_mainfile(filepath=BLEND)
    print("[saved] %d Mixamo clips, 0 retargeting (mixamorig names, superset skeleton)"
          % len(rows))


main()
