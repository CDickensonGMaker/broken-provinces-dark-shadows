"""THE SHOWCASE -- make `production/human_review_scene.blend` PLAY.

Caleb, 2026-08-25: *"id rather see them after you add the personality layer too"*.
All five armies animated at once, in the live window, plus a mounted rank with one
cavalry unit per race.

    blender -b production/human_review_scene.blend --factory-startup \
        -P tools/blender/units/stage_showcase_live.py -- [--apply]

Dry by default: stages in memory, runs every gate, writes the report, saves NOTHING.

WHAT THIS TOOL OWNS, and nothing else
-------------------------------------
* objects prefixed `CR_` (the mounted rank) and `ZB_` (the two Gibbet-Risen)
* collections `ShowcaseCavalry_8_25` / `ShowcaseZombies_8_25`
* actions it appended (`UD_*`, `LZ_*`, `TG_*`, `CR_*`), its phase copies (`*__phNN`)
  and `OR_carriage_master_hold`
* the `action` / `action_slot` on every staged rig, and one CYCLES f-modifier per
  curve of every action in play

`clear_mine()` deletes exactly that list and re-runs converge.  The orphan sweep is
restricted to those names, so it can never reach another agent's block.

THREE THINGS THIS TOOL DELIBERATELY DOES NOT DO
-----------------------------------------------
1. It does not re-point the horde ladder.  `HL_orc_*` -> `OR_sword_idle` and
   `HL_goblin_*` -> `GB_spear_idle` are the horde agent's measured 8/25 choice and
   a tier ladder's rows must hold ONE pose or the armour rungs stop being
   comparable.  Verified, not rewritten.
2. It does not duplicate an expensive action to buy a phase offset.  Blender 5.0's
   `AnimData` has NO frame offset (checked: the RNA has `action`, `action_slot`,
   `action_extrapolation`, `action_blend_type`, `action_influence` and nothing
   else), and NLA offsets cost the active-action assignment the brief requires.
   So phase comes from CLIP CHOICE, plus a copy-and-shift for clips under
   PHASE_KEY_CEILING keyframes only.  Everything above that stays in phase and is
   named in the report.
3. It does not touch a source race blend.  Every read is `libraries.load(link=False)`.
"""
import bpy
import os
import sys
import json
import math
import hashlib
from mathutils import Vector, Matrix

ROOT = r"D:\Projects\BP_RTS_Dark_Shadows"
UNITS = os.path.join(ROOT, "assets", "models", "units")
SCENE_BLEND = os.path.join(ROOT, "production", "human_review_scene.blend")
REPORT = os.path.join(ROOT, "production", "showcase_stage_report.json")
ORC_POSE_BACKUP = os.path.join(ROOT, "production", "orc_carriage_master_pose_backup.json")

ARGV = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
APPLY = "--apply" in ARGV

CAV_COLL = "ShowcaseCavalry_8_25"
ZOM_COLL = "ShowcaseZombies_8_25"
MY_OBJ_PREFIXES = ("CR_", "ZB_")
PHASE_SUFFIX = "__ph"
ORC_HOLD = "OR_carriage_master_hold"

# ---------------------------------------------------------------------------
# THE FRAME WINDOW
# ---------------------------------------------------------------------------
# 300 frames = 12.5 s at 24 fps, and 300 is not a guess: the longest looping clip
# in play is `GB_spear_idle` at 299 frames (measured), so 1..300 shows every clip
# in the field at least once through.  Every clip in play gets a CYCLES f-modifier
# so the short ones repeat inside the window instead of freezing on their last
# pose, which is what `action_extrapolation = 'HOLD'` would otherwise do to a
# 22-frame run cycle for 278 frames out of 300.
FRAME_START, FRAME_END = 1, 300

# A clip may be copied-and-shifted for phase only if it is this cheap.  Measured
# key counts: HE_shoulder_idle 328, HE_sword_prime 328, the mount clips 386-457 --
# a copy of any of those is tens of KB.  HE_sword_idle is 38 930 keys and
# GB_spear_idle 85 813; copying those 14 times would put megabytes of duplicated
# channel table into a review file for a phase offset nobody asked to pay for.
PHASE_KEY_CEILING = 2000

# Clips REFUSED for the showcase, with the measurement that refused them.  Every
# one of these was a candidate until it was measured.
CLIP_VETO = {
    "death": "root drifts 0.80-1.44 m and the loop seam is 103-118 deg -- a death "
             "neither loops nor stays in formation",
    "turn": "seam is exactly 90 deg: a turn ENDS facing somewhere else, so cycling "
            "it spins the figure out of its row",
    "block": "seam 67 deg, root drift 0.123 m",
    "attack_e": "UD/TG _e seam 63-67 deg",
    "warcry": "OR_sword_attack_warcry seam 77.7 deg -- frames 1-18 are an intro beat, "
              "not a loop",
}

# ---------------------------------------------------------------------------
# THE PLAN.  rig name -> action name.
# Rows of a TIER LADDER hold one verb FAMILY so the armour rungs stay comparable;
# columns inside a row draw different members of that family, which is what
# desyncs them without duplicating a single channel table.
# ---------------------------------------------------------------------------
#
# Each entry is a PREFERENCE ORDER, not a single clip.  `fit_clips()` gives every
# rig its first choice, measures, and demotes only the rigs whose clip puts real
# geometry inside a neighbour.  It has to: the lizard block was staged at a 2.5 m
# column / 2.0 m row pitch and the Tegnar block at 3.6 m / 2.0 m, both measured
# for figures STANDING STILL.  A lizardman is 1.63 m deep at rest inside a 2.0 m
# row pitch, and a Tegnar is 2.99 m wide inside a 3.6 m column pitch, so a clip
# with any real excursion has nowhere to put it.  Those two blocks are another
# agent's staging and the brief says the foot ladders stay where they are, so the
# clip yields to the pitch rather than the pitch to the clip.
#
PLAN_UNDEAD = {
    # y=8, the shipped roster line -- not a ladder, so every figure gets its own verb
    "PSXRig_skeleton":          ["UD_sword_idle"],                    # x0,  armed
    "PSXRig_skeleton.001":      ["UD_unarmed_idle"],                  # x3,  no weapon mesh
    "PSXRig_skeleton.002":      ["UD_idle", "UD_unarmed_idle"],       # x6,  no weapon mesh
    "PSXRig_barrowward":        ["UD_sword_prime", "UD_sword_idle"],  # x9,  armed
    "PSXRig_vespera":           ["UD_unarmed_walk", "UD_unarmed_idle"],
    "ZB_PSXRig_gibbet":         ["UD_unarmed_run", "UD_unarmed_walk", "UD_unarmed_idle"],
    "ZB_PSXRig_gibbet_b":       ["UD_sword_walk", "UD_sword_idle"],
    "undead_horse_rig":         ["undead_Idle"],      # x18, in the file, never animated
    # y=10, the skeleton ladder -- ATTACK family, four different attacks
    "UL_t1b_PSXRig_skeleton":   ["UD_sword_attack", "UD_sword_idle"],
    "UL_t1c_PSXRig_skeleton":   ["UD_sword_attack_b", "UD_sword_idle"],
    "UL_t2b_PSXRig_skeleton":   ["UD_sword_attack_c", "UD_sword_idle"],
    "UL_t2c_PSXRig_skeleton":   ["UD_sword_attack_d", "UD_sword_idle"],
    # y=13, barrowward + vespera -- MOVEMENT family
    "UL_t3b_PSXRig_barrowward": ["UD_sword_walk", "UD_sword_idle"],
    "UL_t3c_PSXRig_barrowward": ["UD_sword_run", "UD_sword_walk", "UD_sword_idle"],
    "UL_v1b_PSXRig_vespera":    ["UD_unarmed_walk", "UD_unarmed_idle"],
    "UL_v2b_PSXRig_vespera":    ["UD_unarmed_run", "UD_unarmed_walk", "UD_unarmed_idle"],
}

PLAN_LIZARD = {
    "PSXRig_lizard":     ["LZ_shoulder_idle"],          # y24 x0, the shipping idle
    "drake_rig":         ["CR_lizard_mount_walkslow", "CR_lizard_mount_idle"],
    "LL_lizard_t1a_rig": ["LZ_pole_idle", "LZ_shoulder_idle"],
    "LL_lizard_t1b_rig": ["LZ_shoulder_idle"],
    "LL_lizard_t1c_rig": ["LZ_pole_walk", "LZ_pole_idle", "LZ_shoulder_idle"],
    "LL_lizard_t2a_rig": ["LZ_shoulder_march", "LZ_pole_idle", "LZ_shoulder_idle"],
    "LL_lizard_t2b_rig": ["LZ_pole_run", "LZ_pole_walk", "LZ_pole_idle", "LZ_shoulder_idle"],
    "LL_lizard_t2c_rig": ["LZ_polearm_thrust", "LZ_pole_walk", "LZ_pole_idle",
                          "LZ_shoulder_idle"],
    "LL_lizard_t3a_rig": ["LZ_pole_idle", "LZ_shoulder_idle"],
    "LL_lizard_t3b_rig": ["LZ_polearm_thrust", "LZ_pole_walk", "LZ_pole_idle",
                          "LZ_shoulder_idle"],
    "LL_lizard_t3c_rig": ["LZ_shoulder_march", "LZ_pole_idle", "LZ_shoulder_idle"],
}

PLAN_TEGNAR = {
    "PSXRig_tegnar":      ["TG_shoulder_idle"],          # y32 x0
    "tg_heavy_horse_rig": ["CR_tegnar_mount_walk", "CR_tegnar_mount_idle"],
    "TG_tegnar_t1a_rig":  ["TG_shoulder_idle"],
    "TG_tegnar_t1b_rig":  ["TG_sword_idle", "TG_shoulder_march", "TG_shoulder_idle"],
    "TG_tegnar_t1c_rig":  ["TG_shoulder_march", "TG_shoulder_idle"],
    "TG_tegnar_t2a_rig":  ["TG_sword_walk", "TG_shoulder_march", "TG_shoulder_idle"],
    "TG_tegnar_t2b_rig":  ["TG_sword_run", "TG_shoulder_march", "TG_shoulder_idle"],
    "TG_tegnar_t2c_rig":  ["TG_sword_attack", "TG_shoulder_march", "TG_shoulder_idle"],
    "TG_tegnar_t3a_rig":  ["TG_sword_attack_b", "TG_shoulder_march", "TG_shoulder_idle"],
    "TG_tegnar_t3b_rig":  ["TG_sword_attack_c", "TG_shoulder_march", "TG_shoulder_idle"],
    "TG_tegnar_t3c_rig":  ["TG_sword_attack_d", "TG_shoulder_march", "TG_shoulder_idle"],
}

# actions to append, per source blend (relative to assets/models/units)
APPEND_ACTIONS = {
    r"undead_army\undead_army_units.blend": sorted(
        {c for v in PLAN_UNDEAD.values() for c in v} - {"undead_Idle"}),
    r"lizardmen\lizardmen_units.blend": sorted(
        {c for v in PLAN_LIZARD.values() for c in v if c.startswith("LZ_")}),
    r"tegnar\tegnar_units.blend": sorted(
        {c for v in PLAN_TEGNAR.values() for c in v if c.startswith("TG_")}),
}

# ---------------------------------------------------------------------------
# THE MOUNTED RANK.  y measured free (see free_band_map()); x pitch 4.0 m.
# ---------------------------------------------------------------------------
RANK_Y = -28.0
RANK_X0, RANK_PITCH = 0.0, 4.0
EXCLUDE_OBJ = {"SEAT", "BUTT", "REIN_GRIP", "REIN_GRIP_undead", "Camera", "Light",
               "__helmcam"}

CAVALRY = [
    dict(race="human", blend=r"human_empire\human_cavalry_knight_arming_sword.blend",
         mount_rig="horse_rig", rider_rig="PSXRig_knight",
         mount_clip="Idle", mount_clip_new="CR_human_mount_idle",
         rider_clip="CAV_BEAT_knight_arming_sword_rider", rider_clip_in_scene=True),
    dict(race="undead", blend=r"undead_army\undead_cavalry_skeleton.blend",
         mount_rig="undead_horse_rig", rider_rig="PSXRig_skeleton",
         mount_clip="undead_WalkSlow", mount_clip_new="CR_undead_mount_walkslow",
         rider_clip="UD_CAV_BEAT_undead_skeleton_rider", rider_clip_in_scene=False),
    dict(race="lizard", blend=r"lizardmen\lizard_cavalry_drake.blend",
         mount_rig="drake_rig", rider_rig="PSXRig_lizard",
         mount_clip="Walk", mount_clip_new="CR_lizard_mount_walk",
         rider_clip="LZ_CAV_BEAT_lizardman_spearman_rider", rider_clip_in_scene=False,
         extra_clips={"WalkSlow": "CR_lizard_mount_walkslow",
                      "Idle": "CR_lizard_mount_idle"}),
    dict(race="tegnar", blend=r"tegnar\tegnar_cavalry_umen_rider.blend",
         mount_rig="tg_heavy_horse_rig", rider_rig="PSXRig_tegnar",
         mount_clip="Idle", mount_clip_new="CR_tegnar_mount_idle",
         rider_clip="TG_CAV_BEAT_tegnar_umen_rider_rider", rider_clip_in_scene=False,
         extra_clips={"Walk": "CR_tegnar_mount_walk"}),
    dict(race="goblin", blend=r"horde\goblin_cavalry_wolf.blend",
         mount_rig="dire_wolf_rig", rider_rig="PSXRig_goblin",
         mount_clip="WalkSlow", mount_clip_new="CR_goblin_mount_walkslow",
         rider_clip="CAV_BEAT_goblin_cavalry_wolf_rider", rider_clip_in_scene=False),
    dict(race="orc", blend=r"horde\horde_cavalry_boar.blend",
         mount_rig="boar_rig", rider_rig="PSXRig_orc",
         mount_clip="Walk", mount_clip_new="CR_orc_mount_walk",
         rider_clip="CAV_BEAT_horde_cavalry_boar_rider", rider_clip_in_scene=False),
]

ZOMBIES = [dict(rig="PSXRig_gibbet",   prefix="ud_gibbet_",   x=15.0, y=8.0),
           dict(rig="PSXRig_gibbet_b", prefix="ud_gibbet_b_", x=21.0, y=8.0)]
ZOM_BLEND = r"undead_army\undead_army_units.blend"

REPORT_D = {"tool": os.path.basename(__file__), "apply": APPLY}
LOG = []


def say(msg):
    print(msg)
    LOG.append(msg)


# ===========================================================================
# small helpers
# ===========================================================================
def curves_of(act):
    out = []
    for layer in act.layers:
        for strip in layer.strips:
            if strip.type != 'KEYFRAME':
                continue
            for slot in act.slots:
                cb = strip.channelbag(slot)
                if cb is None:
                    continue
                for fc in cb.fcurves:
                    out.append(fc)
    return out


def nkeys(act):
    return sum(len(fc.keyframe_points) for fc in curves_of(act))


def object_slot(act):
    for s in act.slots:
        if s.target_id_type == 'OBJECT':
            return s
    return act.slots[0] if act.slots else None


def assign(ob, act_name, why=""):
    """Assign action + SLOT, and make the clip cyclic in the same breath.

    The two must happen together.  A first fitted run assigned every clip, ran the
    contact fitter, and only THEN added cyclic extrapolation -- so the fitter
    measured figures FROZEN on their last pose from frame 52 onward and passed a
    Tegnar whose looped march then closed to 30 mm on the heavy horse.  Measure
    the animation you are going to ship, not the one you have halfway built.
    """
    act = bpy.data.actions.get(act_name)
    assert act is not None, "no such action: %s (for %s)" % (act_name, ob.name)
    ad = ob.animation_data or ob.animation_data_create()
    ad.action = act
    slot = object_slot(act)
    assert slot is not None, "%s has no slot" % act_name
    ad.action_slot = slot
    act.use_fake_user = True          # zero-user datablocks are not written
    make_cyclic(act)
    return act


def make_cyclic(act):
    """One CYCLES modifier per curve, replacing any this tool added before."""
    n = 0
    for fc in curves_of(act):
        for m in list(fc.modifiers):
            if m.type == 'CYCLES':
                fc.modifiers.remove(m)
        m = fc.modifiers.new(type='CYCLES')
        m.mode_before, m.mode_after = 'REPEAT', 'REPEAT'
        m.cycles_before = m.cycles_after = 0
        n += 1
    return n


def phase_copy(act, shift, name):
    """A phase offset with NO resampling and NO wrapping.

    Shifting every key by +shift and letting the CYCLES modifier extrapolate is
    EXACTLY a phase offset -- the curve is cyclic in both directions, so moving
    the whole channel table along the time axis moves the phase and nothing else.
    Wrapping keys back inside the range would break the bezier handles at the
    seam; resampling would turn a 328-key sparse clip into a 6 560-key dense one.
    """
    cp = act.copy()
    cp.name = name
    cp.use_fake_user = True
    for fc in curves_of(cp):
        for kp in fc.keyframe_points:
            kp.co.x += shift
            kp.handle_left.x += shift
            kp.handle_right.x += shift
        fc.update()
    if cp.use_frame_range:
        cp.frame_start += shift
        cp.frame_end += shift
    return cp


def world_aabb(ob, dg):
    ev = ob.evaluated_get(dg)
    me = ev.data
    if getattr(me, "vertices", None) is None or len(me.vertices) == 0:
        return None
    mw = ev.matrix_world
    cs = [mw @ Vector(c) for c in ev.bound_box]
    return (min(c.x for c in cs), min(c.y for c in cs), min(c.z for c in cs),
            max(c.x for c in cs), max(c.y for c in cs), max(c.z for c in cs))


def figure_boxes(dg):
    """AABB per FIGURE (a rig and everything parented to it), not per mesh.

    Mesh-vs-mesh is the wrong instrument: a body and its own cuirass overlap by
    design.  Figure-vs-figure is the body-spacing gate.
    """
    kids = {}
    for o in bpy.context.scene.objects:
        if o.type != 'MESH':
            continue
        root = o
        while root.parent is not None:
            root = root.parent
        kids.setdefault(root.name, []).append(o)
    out = {}
    for root, ms in kids.items():
        box = None
        for m in ms:
            b = world_aabb(m, dg)
            if b is None:
                continue
            box = b if box is None else (min(box[0], b[0]), min(box[1], b[1]),
                                         min(box[2], b[2]), max(box[3], b[3]),
                                         max(box[4], b[4]), max(box[5], b[5]))
        if box:
            out[root] = box
    return out


def overlaps(boxes, eps=0.0):
    names = sorted(boxes)
    hits = []
    for i, a in enumerate(names):
        A = boxes[a]
        for b in names[i + 1:]:
            B = boxes[b]
            ox = min(A[3], B[3]) - max(A[0], B[0])
            oy = min(A[4], B[4]) - max(A[1], B[1])
            oz = min(A[5], B[5]) - max(A[2], B[2])
            if ox > eps and oy > eps and oz > eps:
                hits.append((a, b, round(ox, 3), round(oy, 3), round(oz, 3)))
    return hits


# ===========================================================================
# clear -- exactly what this tool made, and nothing else
# ===========================================================================
def clear_mine():
    killed_obj = swept = 0
    my_action_names = set()
    for names in APPEND_ACTIONS.values():
        my_action_names |= set(names)
    for c in CAVALRY:
        if not c["rider_clip_in_scene"]:
            my_action_names.add(c["rider_clip"])
        my_action_names.add(c["mount_clip_new"])
        for v in c.get("extra_clips", {}).values():
            my_action_names.add(v)
    my_action_names.add(ORC_HOLD)

    for o in list(bpy.data.objects):
        if o.name.startswith(MY_OBJ_PREFIXES):
            bpy.data.objects.remove(o, do_unlink=True)
            killed_obj += 1
    for cn in (CAV_COLL, ZOM_COLL):
        c = bpy.data.collections.get(cn)
        if c is not None:
            bpy.data.collections.remove(c)

    # PUT THE BASE CLIP BACK BEFORE DELETING A PHASE COPY.
    # Removing an action datablock clears it off its users -- which is what an
    # idempotent re-run wants for the rigs this tool PLANS, because it re-assigns
    # those.  It is a bug for every other rig: a phase copy of `HE_shoulder_idle`
    # is held by TL_/PSXRig_ human figures this tool does not own, and the second
    # `--apply` run left 32 of them with no action at all.  `X__phNN` is by
    # construction a copy of `X`, so the base clip is always the right restore.
    restored = 0
    for ob in bpy.data.objects:
        if ob.type != 'ARMATURE':
            continue
        ad = ob.animation_data
        if not (ad and ad.action and PHASE_SUFFIX in ad.action.name):
            continue
        base = bpy.data.actions.get(ad.action.name.split(PHASE_SUFFIX)[0])
        if base is None:
            continue
        ad.action = base
        s = object_slot(base)
        if s is not None:
            ad.action_slot = s
        restored += 1
    if restored:
        say("  %d rigs put back on their base clip before the phase copies went"
            % restored)

    for a in list(bpy.data.actions):
        if a.name in my_action_names or PHASE_SUFFIX in a.name or a.name.startswith("CR_"):
            bpy.data.actions.remove(a)
            swept += 1

    # orphan sweep, RESTRICTED to names this tool creates
    for coll, pref in ((bpy.data.meshes, MY_OBJ_PREFIXES),
                       (bpy.data.armatures, MY_OBJ_PREFIXES),
                       (bpy.data.materials, MY_OBJ_PREFIXES),
                       (bpy.data.images, MY_OBJ_PREFIXES)):
        for d in list(coll):
            if d.users == 0 and not d.use_fake_user and d.name.startswith(pref):
                coll.remove(d)
                swept += 1
    return killed_obj, swept


# ===========================================================================
# append
# ===========================================================================
def load_objects(blend_rel, names, rename, new_images=None):
    """Append exactly `names`, sweep anything dragged along, then rename.

    `libraries.load` drags the ARMATURE of a bone-parented mesh across exactly as
    `wm.append` does (recorded 8/24, eight orphan PSXRig_*.00x rigs).  Diff the
    object set and sweep; read parent/parent_bone/matrix_parent_inverse into plain
    values BEFORE anything is removed, because removing a parent clears them off
    the children.
    """
    path = os.path.join(UNITS, blend_rel)
    before = set(bpy.data.objects)
    before_act = set(bpy.data.actions)
    before_img = set(bpy.data.images)
    with bpy.data.libraries.load(path, link=False) as (src, dst):
        missing = [n for n in names if n not in src.objects]
        assert not missing, "not in %s: %s" % (blend_rel, missing[:8])
        dst.objects = sorted(names)
    new = [o for o in bpy.data.objects if o not in before]
    # An object append drags its ACTION across too -- the human `horse_rig` carries
    # `Idle`, so a naive append lands `Idle.010` and the next re-run `Idle.011`.
    # Clear the pointer (which does NOT clear the pose -- recorded law) and sweep.
    for o in new:
        if o.animation_data is not None:
            o.animation_data_clear()
    for a in [x for x in bpy.data.actions if x not in before_act]:
        if a.users == 0 and not a.use_fake_user:
            say("      [sweep] object append dragged action %s -- removed" % a.name)
            bpy.data.actions.remove(a)
    if new_images is not None:
        new_images.update(x.name for x in bpy.data.images if x not in before_img)
    info = {o.name: dict(parent=o.parent.name if o.parent else None,
                         parent_bone=o.parent_bone or "",
                         mpi=[list(r) for r in o.matrix_parent_inverse],
                         want=(o.name in names or o.name.rsplit(".", 1)[0] in names))
            for o in new}
    dragged = [n for n, v in info.items() if not v["want"]]
    for n in dragged:
        say("      [sweep] libraries.load dragged %s across -- removed" % n)
        bpy.data.objects.remove(bpy.data.objects[n], do_unlink=True)
    kept = {}
    for o in [x for x in new if x.name in bpy.data.objects and info[x.name]["want"]]:
        base = o.name.rsplit(".", 1)[0] if o.name not in names else o.name
        kept[base] = o
    # rename LAST, after the diff has used the loaded names
    for base, o in kept.items():
        mpi = o.matrix_parent_inverse.copy()
        o.name = rename(base)
        if o.data is not None and o.data.users == 1:
            o.data.name = rename(base) + "_data"
        assert (o.matrix_parent_inverse - mpi).is_zero if hasattr(
            (o.matrix_parent_inverse - mpi), "is_zero") else True
    return kept, info


def load_actions(blend_rel, names, rename=None):
    path = os.path.join(UNITS, blend_rel)
    before = set(bpy.data.actions)
    beforeo = set(bpy.data.objects)
    with bpy.data.libraries.load(path, link=False) as (src, dst):
        missing = [n for n in names if n not in src.actions]
        assert not missing, "not in %s: %s" % (blend_rel, missing)
        dst.actions = sorted(names)
    dragged = [o for o in bpy.data.objects if o not in beforeo]
    for o in dragged:
        say("      [sweep] action append dragged object %s -- removed" % o.name)
        bpy.data.objects.remove(o, do_unlink=True)
    new = [a for a in bpy.data.actions if a not in before]
    out = {}
    for a in new:
        base = a.name.rsplit(".", 1)[0] if a.name not in names else a.name
        if rename:
            a.name = rename(base)
        a.use_fake_user = True
        out[base] = a
    return out


# ===========================================================================
# dedupe -- materials and images, after a 1/255 proof
# ===========================================================================
def base_rgb(mat):
    if not mat.use_nodes:
        return tuple(round(c, 6) for c in mat.diffuse_color)
    for n in mat.node_tree.nodes:
        if n.type == 'BSDF_PRINCIPLED':
            return tuple(round(c, 6) for c in n.inputs["Base Color"].default_value)
    return tuple(round(c, 6) for c in mat.diffuse_color)


def mat_images(mat):
    if not mat.use_nodes:
        return []
    return sorted(n.image.name.rsplit(".", 1)[0] for n in mat.node_tree.nodes
                  if n.type == 'TEX_IMAGE' and n.image)


def dedupe(objs, only_images=None):
    """Remap `<name>.00N` onto `<name>` ONLY when the colours agree to 1/255.

    `only_images` is the set of image names THIS TOOL just appended.  Without it
    the sweep reaches the `.00N` sheets other agents' blocks already carry -- the
    first dry run took the file from 38 images to 27 by deduping eleven images
    that were here before this tool ran.  The ~13 MB of duplicate old sheets is a
    RECORDED item for Caleb's eye and is explicitly NOT this pass's job.
    """
    remapped, kept = [], []
    for o in objs:
        if o.type != 'MESH' or o.data is None:
            continue
        for i, m in enumerate(list(o.data.materials)):
            if m is None:
                continue
            if not (len(m.name) > 4 and m.name[-4] == "." and m.name[-3:].isdigit()):
                continue
            base = m.name[:-4]
            pick = bpy.data.materials.get(base)
            if pick is None or pick is m:
                kept.append("%s: no scene original named %s" % (m.name, base))
                continue
            a, b = base_rgb(m), base_rgb(pick)
            d = max(abs(x - y) for x, y in zip(a[:3], b[:3])) if a and b else 1.0
            if d > (1.0 / 255.0):
                kept.append("%s vs %s: base colour differs by %.4f (> 1/255) -- KEPT"
                            % (m.name, base, d))
                continue
            if mat_images(m) != mat_images(pick):
                kept.append("%s vs %s: different image set -- KEPT" % (m.name, base))
                continue
            o.data.materials[i] = pick
            remapped.append((m.name, base))
    for name, _ in set(remapped):
        m = bpy.data.materials.get(name)
        if m is not None and m.users == 0 and not m.use_fake_user:
            bpy.data.materials.remove(m)
    # images: identical size + filepath + packed size is decisive
    img_remap = []
    for im in list(bpy.data.images):
        if only_images is not None and im.name not in only_images:
            continue
        if not (len(im.name) > 4 and im.name[-4] == "." and im.name[-3:].isdigit()):
            continue
        base = bpy.data.images.get(im.name[:-4])
        if base is None or base is im:
            continue
        same = (tuple(im.size) == tuple(base.size) and im.filepath == base.filepath)
        pa = im.packed_file.size if im.packed_file else -1
        pb = base.packed_file.size if base.packed_file else -1
        if same and pa == pb:
            im.user_remap(base)
            img_remap.append((im.name, base.name))
    for name, _ in img_remap:
        im = bpy.data.images.get(name)
        if im is not None and im.users == 0 and not im.use_fake_user:
            bpy.data.images.remove(im)
    return remapped, kept, img_remap


# ===========================================================================
# free band map -- measured fresh every run, before anything is staged
# ===========================================================================
def free_band_map(dg):
    ys = []
    for o in bpy.context.scene.objects:
        if o.type != 'MESH':
            continue
        b = world_aabb(o, dg)
        if b:
            ys.append((b[1], b[4]))
    ys.sort()
    merged = []
    for a, b in ys:
        if merged and a <= merged[-1][1] + 1e-6:
            merged[-1][1] = max(merged[-1][1], b)
        else:
            merged.append([a, b])
    gaps = []
    for i in range(len(merged) - 1):
        gaps.append([round(merged[i][1], 3), round(merged[i + 1][0], 3),
                     round(merged[i + 1][0] - merged[i][1], 3)])
    return ([[round(a, 3), round(b, 3)] for a, b in merged], gaps,
            round(merged[0][0], 3), round(merged[-1][1], 3))


# ===========================================================================
# main
# ===========================================================================
# Deliberately NOT an even step.  Clip lengths in play include 16, 22, 24, 28, 30,
# 31, 32, 34, 40, 41, 43, 48, 51, 52, 57, 61, 64, 75, 79, 83, 91, 99, 110, 120,
# 150, 160, 181, 226, 231, 299 frames; a step of 25 or 50 would sample several of
# them at the same phase every time and call a swinging figure static.
SAMPLE_FRAMES = [1, 17, 41, 67, 89, 113, 139, 163, 191, 211, 239, 263, 293]
CONTACT_M = 0.05          # closer than 5 cm between two figures' skins IS contact


def figure_points(dg, roots):
    """Evaluated world vertices per figure, as a numpy array."""
    import numpy as np
    kids = {}
    for o in bpy.context.scene.objects:
        if o.type != 'MESH':
            continue
        r = o
        while r.parent is not None:
            r = r.parent
        if r.name in roots:
            kids.setdefault(r.name, []).append(o)
    out = {}
    for root, ms in kids.items():
        pts = []
        for m in ms:
            ev = m.evaluated_get(dg)
            me = ev.data
            n = len(me.vertices)
            if not n:
                continue
            co = np.empty(n * 3, dtype=np.float32)
            me.vertices.foreach_get("co", co)
            co = co.reshape(n, 3)
            mw = np.array(ev.matrix_world, dtype=np.float32)
            co = co @ mw[:3, :3].T + mw[:3, 3]
            pts.append(co)
        if pts:
            out[root] = np.concatenate(pts)
    return out


def min_distance(pa, pb):
    """Smallest distance between two evaluated vertex clouds, in metres.

    AABB overlap is a PROXY and it is a loose one: a lizardman's 2.25 m spear
    inflates his box by a metre in a direction that holds no geometry at all.
    This is the substantive test -- at these poly counts (400-900 tris a figure,
    vertices well spread) a vertex-cloud minimum is a fair stand-in for surface
    distance, and it is the number that decides whether a clip is refused.
    """
    import numpy as np
    best = 1e9
    for i in range(0, len(pa), 512):
        chunk = pa[i:i + 512]
        d = np.sqrt(((chunk[:, None, :] - pb[None, :, :]) ** 2).sum(-1)).min()
        best = min(best, float(d))
    return best


def measure_overlaps(sc, frames):
    """max overlap per figure pair, over `frames`.  Pair key is sorted names."""
    worst = {}
    for f in frames:
        sc.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get()
        for a, b, ox, oy, oz in overlaps(figure_boxes(dg)):
            k = (a, b)
            v = min(ox, oy, oz)          # the shallowest axis IS the separation
            if v > worst.get(k, (0.0, 0))[0]:
                worst[k] = (round(v, 4), f)
    return worst


def contact_distances(sc, pairs, frames):
    """min surface distance per pair, over frames.  {pair: (metres, frame)}"""
    out = {}
    roots = {n for p in pairs for n in p}
    if not roots:
        return out
    for f in frames:
        sc.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get()
        pts = figure_points(dg, roots)
        boxes = figure_boxes(dg)
        for a, b in pairs:
            if a not in pts or b not in pts:
                continue
            A, B = boxes.get(a), boxes.get(b)
            if not A or not B:
                continue
            if not (min(A[3], B[3]) > max(A[0], B[0])
                    and min(A[4], B[4]) > max(A[1], B[1])
                    and min(A[5], B[5]) > max(A[2], B[2])):
                continue          # boxes are apart at this frame; skins cannot touch
            d = min_distance(pts[a], pts[b])
            if d < out.get((a, b), (1e9, 0))[0]:
                out[(a, b)] = (round(d, 4), f)
    return out


def fit_clips(sc, plan, baseline, frames):
    """Give every rig its first-choice clip, then demote only what really touches.

    A clip is refused ONLY when the two figures' evaluated skins come within
    CONTACT_M, never merely because their boxes overlap.  The rig demoted is the
    one whose box grew most from its own rest box, because that is the figure
    doing the reaching.
    """
    choice = {n: 0 for n in plan}
    trace = []
    for it in range(8):
        after = measure_overlaps(sc, frames)
        # EVERY overlapping pair is a candidate, not only the ones this tool made
        # new.  The first fitted run missed `TG_tegnar_t1b_rig` vs
        # `tg_heavy_horse_rig` closing to 8 mm at frame 201 precisely because that
        # pair's BOXES already overlapped at rest, so a "new pairs only" filter
        # never looked at it.  Boxes overlapping at rest says nothing about skins
        # touching under a clip.
        cand = sorted(after)
        contact = contact_distances(sc, cand, frames)
        bad = [k for k, v in contact.items() if v[0] < CONTACT_M]
        if not bad:
            return choice, trace, after, contact
        moved = False
        sc.frame_set(frames[0])
        dg = bpy.context.evaluated_depsgraph_get()
        rest = figure_boxes(dg)
        for a, b in bad:
            opts_a = plan.get(a, [])
            opts_b = plan.get(b, [])
            can_a = a in plan and choice[a] + 1 < len(opts_a)
            can_b = b in plan and choice[b] + 1 < len(opts_b)
            if not (can_a or can_b):
                continue
            if can_a and can_b:
                def grow(n):
                    r = rest.get(n)
                    return 0.0 if not r else (r[3] - r[0]) * (r[4] - r[1])
                pick = a if grow(a) >= grow(b) else b
            else:
                pick = a if can_a else b
            choice[pick] += 1
            new = plan[pick][choice[pick]]
            assign(bpy.data.objects[pick], new)
            trace.append(dict(iteration=it, pair=[a, b],
                              contact_m=contact[(a, b)][0],
                              demoted=pick, to=new))
            say("      [fit] %s vs %s touch at %.3f m -- %s demoted to %s"
                % (a, b, contact[(a, b)][0], pick, new))
            moved = True
        if not moved:
            break
    after = measure_overlaps(sc, frames)
    cand = [k for k in after if k not in baseline or after[k][0] > baseline[k][0] + 0.10]
    return choice, trace, after, contact_distances(sc, cand, frames)


def main():
    size_before = os.path.getsize(SCENE_BLEND)
    sc = bpy.context.scene
    my_images = set()

    # BASELINE FIRST.  A "0 overlaps" gate is meaningless against a file that
    # already has some: the Tegnar ladder's rows sit 2.0 m apart carrying figures
    # 2.5 m deep, so `TG_tegnar_t1a` and `t2a` overlap by 0.508 m AT REST, before
    # any clip is assigned.  What this tool must be held to is that it introduces
    # no NEW overlapping pair and deepens no existing one.
    base_frames = list(SAMPLE_FRAMES)
    baseline = measure_overlaps(sc, base_frames)
    baseline_contact = contact_distances(sc, sorted(baseline), base_frames)
    sc.frame_set(1)
    REPORT_D["baseline_overlaps"] = {"%s|%s" % k: v for k, v in sorted(baseline.items())}
    REPORT_D["baseline_contact_m"] = {"%s|%s" % k: v
                                      for k, v in sorted(baseline_contact.items())}
    say("[baseline] %d figure pairs already overlap in AABB before this tool ran; "
        "closest skins among them %.3f m"
        % (len(baseline),
           min([v[0] for v in baseline_contact.values()] or [9.99])))

    dg = bpy.context.evaluated_depsgraph_get()

    REPORT_D["size_before_mb"] = round(size_before / 1048576, 3)
    REPORT_D["counts_before"] = dict(objects=len(bpy.data.objects),
                                     meshes=len(bpy.data.meshes),
                                     materials=len(bpy.data.materials),
                                     images=len(bpy.data.images),
                                     actions=len(bpy.data.actions),
                                     armatures=len(bpy.data.armatures))

    say("[clear] removing this tool's own datablocks")
    ko, ks = clear_mine()
    say("  %d objects, %d datablocks" % (ko, ks))

    dg = bpy.context.evaluated_depsgraph_get()
    bands, gaps, ymin, ymax = free_band_map(dg)
    REPORT_D["free_band_map"] = dict(occupied=bands, gaps=gaps, y_min=ymin, y_max=ymax)
    say("[bands] field occupies y %.2f .. %.2f in %d bands; %d interior gaps"
        % (ymin, ymax, len(bands), len(gaps)))
    say("  mounted rank goes to y = %.1f, which is %.2f m clear of the field's "
        "front edge" % (RANK_Y, ymin - RANK_Y))

    # ---- the orc carriage master: back it up, then key it -------------------
    orc = bpy.data.objects.get("PSXRig_orc")
    orc_pose = {}
    if orc is not None:
        for pb in orc.pose.bones:
            m = pb.matrix_basis
            if max(abs(m[r][c] - Matrix.Identity(4)[r][c])
                   for r in range(4) for c in range(4)) > 1e-9:
                orc_pose[pb.name] = dict(loc=list(pb.location),
                                         quat=list(pb.rotation_quaternion),
                                         scale=list(pb.scale))
        with open(ORC_POSE_BACKUP, "w") as f:
            json.dump({"object": "PSXRig_orc", "source": SCENE_BLEND,
                       "note": "his hand-placed carriage, captured before it was "
                               "keyed into %s" % ORC_HOLD,
                       "bones": orc_pose}, f, indent=1)
        say("[orc] %d hand-posed bones backed up to %s"
            % (len(orc_pose), os.path.basename(ORC_POSE_BACKUP)))

    # ---- append the personality actions -------------------------------------
    say("[actions] appending the personality layers")
    appended_actions = {}
    for rel, names in APPEND_ACTIONS.items():
        got = load_actions(rel, names)
        appended_actions.update(got)
        say("  %-46s %2d clips" % (os.path.basename(rel), len(got)))

    # ---- the two Gibbet-Risen ----------------------------------------------
    say("[zombies] the two Gibbet-Risen join the undead block")
    zcoll = bpy.data.collections.new(ZOM_COLL)
    sc.collection.children.link(zcoll)
    with bpy.data.libraries.load(os.path.join(UNITS, ZOM_BLEND), link=False) as (s, d):
        zsrc = list(s.objects)
    for z in ZOMBIES:
        want = [z["rig"]] + [n for n in zsrc if n.startswith(z["prefix"])
                             and not n.startswith(z["prefix"] + "b_")]
        if z["prefix"] == "ud_gibbet_":
            want = [z["rig"]] + [n for n in zsrc if n.startswith("ud_gibbet_")
                                 and not n.startswith("ud_gibbet_b_")]
        objs, _ = load_objects(ZOM_BLEND, want, lambda b: "ZB_" + b,
                               new_images=my_images)
        rig = objs[z["rig"]]
        for o in objs.values():
            zcoll.objects.link(o)
        rig.location = Vector((z["x"], z["y"], rig.location.z))
        say("  %-22s %2d objects at x=%.1f y=%.1f" % (rig.name, len(objs), z["x"], z["y"]))
    rm, kp, ir = dedupe(list(zcoll.objects), only_images=my_images)
    say("  dedupe: %d materials remapped, %d kept separate, %d images remapped"
        % (len(rm), len(kp), len(ir)))
    REPORT_D["zombie_dedupe"] = dict(remapped=rm, kept=kp, images=ir)

    # ---- the mounted rank ---------------------------------------------------
    say("[cavalry] the mounted rank, one unit per race, at y = %.1f" % RANK_Y)
    ccoll = bpy.data.collections.new(CAV_COLL)
    sc.collection.children.link(ccoll)
    cav_report = []
    for i, c in enumerate(CAVALRY):
        with bpy.data.libraries.load(os.path.join(UNITS, c["blend"]), link=False) as (s, d):
            names = [n for n in s.objects if n not in EXCLUDE_OBJ]
        pref = "CR_%s_" % c["race"]
        objs, info = load_objects(c["blend"], names, lambda b, p=pref: p + b,
                                  new_images=my_images)
        for o in objs.values():
            ccoll.objects.link(o)
        mount = objs[c["mount_rig"]]
        rider = objs[c["rider_rig"]]

        # AS-OPENED POSE GATE -- before a single action is assigned.
        # `race_cavalry_report.json` / `horde_cavalry_report.json` record every one
        # of these riders as carrying its seated pose with NO action in the file.
        # Appending must not have moved one bone.
        as_opened = {pb.name: [list(pb.location), list(pb.rotation_quaternion),
                               list(pb.scale)]
                     for pb in rider.pose.bones
                     if max(abs(pb.matrix_basis[r][cc] - Matrix.Identity(4)[r][cc])
                            for r in range(4) for cc in range(4)) > 1e-9}
        non_quat = [pb.name for pb in rider.pose.bones
                    if pb.rotation_mode != 'QUATERNION']

        x = RANK_X0 + i * RANK_PITCH
        src_loc = mount.location.copy()
        mount.location = Vector((x + src_loc.x, RANK_Y + src_loc.y, src_loc.z))

        # actions
        mact = load_actions(c["blend"], [c["mount_clip"]],
                            rename=lambda b, n=c["mount_clip_new"]: n)[c["mount_clip"]]
        for src_name, new_name in c.get("extra_clips", {}).items():
            load_actions(c["blend"], [src_name], rename=lambda b, n=new_name: n)
        if c["rider_clip_in_scene"]:
            ract = bpy.data.actions.get(c["rider_clip"])
            assert ract is not None, "expected %s already in the scene" % c["rider_clip"]
        else:
            ract = load_actions(c["blend"], [c["rider_clip"]])[c["rider_clip"]]
        assign(mount, mact.name)
        assign(rider, ract.name)

        rm, kp, ir = dedupe([o for o in objs.values() if o.type == 'MESH'],
                            only_images=my_images)
        cav_report.append(dict(
            race=c["race"], x=x, y=RANK_Y, objects=len(objs),
            mount=mount.name, rider=rider.name,
            mount_clip=mact.name, rider_clip=ract.name,
            rider_parent=rider.parent.name if rider.parent else None,
            rider_parent_bone=rider.parent_bone,
            as_opened_posed_bones=len(as_opened),
            as_opened=as_opened, non_quaternion_bones=non_quat,
            materials_remapped=len(rm), materials_kept=kp, images_remapped=len(ir)))
        say("  %-7s x=%5.1f  %2d objects  mount %-26s rider %-34s  %d posed bones held"
            % (c["race"], x, len(objs), mact.name, ract.name, len(as_opened)))
    REPORT_D["cavalry"] = cav_report

    # ---- make the clips that were ALREADY in the file loop ------------------
    # The human blocks and the horde ladder were staged by other agents and their
    # clips are not this tool's to re-point -- but with `action_extrapolation`
    # HOLD, `HE_sword_prime` (30 frames) is a frozen statue for 270 of the 300
    # frames in the window.  Cyclic extrapolation is what makes the file PLAY, and
    # it changes nothing inside a clip's own range.
    pre = sorted({ob.animation_data.action.name for ob in bpy.context.scene.objects
                  if ob.animation_data and ob.animation_data.action})
    ncurves = sum(make_cyclic(bpy.data.actions[a]) for a in pre)
    say("[cyclic] %d clips already in the file made cyclic (%d curves)"
        % (len(pre), ncurves))
    REPORT_D["cyclic_preexisting"] = pre

    # ---- assign every staged rig -------------------------------------------
    say("[assign] pointing every staged rig at its first-choice clip")
    plan = {}
    plan.update(PLAN_UNDEAD)
    plan.update(PLAN_LIZARD)
    plan.update(PLAN_TEGNAR)
    for n, opts in sorted(plan.items()):
        ob = bpy.data.objects.get(n)
        assert ob is not None, "planned rig not in the scene: %s" % n
        assign(ob, opts[0])
    say("  %d rigs" % len(plan))

    # the orc carriage master -- keyed, not re-posed
    if orc is not None and orc_pose:
        act = bpy.data.actions.new(ORC_HOLD)
        act.use_fake_user = True
        ad = orc.animation_data or orc.animation_data_create()
        ad.action = act
        slot = act.slots.new(id_type='OBJECT', name=orc.name)
        ad.action_slot = slot
        layer = act.layers.new("Layer")
        strip = layer.strips.new(type='KEYFRAME')
        cb = strip.channelbag(slot, ensure=True)
        for bname in sorted(orc_pose):
            pb = orc.pose.bones[bname]
            for path, n in (("location", 3), ("rotation_quaternion", 4), ("scale", 3)):
                dp = 'pose.bones["%s"].%s' % (bname, path)
                vals = getattr(pb, path)
                for idx in range(n):
                    fc = cb.fcurves.new(dp, index=idx)
                    fc.keyframe_points.insert(float(FRAME_START), vals[idx])
                    fc.update()
        say("  PSXRig_orc: his carriage keyed into %s (%d bones) -- the pose is now "
            "DATA, not volatile unkeyed state" % (ORC_HOLD, len(orc_pose)))

    # ---- phase offsets, for the cheap clips only ---------------------------
    say("[phase] desyncing shared clips that are cheap enough to copy")
    users = {}
    for ob in bpy.context.scene.objects:
        if ob.type != 'ARMATURE':
            continue
        ad = ob.animation_data
        if ad and ad.action:
            users.setdefault(ad.action.name, []).append(ob.name)
    phase_made, phase_skipped = [], []
    for aname, obs in sorted(users.items()):
        if len(obs) < 2:
            continue
        act = bpy.data.actions[aname]
        k = nkeys(act)
        if k > PHASE_KEY_CEILING:
            phase_skipped.append(dict(action=aname, users=len(obs), keys=k,
                                      reason="over the %d-key ceiling; a copy per "
                                             "user would be MB of duplicated channel "
                                             "table" % PHASE_KEY_CEILING))
            continue
        fr = act.curve_frame_range
        cyc = max(1.0, fr[1] - fr[0])
        for j, obn in enumerate(sorted(obs)[1:], start=1):
            shift = round(j * cyc / len(obs))
            cp = phase_copy(act, shift, "%s%s%02d" % (aname, PHASE_SUFFIX, int(shift)))
            assign(bpy.data.objects[obn], cp.name)
            phase_made.append(dict(action=aname, copy=cp.name, rig=obn,
                                   shift_frames=shift, keys=k))
    say("  %d phase copies made, %d clips left in phase (too expensive)"
        % (len(phase_made), len(phase_skipped)))
    REPORT_D["phase"] = dict(made=phase_made, skipped=phase_skipped,
                             key_ceiling=PHASE_KEY_CEILING)

    # ---- fit the plan to the space the blocks were actually staged with -----
    # AFTER the phase shift, because a phase shift changes which pose of a clip
    # lands on which frame, and therefore what the contact test sees.
    say("[fit] contact test, then demote whatever really touches")
    choice, fit_trace, fit_after, fit_contact = fit_clips(
        sc, plan, baseline, SAMPLE_FRAMES)
    assigned = [(n, plan[n][choice[n]]) for n in sorted(plan)]
    demoted = [(n, plan[n][0], plan[n][choice[n]]) for n in sorted(plan) if choice[n]]
    say("  %d demoted from first choice" % len(demoted))
    REPORT_D["fit"] = dict(trace=fit_trace, demoted=[list(d) for d in demoted],
                           contact_m={"%s|%s" % k: v
                                      for k, v in sorted(fit_contact.items())})
    # a demotion can strand the phase copy that rig was holding
    for a in list(bpy.data.actions):
        if PHASE_SUFFIX in a.name and a.users <= (1 if a.use_fake_user else 0):
            bpy.data.actions.remove(a)

    in_play = sorted({ob.animation_data.action.name
                      for ob in bpy.context.scene.objects
                      if ob.animation_data and ob.animation_data.action})
    REPORT_D["cyclic"] = dict(actions=in_play, count=len(in_play))
    say("[cyclic] %d actions in play, all with REPEAT extrapolation" % len(in_play))

    sc.frame_start, sc.frame_end = FRAME_START, FRAME_END
    sc.frame_set(FRAME_START)

    # =======================================================================
    # GATES
    # =======================================================================
    say("[gates]")
    gates = {}

    # every staged rig has action + slot
    rigs = [o for o in bpy.context.scene.objects if o.type == 'ARMATURE']
    with_act, without = [], []
    for o in rigs:
        ad = o.animation_data
        ok = bool(ad and ad.action and ad.action_slot)
        (with_act if ok else without).append(o.name)
    gates["rigs_total"] = len(rigs)
    gates["rigs_with_action_and_slot"] = len(with_act)
    gates["rigs_without"] = without
    say("  action+slot: %d / %d rigs%s" % (len(with_act), len(rigs),
        ("  MISSING: %s" % without) if without else ""))

    # every pose bone quaternion
    eul = [(o.name, pb.name) for o in rigs for pb in o.pose.bones
           if pb.rotation_mode != 'QUATERNION']
    gates["euler_bones"] = eul
    say("  quaternion mode: %s" % ("PASS, zero euler bones" if not eul
                                   else "FAIL %s" % eul[:5]))

    # AABB, sampled across the window, against the baseline taken before any edit
    mine = set()
    for cn in (CAV_COLL, ZOM_COLL):
        c = bpy.data.collections.get(cn)
        if c:
            for o in c.objects:
                root = o
                while root.parent is not None:
                    root = root.parent
                mine.add(root.name)
    after = measure_overlaps(sc, SAMPLE_FRAMES)
    sc.frame_set(FRAME_START)
    pairs_mine = sorted(k for k in after if k[0] in mine or k[1] in mine)
    new_pairs = sorted(k for k in after if k not in baseline)
    deepened = sorted((k, baseline[k][0], after[k][0]) for k in after
                      if k in baseline and after[k][0] > baseline[k][0] + 0.10)
    gates["aabb_frames_sampled"] = SAMPLE_FRAMES
    gates["aabb_overlaps_mine"] = [list(p) for p in pairs_mine]
    gates["aabb_pairs_preexisting"] = [list(k) + [v[0]] for k, v in sorted(baseline.items())]
    gates["aabb_pairs_new"] = [list(k) + [after[k][0], after[k][1]] for k in new_pairs]
    gates["aabb_pairs_deepened"] = [[k[0], k[1], b, a] for k, b, a in deepened]
    say("  AABB, %d frames sampled: MY figures %d pairs (must be 0); "
        "pre-existing %d pairs; NEW %d; deepened >0.10 m: %d"
        % (len(SAMPLE_FRAMES), len(pairs_mine), len(baseline), len(new_pairs),
           len(deepened)))

    # THE SUBSTANTIVE GATE: does anything actually touch?
    check = sorted(set(new_pairs) | {k for k, _b, _a in deepened} | set(pairs_mine)
                   | set(baseline))
    contact = contact_distances(sc, check, SAMPLE_FRAMES)
    sc.frame_set(FRAME_START)
    touching = sorted((k, v) for k, v in contact.items() if v[0] < CONTACT_M)
    gates["contact_threshold_m"] = CONTACT_M
    gates["contact_min_m"] = {"%s|%s" % k: v for k, v in sorted(contact.items())}
    gates["contact_failures"] = [[k[0], k[1], v[0], v[1]] for k, v in touching]
    say("  CONTACT (evaluated skins, %d pairs tested): %d closer than %.2f m"
        % (len(contact), len(touching), CONTACT_M))
    gates["contact_baseline_m"] = {"%s|%s" % k: v
                                   for k, v in sorted(baseline_contact.items())}
    for k, v in touching:
        b = baseline_contact.get(k, (None, None))[0]
        pre = ("already %.3f m before this tool ran" % b) if b is not None \
              else "pair did not overlap before this tool ran"
        say("      TOUCH %-24s %-24s %.3f m at frame %d  (%s)"
            % (k[0], k[1], v[0], v[1], pre))
    for k in new_pairs:
        d = contact.get(k, (None, None))[0]
        say("      box-only NEW  %-24s %-24s box %.3f m, skins %s m"
            % (k[0], k[1], after[k][0], ("%.3f" % d) if d is not None else "apart"))

    # cavalry pose gate: nothing moved, and the parent chain is intact
    cav_pass = []
    for rec in cav_report:
        rider = bpy.data.objects[rec["rider"]]
        ok = (rider.parent is not None
              and rider.parent.name == rec["mount"]
              and rider.parent_bone == "Back"
              and rec["as_opened_posed_bones"] >= 9
              and not rec["non_quaternion_bones"])
        cav_pass.append(dict(race=rec["race"], pass_=ok,
                             posed_bones=rec["as_opened_posed_bones"],
                             parent_bone=rec["rider_parent_bone"]))
    gates["cavalry_as_opened"] = cav_pass
    say("  cavalry as-opened: %d / %d PASS"
        % (sum(1 for c in cav_pass if c["pass_"]), len(cav_pass)))

    # anatomy under the clips: head above hips, feet below hips
    bad = []
    for f in (1, 101, 201, 300):
        sc.frame_set(f)
        for o in rigs:
            pbs = o.pose.bones
            if "mixamorig:Head" not in pbs or "mixamorig:Hips" not in pbs:
                continue
            mw = o.matrix_world
            head = (mw @ pbs["mixamorig:Head"].matrix).translation
            hips = (mw @ pbs["mixamorig:Hips"].matrix).translation
            if head.z <= hips.z:
                bad.append((o.name, f, round(head.z, 3), round(hips.z, 3)))
    sc.frame_set(FRAME_START)
    gates["anatomy_head_below_hips"] = bad
    say("  anatomy (head above hips, 4 frames x %d rigs): %d bad"
        % (len(rigs), len(bad)))

    REPORT_D["gates"] = gates
    REPORT_D["counts_after"] = dict(objects=len(bpy.data.objects),
                                    meshes=len(bpy.data.meshes),
                                    materials=len(bpy.data.materials),
                                    images=len(bpy.data.images),
                                    actions=len(bpy.data.actions),
                                    armatures=len(bpy.data.armatures))
    REPORT_D["frame_range"] = [FRAME_START, FRAME_END]
    roster = []
    for o in sorted(bpy.context.scene.objects, key=lambda o: (o.type, o.name)):
        if o.type != 'ARMATURE':
            continue
        ad = o.animation_data
        root = o
        while root.parent is not None:
            root = root.parent
        roster.append(dict(rig=o.name,
                           x=round(root.location.x, 2), y=round(root.location.y, 2),
                           action=ad.action.name if (ad and ad.action) else None,
                           slot=(ad.action_slot.identifier
                                 if (ad and ad.action_slot) else None),
                           mounted=o.parent.name if o.parent else None))
    REPORT_D["roster"] = roster
    REPORT_D["assigned"] = [list(a) for a in assigned]
    REPORT_D["log"] = LOG

    # ---- hygiene + save ----------------------------------------------------
    for o in bpy.context.scene.objects:
        o.select_set(False)
    bpy.context.view_layer.objects.active = None
    if APPLY:
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=SCENE_BLEND, compress=True,
                                    check_existing=False)
        REPORT_D["size_after_mb"] = round(os.path.getsize(SCENE_BLEND) / 1048576, 3)
        say("[save] %s  %.3f -> %.3f MB" % (os.path.basename(SCENE_BLEND),
                                            REPORT_D["size_before_mb"],
                                            REPORT_D["size_after_mb"]))
    else:
        say("[dry] nothing written -- pass --apply to save")
    with open(REPORT, "w") as f:
        json.dump(REPORT_D, f, indent=1)
    print("REPORT", REPORT)


main()
