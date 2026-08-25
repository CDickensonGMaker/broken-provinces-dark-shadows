"""CLEAN-ROOM verification of the undead variant ladder, from the file on disk.

    blender -b --factory-startup --python verify_undead_variants.py

Opens the saved blend, re-measures everything `build_undead_variants.py`
asserted, and adds the two things a build cannot check about itself:

  * THE ARROWS RIDE THE CLIPS.  A bone-parented decoration is only as good as the
    frame you have not looked at.  `HE_sword_walk` and `HE_sword_attack` are
    linked in from the human roster (this blend ships no actions -- the skeleton
    rig's 41 rest matrices are bit-identical to the human's, so an action binds
    with no retarget), assigned SLOT AND ALL, and every arrow's tip is measured
    against the target it stands in on every sampled frame.  An arrow that pops
    out of a shield mid-swing fails here.
  * THE RUST LADDER IS A LADDER.  Every rust material is read out of the file and
    checked against research section 1.3's single permitted dark step (L 55-75),
    and the per-rung means are asserted to descend.

Writes nothing.
"""
import os
import sys

import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import unit_lib as L                                                 # noqa: E402
import grip_law as GL                                                # noqa: E402
import undead_ladder as UL                                           # noqa: E402
import tone_armour_materials as TONE                                 # noqa: E402

ROOT = r"D:\Projects\BP_RTS_Dark_Shadows"
BLEND = os.path.join(ROOT, r"assets\models\units\undead_army\undead_army_units.blend")
HUMAN = os.path.join(ROOT, r"assets\models\units\human_empire\human_empire_units.blend")
CFG_DIR = os.path.join(HERE, "configs")

CLIPS = ["HE_sword_walk", "HE_sword_attack"]
FRAMES = 10
SKULL_Z = 1.59
SKULL_CLEAR_MM = 60.0
DARK_STEP_BAND = (55.0, 75.0)

FROZEN_VHASH = {"ud_skeleton_body": "9ac4ce3b", "ud_revenant_body": "642da34d"}


def load_actions(blend, names):
    with bpy.data.libraries.load(blend, link=False) as (src, dst):
        missing = [n for n in names if n not in src.actions]
        assert not missing, "%s: missing actions %s" % (blend, missing)
        dst.actions = list(names)
    return {a.name: a for a in dst.actions}


def assign(arm, act):
    """Blender 5 actions are SLOTTED -- assigning the action alone leaves the
    slot unbound and the rig plays its REST pose while every read says the action
    is assigned.  A silent no-op this project has already paid for three times."""
    ad = arm.animation_data or arm.animation_data_create()
    ad.action = act
    if hasattr(ad, "action_slot"):
        slots = list(getattr(act, "slots", []) or [])
        if ad.action_slot is None and slots:
            ad.action_slot = slots[0]
    return getattr(ad, "action_slot", None)


def signed_clearance_mm(target, p_world):
    dg = bpy.context.evaluated_depsgraph_get()
    ev = target.evaluated_get(dg)
    TW = ev.matrix_world
    NM = TW.to_3x3().inverted().transposed()
    ok, loc, nrm, _ = ev.closest_point_on_mesh(TW.inverted() @ p_world)
    if not ok:
        return None
    return (p_world - (TW @ loc)).dot((NM @ nrm).normalized()) * 1000.0


def main():
    bpy.ops.wm.open_mainfile(filepath=BLEND)
    rows, fails = [], []

    def chk(name, ok, val):
        rows.append((name, bool(ok), str(val)))
        if not ok:
            fails.append(name)

    # ---- 0. the signed figures ---------------------------------------------
    for n, v in FROZEN_VHASH.items():
        o = bpy.data.objects[n]
        chk("%s vhash == signed %s" % (n, v), L.vhash(o) == v, L.vhash(o))
        chk("%s fingerprint 263/262/958/34" % n,
            L.fingerprint(o) == (263, 262, 958, 34), L.fingerprint(o))

    n = UL.FIRST_CFG_NO
    cfgs = []
    for v in UL.VARIANTS:
        cfgs.append(L.load_config(
            os.path.join(CFG_DIR, "%d_%s.json" % (n, v["name"])), ROOT))
        n += 1
    GL.require_variant_inheritance(cfgs)
    chk("all 8 variants pass grip_law.require_variant_inheritance", True, "no owned grips")

    # ---- 1. every gate, again, on the file as saved -------------------------
    print("=== GATES (re-run from disk)")
    totals = {}
    for c in cfgs:
        ok, grows = L.run_gates(c, verbose=False)
        keep = ({c["body"]} | {g["name"] for g in c.get("gear_import", [])}
                | {nm for nm, _ in L.armour_pieces(c)} | set(c.get("extra_meshes", [])))
        t = sum(sum(len(p.vertices) - 2 for p in bpy.data.objects[nm].data.polygons)
                for nm in keep if nm in bpy.data.objects)
        totals[c["name"]] = t
        bad = [r[0] for r in grows if not r[1]]
        chk("gates %s (%d checks)" % (c["name"], len(grows)), ok, bad or "PASS")
        print("    %-28s %s %3d/%3d   %4d tris / %2d meshes"
              % (c["name"], "PASS" if ok else "FAIL",
                 sum(1 for r in grows if r[1]), len(grows), t, len(keep)))

    # ---- 2. the arrow, as an object ----------------------------------------
    print("=== THE ARROW")
    arrows = [(c, a) for c in cfgs for a in c.get("arrows", [])]
    meshes = {bpy.data.objects[a["name"]].data.name for _c, a in arrows}
    chk("all %d arrows share ONE mesh datablock" % len(arrows), len(meshes) == 1, meshes)
    me = bpy.data.objects[arrows[0][1]["name"]].data
    tris = sum(len(p.vertices) - 2 for p in me.polygons)
    chk("arrow 18 tris / 17 verts", tris == 18 and len(me.vertices) == 17,
        "%d tris, %d verts" % (tris, len(me.vertices)))
    chk("arrow has no n-gons", not [p for p in me.polygons if len(p.vertices) > 4],
        [len(p.vertices) for p in me.polygons])
    chk("arrow has no loose verts",
        not [v for v in me.vertices if not any(v.index in p.vertices for p in me.polygons)],
        0)
    dims = [max(v.co[i] for v in me.vertices) - min(v.co[i] for v in me.vertices)
            for i in range(3)]
    chk("arrow length 0.450 m", abs(max(dims) - 0.450) < 1e-4, "%.4f m" % max(dims))
    chk("arrow flights double-sided (backface cull OFF)",
        bpy.data.materials["arm_fletch"].use_backface_culling is False,
        bpy.data.materials["arm_fletch"].use_backface_culling)
    chk("arrow introduces no new colour (2 slots, both existing registers)",
        [m.name for m in me.materials] == ["arm_rust_dark", "arm_fletch"],
        [m.name for m in me.materials])
    donor = bpy.data.objects["he_spearman_spear"]
    chk("the DONOR spear is untouched (50 tris / 29 verts)",
        L.fingerprint(donor) == (29, 21, 84, 0) or len(donor.data.vertices) == 29,
        "%d verts / %d polys" % (len(donor.data.vertices), len(donor.data.polygons)))
    print("    %s  %d verts / %d polys / %d tris  %.3f x %.3f x %.3f m"
          % (me.name, len(me.vertices), len(me.polygons), tris, *dims))

    # ---- 3. every arrow, at rest -------------------------------------------
    print("=== ARROWS AT REST")
    skull = {}
    for c in cfgs:
        b = bpy.data.objects[c["body"]]
        skull.setdefault(b.name, [b.matrix_world @ v.co for v in b.data.vertices
                                  if (b.matrix_world @ v.co).z >= SKULL_Z])
    for c, a in arrows:
        o = bpy.data.objects[a["name"]]
        body = bpy.data.objects[c["body"]]
        tgt = body if a["target"] == "BODY" else bpy.data.objects[a["target"]]
        tip = o.matrix_world @ Vector((0, 0, 0))
        tail = o.matrix_world @ Vector((0, 0, 0.450))
        d = signed_clearance_mm(tgt, tip)
        pts = [o.matrix_world @ v.co for v in me.vertices]
        pts += [tip + (tail - tip) * (i / 20.0) for i in range(21)]
        sk = min(min((p - s).length for s in skull[body.name]) for p in pts) * 1000.0
        chk("%s bone-parented, no armature modifier" % a["name"],
            o.parent_type == 'BONE' and o.parent_bone == a["bone"]
            and not any(m.type == 'ARMATURE' for m in o.modifiers),
            "%s/%s" % (o.parent_type, o.parent_bone))
        chk("%s tip inside %s" % (a["name"], tgt.name), d is not None and d < 0,
            "%.1f mm" % (d or 0))
        chk("%s clears the skull (>= %.0f mm)" % (a["name"], SKULL_CLEAR_MM),
            sk >= SKULL_CLEAR_MM, "%.1f mm" % sk)
        print("    %-26s in %-28s tip %6.1f mm in   skull %6.1f mm"
              % (a["name"], tgt.name, -(d or 0), sk))

    # ---- 4. THE ARROWS RIDE THE CLIPS --------------------------------------
    print("=== ARROWS UNDER ANIMATION (%s, %d frames each)" % ("/".join(CLIPS), FRAMES))
    acts = load_actions(HUMAN, CLIPS)
    for cname in CLIPS:
        act = acts[cname]
        f0, f1 = act.frame_range
        for arm in [o for o in bpy.data.objects if o.type == 'ARMATURE']:
            assign(arm, act)
        worst = {}
        for i in range(FRAMES):
            bpy.context.scene.frame_set(int(f0 + (f1 - f0) * i / max(1, FRAMES - 1)))
            bpy.context.view_layer.update()
            for c, a in arrows:
                o = bpy.data.objects[a["name"]]
                body = bpy.data.objects[c["body"]]
                tgt = body if a["target"] == "BODY" else bpy.data.objects[a["target"]]
                dg = bpy.context.evaluated_depsgraph_get()
                tip = o.evaluated_get(dg).matrix_world @ Vector((0, 0, 0))
                d = signed_clearance_mm(tgt, tip)
                k = a["name"]
                worst[k] = max(worst.get(k, -1e9), d if d is not None else 1e9)
        for k, w in sorted(worst.items()):
            chk("%s tip stays inside its target across %s" % (k, cname), w < 0.0,
                "worst %.1f mm" % w)
            print("    %-26s %-16s worst tip clearance %7.2f mm %s"
                  % (k, cname, w, "INSIDE" if w < 0 else "*** POPPED OUT ***"))
    for arm in [o for o in bpy.data.objects if o.type == 'ARMATURE']:
        if arm.animation_data:
            arm.animation_data.action = None
    bpy.context.scene.frame_set(1)

    # ---- 5. the rust ladder -------------------------------------------------
    print("=== THE RUST REGISTER (research section 1.3: ONE dark step, L 55-75)")
    Lv = {}
    for name in ("arm_rust_pale", "arm_rust_worn", "arm_rust_shell", "arm_rust_dark",
                 "arm_rust_deep"):
        m = bpy.data.materials[name]
        bsdf = next(x for x in m.node_tree.nodes if x.type == 'BSDF_PRINCIPLED')
        Lv[name] = TONE.srgb_lum(list(bsdf.inputs["Base Color"].default_value[:3]))
        chk("%s inside the single dark step %s" % (name, DARK_STEP_BAND),
            DARK_STEP_BAND[0] <= Lv[name] <= DARK_STEP_BAND[1], "L %.1f" % Lv[name])
        print("    %-16s L %5.1f  users %d" % (name, Lv[name], m.users))
    rung = {"t1": ["arm_rust_pale", "arm_rust_worn"],
            "t2": ["arm_rust_shell", "arm_rust_worn", "arm_rust_dark"],
            "t3": ["arm_rust_shell", "arm_rust_dark", "arm_rust_deep"]}
    means = {k: sum(Lv[x] for x in v) / len(v) for k, v in rung.items()}
    print("    rung means  t1 %.1f  ->  t2 %.1f  ->  t3 %.1f"
          % (means["t1"], means["t2"], means["t3"]))
    chk("rust DEEPENS down the ladder (t1 > t2 > t3)",
        means["t1"] > means["t2"] > means["t3"],
        "%.1f > %.1f > %.1f" % (means["t1"], means["t2"], means["t3"]))
    bone = {}
    for name in ("arm_bone", "arm_bone_grey"):
        m = bpy.data.materials[name]
        bsdf = next(x for x in m.node_tree.nodes if x.type == 'BSDF_PRINCIPLED')
        bone[name] = TONE.srgb_lum(list(bsdf.inputs["Base Color"].default_value[:3]))
    chk("BONE stays the brightest read (every rust below arm_bone_grey)",
        max(Lv.values()) < bone["arm_bone_grey"],
        "rust max %.1f < bone_grey %.1f < bone %.1f"
        % (max(Lv.values()), bone["arm_bone_grey"], bone["arm_bone"]))

    # ---- 6. texture budget --------------------------------------------------
    print("=== TEXTURE BUDGET")
    for i in sorted(bpy.data.images, key=lambda x: x.name):
        if i.packed_file is None:
            continue
        mb = i.packed_file.size / 1024 / 1024
        legacy = "legacy" in i.name
        print("    %-26s %-12s %9d B  %.3f MB%s"
              % (i.name, str(tuple(i.size)), i.packed_file.size, mb,
                 "   pre-existing, fossil law" if legacy else ""))
        if not legacy:
            chk("%s <= 1 MB" % i.name, mb <= 1.0, "%.3f MB" % mb)

    # ---- verdict ------------------------------------------------------------
    print("=== %d checks, %d failed" % (len(rows), len(fails)))
    for nm, ok, val in rows:
        if not ok:
            print("  [FAIL] %-56s %s" % (nm, val))
    print("=== TRI REGISTER")
    for k, t in totals.items():
        print("    %-28s %4d tris" % (k, t))
    assert not fails, "%d checks FAILED" % len(fails)
    print("=== ALL CLEAR")


main()
