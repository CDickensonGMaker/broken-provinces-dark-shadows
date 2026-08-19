"""Stage 4 - import the 3 Mixamo clips this unit needs, stash them as CLIP_* with fake users,
then measure hunch persistence on the EVALUATED MESH, goblin vs human, every frame.
Mixamo Hips translation is in the SOURCE rig's centimetres -> rescale x0.010022 (RECIPE §3a).
"""
import bpy, os, sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
bpy.context.preferences.filepaths.save_version = 0

CLIPS = {
    "CLIP_walk":   r"D:\Projects\Asset COllector\mixamo_clips\universal\walking.fbx",
    "CLIP_idle":   r"D:\Projects\Asset COllector\mixamo_clips\universal\breathing_idle.fbx",
    "CLIP_attack": r"D:\Projects\Asset COllector\mixamo_clips\universal\bayonet_stab_SPEAR_THRUST_STANDIN.fbx",
    "CLIP_scurry": r"D:\Projects\Asset COllector\mixamo_clips\goblin\crouched_run_scurry.fbx",
}
HIPS_SCALE = 0.010022

def all_fcurves(act):
    """Blender 5 slotted actions: fcurves live in layers[].strips[].channelbags[]."""
    out = list(getattr(act, "fcurves", []) or [])
    for lay in getattr(act, "layers", []):
        for st in lay.strips:
            for cb in getattr(st, "channelbags", []):
                out.extend(cb.fcurves)
    return out

for name, path in CLIPS.items():
    if name in bpy.data.actions: continue
    before = set(bpy.data.objects); bact = set(bpy.data.actions)
    bpy.ops.import_scene.fbx(filepath=path, ignore_leaf_bones=False, automatic_bone_orientation=False)
    new_objs = [o for o in bpy.data.objects if o not in before]
    new_acts = [a for a in bpy.data.actions if a not in bact]
    assert new_acts, f"no action from {path}"
    act = new_acts[0]; act.name = name; act.use_fake_user = True
    n = 0
    for fc in all_fcurves(act):
        if fc.data_path.endswith("location") and "Hips" in fc.data_path:
            for k in fc.keyframe_points:
                k.co.y *= HIPS_SCALE; k.handle_left.y *= HIPS_SCALE; k.handle_right.y *= HIPS_SCALE
            n += 1
    print(f"{name}: {len(all_fcurves(act))} fcurves, hips-loc rescaled {n}, range {act.frame_range[:]}")
    for o in new_objs: bpy.data.objects.remove(o, do_unlink=True)
    for a in new_acts[1:]: bpy.data.actions.remove(a)

# strip anything the fbx dragged in
for coll in (bpy.data.armatures, bpy.data.meshes, bpy.data.materials, bpy.data.images):
    for d in list(coll):
        if d.users == 0 and not d.use_fake_user: coll.remove(d)

bpy.ops.wm.save_mainfile(compress=True)
print("clips stashed:", [a.name for a in bpy.data.actions])

# ---------------- persistence gate ----------------
import measure
hrig = bpy.data.objects["PSXRig_spearman"]; grig = bpy.data.objects["PSXRig_goblin"]

def assign(rig, act):
    if rig.animation_data is None: rig.animation_data_create()
    rig.animation_data.action = act
    # Blender 5: an action needs a slot bound or nothing plays
    try:
        slots = act.slots
        if len(slots) == 0: slots.new(id_type='OBJECT', name="Rig")
        rig.animation_data.action_slot = slots[0]
    except Exception as e:
        print("  slot bind note:", e)

print()
for cn in ("CLIP_walk", "CLIP_idle", "CLIP_attack", "CLIP_scurry"):
    act = bpy.data.actions[cn]
    assign(hrig, act); assign(grig, act)
    f0, f1 = int(act.frame_range[0]), int(act.frame_range[1])
    frames = list(range(f0, f1 + 1))
    measure.run(cn, frames)
for rig in (hrig, grig):
    rig.animation_data.action = None
bpy.context.scene.frame_set(0)
measure.run("REST (cleared)")
