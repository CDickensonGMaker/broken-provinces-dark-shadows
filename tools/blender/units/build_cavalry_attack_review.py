"""One review scene: every mounted unit frozen at the MID-MOMENT of its attack.

    blender -b --factory-startup --python build_cavalry_attack_review.py

Caleb: *"put all the horse knight units in the mid moment animation of their
attacks so I can make sure the weapons are placed properly."*

WHAT THIS IS NOT.  It does not rebuild anything.  The eight shipped cavalry blends
carry his grips, his livery, his seat (he raised the rider 31 mm by hand) and the
hand-tuned thigh/shin correction, and `build_cavalry2.py` must never be run over
them again.  This APPENDS them, splices an attack pose onto the rider's upper body
only, and saves a separate review file.

THE SPLICE.  `matrix_basis` is parent-relative, so the seated lower body and a
clip's upper body compose exactly: keep Hips and both leg chains from the shipped
pose, take spine/neck/head/arms from the attack clip's apex frame.  Hips never
moves, so the seat is bit-identical -- which is asserted, in the Back-bone frame,
against the number read out of the source file.

THE WEAPON.  A weapon has exactly one `matrix_basis` and the shipped files hold the
MOUNTED CARRY (pole stood vertical out of the stirrup, one-hander lifted to a
guard) -- a resting carry, derived for the parade lineup.  At the attack beat the
hold that belongs is his ATTACK grip, which is `grip` in the per-unit config.  Four
of the six weapons have one; the knight's spear, axe and arming sword are borrowed
weapons with no stored hold, so their grip is re-solved by `build_cavalry2.py`'s own
documented derivation, replayed verbatim -- nothing here is newly authored and no
stored grip is ever written.
"""
import json
import math
import os
import sys

import bpy
from mathutils import Matrix, Quaternion, Vector

ROOT = r"D:\Projects\BP_RTS_Dark_Shadows"
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import unit_lib as L                                                  # noqa: E402,F401

UNIT_DIR = os.path.join(ROOT, r"assets\models\units\human_empire")
UNITS_BLEND = os.path.join(UNIT_DIR, "human_empire_units.blend")
CFG_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "configs")
OUT = os.path.join(ROOT, r"production\cavalry_attack_review.blend")
REPORT = os.path.join(ROOT, r"production\cavalry_attack_review.json")

SPACING = 3.10

#: kind: "pole" / "hand" / "bow" -> which apex and which gate.  "asbuilt" is a
#: charge variant: the couch IS the attack moment, so nothing is re-posed.
#: grip: where the ATTACK hold comes from.
#:   cfg:<config>:<name>   -- his own stored hold, applied verbatim
#:   donor:<config>:<name> -- his hold on the same armory GLB, applied verbatim
#:   raised:<key>          -- build_cavalry2's "most raised of the ones he placed"
#:   borrow:<name>:<frac>  -- build_cavalry2's borrow_grip re-solve
ROW = [
    dict(tag="knight_lance", blend="human_cavalry_knight_lance", kind="pole",
         clip="HE_polearm_thrust__knight", frame=31, weapon="he_knight_lance",
         grip="cfg:13_human_knight.json:he_knight_lance", tol=0.140),
    dict(tag="knight_lance_charge", blend="human_cavalry_knight_lance_charge",
         kind="asbuilt", clip=None, frame=None, weapon="he_knight_lance",
         grip=None, tol=0.140),
    dict(tag="knight_spear", blend="human_cavalry_knight_spear", kind="pole",
         clip="HE_polearm_thrust__knight", frame=31, weapon="he_knight_spear",
         grip="donor:15_human_provincial_spears.json:he_provincial_spears_spear",
         tol=0.140),
    dict(tag="knight_spear_charge", blend="human_cavalry_knight_spear_charge",
         kind="asbuilt", clip=None, frame=None, weapon="he_knight_spear",
         grip=None, tol=0.140),
    dict(tag="knight_arming_sword", blend="human_cavalry_knight_arming_sword",
         kind="hand", clip="HE_sword_attack", frame="measure",
         weapon="he_knight_arming_sword", grip="raised:sword", tol=0.12),
    dict(tag="knight_horseman_axe", blend="human_cavalry_knight_horseman_axe",
         kind="hand", clip="HE_sword_attack", frame="measure",
         weapon="he_knight_horseman_axe", grip="borrow:he_swordsman_sword:0.17",
         tol=0.12),
    dict(tag="provincial_swords", blend="human_cavalry_provincial_swords",
         kind="hand", clip="HE_sword_attack", frame="measure",
         weapon="he_provincial_swords_sword",
         grip="cfg:16_human_provincial_swords.json:he_provincial_swords_sword",
         tol=0.12),
    dict(tag="archer", blend="human_cavalry_archer", kind="bow",
         clip="HE_bow_aim__archer", frame=32, weapon="he_archer_longbow",
         grip="cfg:8_human_archer.json:he_archer_longbow", tol=0.16),
]

#: the seated half.  Everything below Hips, plus Hips itself, is HIS -- the thigh
#: splay that clears the barrel, the shin that comes back in, and the 31 mm he
#: raised the man.  The clip supplies nothing here.
LOWER = ("Hips", "UpLeg", "Leg", "Foot", "ToeBase", "ToeEnd")
ARMORY_FWD = Vector((0.0, 1.0, 0.0))       # armory poles/blades point along local +Y


def cfg_grip(cfgfile, name):
    d = json.load(open(os.path.join(CFG_DIR, cfgfile)))
    g = (d.get("grip") or {})[name]
    return (Matrix.Translation(Vector(g["loc"]))
            @ Quaternion(g["quat"]).to_matrix().to_4x4()), g["bone"]


def long_axis_local(o):
    d = o.dimensions
    i = max(range(3), key=lambda k: d[k])
    return Vector(((1, 0, 0), (0, 1, 0), (0, 0, 1))[i]), d[i]


def borrow_grip(target, donor_basis, donor_obj, arm, bone, frac):
    """build_cavalry2.borrow_grip, verbatim.  `aim_local` cancels the pose root, so
    the result does not depend on how the arm happens to be posed."""
    pb = arm.pose.bones[bone]
    root = arm.matrix_world @ pb.matrix @ Matrix.Translation((0, pb.bone.length, 0))
    dax, _ = long_axis_local(donor_obj)
    aim_world = ((root @ donor_basis).to_3x3() @ dax).normalized()
    aim_local = (root.to_3x3().inverted() @ aim_world).normalized()
    tax, tlen = long_axis_local(target)
    rot = tax.rotation_difference(aim_local).to_matrix().to_4x4()
    co = [v.co for v in target.data.vertices]
    lo = min(c.dot(tax) for c in co)
    want = lo + frac * tlen
    ring = [c for c in co if abs(c.dot(tax) - want) < max(0.06, tlen * 0.09)]
    if not ring:
        ring = [min(co, key=lambda c: abs(c.dot(tax) - want))]
    hold = sum(ring, Vector()) / len(ring)
    target.matrix_basis = Matrix.Translation(-(rot.to_3x3() @ hold)) @ rot


def sword_candidates():
    out = []
    for f in sorted(os.listdir(CFG_DIR), key=lambda s: int(s.split("_")[0])):
        if not f.endswith(".json"):
            continue
        d = json.load(open(os.path.join(CFG_DIR, f)))
        for wname, g in (d.get("grip") or {}).items():
            if wname.rsplit("_", 1)[-1] == "sword":
                out.append((wname, Matrix.Translation(Vector(g["loc"]))
                            @ Quaternion(g["quat"]).to_matrix().to_4x4()))
    return out


def append_all(blend):
    """Append every object in a blend and report the names it landed under --
    eight files share `horse`, `horse_rig` and `he_knight_body`, so Blender
    renames, and guessing the suffix is how a review scene poses the wrong man."""
    before = set(bpy.data.objects.keys())
    with bpy.data.libraries.load(blend, link=False) as (src, dst):
        dst.objects = list(src.objects)
    new = [o for o in bpy.data.objects if o.name not in before]
    coll = bpy.data.collections.new(os.path.basename(blend)[:-6])
    bpy.context.scene.collection.children.link(coll)
    for o in new:
        if not o.users_collection:
            coll.objects.link(o)
    return new, coll


def base(name):
    return name.split(".")[0]


def seat_frame(hrig, arm):
    """The rider's hip in the frame of the horse bone he is parented to.  Invariant
    to the horse's gait, to the frame, and to where the unit stands in the row --
    so it is the only honest reading of 'the seat', which is his and must not move."""
    pb = hrig.pose.bones[arm.parent_bone]
    root = hrig.matrix_world @ pb.matrix @ Matrix.Translation((0, pb.bone.length, 0))
    return root.inverted() @ (arm.matrix_world @ arm.pose.bones["mixamorig:Hips"].head)


def freeze(obj):
    fz = {pb.name: pb.matrix_basis.copy() for pb in obj.pose.bones}
    if obj.animation_data:
        obj.animation_data.action = None
    for pb in obj.pose.bones:
        pb.matrix_basis = fz[pb.name]
    bpy.context.view_layer.update()


def key_everything(obj, action_name):
    """Unkeyed pose is volatile.  Key loc + quat + scale on EVERY bone at frame 1 so
    the file reopens exactly as posed, whatever a consumer does to the timeline."""
    for pb in obj.pose.bones:
        assert pb.rotation_mode == 'QUATERNION', "%s is in %s" % (pb.name, pb.rotation_mode)
    obj.animation_data_create()
    obj.animation_data.action = None
    for pb in obj.pose.bones:
        pb.keyframe_insert(data_path="location", frame=1)
        pb.keyframe_insert(data_path="rotation_quaternion", frame=1)
        pb.keyframe_insert(data_path="scale", frame=1)
    act = obj.animation_data.action
    act.name = action_name
    act.use_fake_user = True
    return act


def raise_about_shoulder(arm, side, target_hand_z):
    """Raise the weapon arm WITHOUT destroying the swing.

    build_cavalry2 raises a RESTING mounted one-hander by re-aiming the arm onto a
    fixed guard direction.  That is right for a parade carry and wrong here: it
    would overwrite the clip's arm and there would be no attack left to look at.
    So the raise is a DELTA -- one rotation about the shoulder joint, carrying arm,
    forearm, hand and weapon as ONE RIGID BODY.  Elbow bend, wrist and grip are
    untouched; only the whole limb swings up.
    """
    up = arm.pose.bones["mixamorig:%sArm" % side]
    hb = arm.pose.bones["mixamorig:%sHand" % side]
    sh = arm.matrix_world @ up.head
    hand = arm.matrix_world @ hb.head
    v = hand - sh
    flat = Vector((v.x, v.y, 0.0))
    if flat.length < 1e-4:
        return 0.0
    flat.normalize()
    dz = target_hand_z - sh.z
    r = v.length
    if abs(dz) >= r:
        return 0.0
    want = flat * math.sqrt(max(0.0, r * r - dz * dz)) + Vector((0, 0, dz))
    rot = v.rotation_difference(want).to_matrix().to_4x4()
    world = arm.matrix_world @ up.matrix
    pivot = arm.matrix_world @ up.head
    new = (Matrix.Translation(pivot) @ rot @ Matrix.Translation(-pivot)) @ world
    up.matrix = arm.matrix_world.inverted() @ new
    bpy.context.view_layer.update()
    return math.degrees(v.angle(want))


def tip_of(w):
    """Tip = the extreme along the armory's own +Y.  NOT the vertex farthest from
    the centre -- on a pole that is the butt (make_shoulder_march's lesson)."""
    d = (w.matrix_world.to_3x3() @ ARMORY_FWD).normalized()
    co = [w.matrix_world @ v.co for v in w.data.vertices]
    return max(co, key=lambda p: p.dot(d)), d


def shaft_miss(w, arm, bone):
    """A pole is judged on whether the SHAFT LINE passes through the fist."""
    hand = arm.matrix_world @ arm.pose.bones[bone].head
    ax, alen = long_axis_local(w)
    adir = (w.matrix_world.to_3x3() @ ax).normalized()
    co = [w.matrix_world @ v.co for v in w.data.vertices]
    # THE DATUM IS THE CENTROID, NOT A BUTT VERTEX.  build_cavalry2 anchors the
    # shaft line on the extreme vertex along the axis, and that vertex sits on a
    # RING up to half the shaft's cross-section off the centreline -- so which one
    # wins is decided by the last digit, and a float32 keyframe round trip flips
    # it.  Measured: the same spear read 17.9 mm in-session and 11.1 mm reloaded,
    # the same bow 97 -> 128.  The centroid is on the centreline by construction.
    c0 = sum(co, Vector()) / len(co)
    d = hand - c0
    return (d - adir * d.dot(adir)).length, alen


def nearest_vertex(w, arm, bone):
    hand = arm.matrix_world @ arm.pose.bones[bone].head
    return min((hand - (w.matrix_world @ v.co)).length for v in w.data.vertices)



# ---------------------------------------------------------------------------
# THE RIDING HAND.  Caleb, 8/22: *"their free hands would ideally be helping them
# ride the horse, but not for the archer.  the left hands just need to be animated
# more not just floating off to the side."*  Standing law from here on: on every
# mounted unit except the archer the free hand holds REINS above the pommel.
# ---------------------------------------------------------------------------
REIN_UP = 0.125            # how far above the horse's topline the fist rides
REIN_FWD = 0.30            # how far forward of the seat, i.e. at the pommel
REIN_LEFT = 0.055          # off the centreline, on his rein hand's side


def horse_top(horse, y, band=0.10):
    co = [horse.matrix_world @ v.co for v in horse.data.vertices]
    b = [c for c in co if abs(c.y - y) < band]
    return max(c.z for c in b) if b else None


def rein_station(horse, arm, side="Left"):
    """Where the rein hand lives: above the horse's own topline, measured on THIS
    horse rather than assumed, so it survives the mount's non-identity object scale
    and whatever frame the gait is held at.

    HOW FAR FORWARD IS SOLVED, NOT PICKED.  At 0.30 m the station sits 0.34 m from
    the shoulder and the elbow closes to 57 deg -- a folded arm tucked under the
    chin, not a man holding reins.  The elbow angle is a pure function of the
    shoulder-to-hand distance, so the reach that gives a natural ~100 deg is solved
    for and the station is walked forward along the topline until it is met.  That
    is also anatomically where a rein hand goes: forward of the seat, over the
    withers."""
    up = arm.pose.bones["mixamorig:%sArm" % side]
    fo = arm.pose.bones["mixamorig:%sForeArm" % side]
    L1, L2 = up.length, fo.length
    want = math.sqrt(L1 * L1 + L2 * L2 - 2 * L1 * L2 * math.cos(math.radians(100.0)))
    S = arm.matrix_world @ up.head
    hips = arm.matrix_world @ arm.pose.bones["mixamorig:Hips"].head
    best = None
    f = REIN_FWD
    while f <= 0.75:
        y = hips.y - f                          # both horse and rider face -Y
        top = horse_top(horse, y)
        if top is not None:
            T = Vector((hips.x + REIN_LEFT, y, top + REIN_UP))
            err = abs((T - S).length - want)
            if best is None or err < best[0]:
                best = (err, T)
        f += 0.01
    assert best is not None, "no horse topline anywhere forward of the seat"
    return best[1]


def inside_horse(horse, p):
    co = [horse.matrix_world @ v.co for v in horse.data.vertices]
    b = [c for c in co if abs(c.y - p.y) < 0.10 and abs(c.x - p.x) < 0.10]
    return bool(b) and p.z < max(c.z for c in b) - 0.005


def place_rein_hand(arm, horse, side="Left"):
    """Two-link solve to the rein station, baked to FK -- never an IK constraint,
    which reaches through the clavicle into the spine.

    AND THE ELBOW IS COSTED, not just the hand.  A two-link arm has one redundant
    DOF -- the elbow swinging round the shoulder-to-hand axis -- and every solution
    scores identically on hand position, so a hand-only solve parks the elbow in
    the ribs or in the horse.  The swivel is swept and scored on elbow height
    against the hand, lateral flare off the chest, and being inside the animal.
    """
    up = arm.pose.bones["mixamorig:%sArm" % side]
    fo = arm.pose.bones["mixamorig:%sForeArm" % side]
    L1, L2 = up.length, fo.length
    S = arm.matrix_world @ up.head
    T = rein_station(horse, arm, side)
    v = T - S
    d = v.length
    if d > (L1 + L2) * 0.95:                   # never let it lock out
        T = S + v.normalized() * ((L1 + L2) * 0.95)
        v = T - S
        d = v.length
    n = v.normalized()
    ref = Vector((0, 0, 1)) if abs(n.z) < 0.9 else Vector((0, 1, 0))
    e1 = (ref - n * ref.dot(n)).normalized()
    e2 = n.cross(e1)
    a = (d * d + L1 * L1 - L2 * L2) / (2 * d)
    h = math.sqrt(max(0.0, L1 * L1 - a * a))
    chest = arm.matrix_world @ arm.pose.bones["mixamorig:Spine1"].head
    sx = 1.0 if side == "Left" else -1.0
    best = None
    for deg in range(0, 360, 6):
        t = math.radians(deg)
        E = S + n * a + (e1 * math.cos(t) + e2 * math.sin(t)) * h
        cost = (1.1 * max(0.0, E.z - (T.z + 0.10))
                + 0.4 * max(0.0, sx * (E.x - chest.x) - 0.26)
                + 2.0 * (1.0 if inside_horse(horse, E) else 0.0)
                + 0.3 * max(0.0, E.y - chest.y))          # keep it out in front
        if best is None or cost < best[0]:
            best = (cost, E)
    E = best[1]

    def aim(bone, wdir):
        pb = arm.pose.bones[bone]
        dloc = (arm.matrix_world.to_3x3().inverted() @ Vector(wdir)).normalized()
        rest = pb.bone.matrix_local.to_3x3()
        swing = rest.col[1].normalized().rotation_difference(dloc).to_matrix()
        m = (swing @ rest).to_4x4()
        m.translation = pb.matrix.translation
        pb.matrix = m
        bpy.context.view_layer.update()

    aim("mixamorig:%sArm" % side, E - S)
    aim("mixamorig:%sForeArm" % side, T - (arm.matrix_world @ fo.head))
    palm = arm.matrix_world @ arm.pose.bones["mixamorig:%sHand" % side].head
    el = arm.matrix_world @ fo.head
    ang = math.degrees((S - el).normalized().angle((palm - el).normalized()))
    hit = sum(1 for k in range(1, 9)
              if inside_horse(horse, S.lerp(el, k / 8.0))
              or inside_horse(horse, el.lerp(palm, k / 8.0)))
    return dict(station=[round(x, 5) for x in T],
                palm=[round(x, 5) for x in palm],
                miss_mm=round((palm - T).length * 1000, 1),
                elbow_deg=round(ang, 1), horse_hits=hit)


def main():
    bpy.ops.wm.read_homefile(use_empty=True)

    # the attack clips, and the one donor weapon a borrowed grip needs to read
    with bpy.data.libraries.load(UNITS_BLEND, link=False) as (src, dst):
        dst.actions = [a for a in src.actions if a.startswith("HE_")]
        dst.objects = ["he_swordsman_sword"]
    for a in bpy.data.actions:
        a.use_fake_user = True
    donor_sword = bpy.data.objects["he_swordsman_sword"]
    bpy.context.scene.collection.objects.link(donor_sword)

    report = []
    for i, U in enumerate(ROW):
        print("\n================ %s ================" % U["tag"])
        path = os.path.join(UNIT_DIR, U["blend"] + ".blend")

        objs, coll = append_all(path)
        byname = {base(o.name): o for o in objs}
        arm = next(o for o in objs if o.type == 'ARMATURE'
                   and base(o.name).startswith("PSXRig"))
        hrig = next(o for o in objs if o.type == 'ARMATURE' and base(o.name) == "horse_rig")
        w = byname[U["weapon"]]
        wbone = w.parent_bone
        side = "Right" if "Right" in wbone else "Left"
        bpy.context.view_layer.update()
        seat0 = seat_frame(hrig, arm)

        # --- the mount: one held frame, then frozen -------------------------
        charge = U["kind"] == "asbuilt"
        hact = hrig.animation_data.action if hrig.animation_data else None
        assert hact is not None, "%s: the mount has no clip assigned" % U["tag"]
        assert base(hact.name) == ("Charge" if charge else "Idle"), \
            "%s: mount is on %s" % (U["tag"], hact.name)
        f0, f1 = [int(v) for v in hact.frame_range]
        if charge:
            best, bf = None, f0
            for f in range(f0, f1 + 1):
                bpy.context.scene.frame_set(f)
                bpy.context.view_layer.update()
                hooves = [hrig.matrix_world @ hrig.pose.bones["%sFoot.%s" % (a_, s_)].head
                          for a_ in ("Front", "Back") for s_ in ("L", "R")]
                spread = max(h.y for h in hooves) - min(h.y for h in hooves)
                if best is None or spread > best:
                    best, bf = spread, f
            print("[mount] Charge f%d of %d-%d, hoof spread %.3f m (max)" % (bf, f0, f1, best))
        else:
            bf = f0 + (f1 - f0) // 2
            print("[mount] Idle f%d of %d-%d" % (bf, f0, f1))
        bpy.context.scene.frame_set(bf)
        bpy.context.view_layer.update()
        freeze(hrig)

        seated = {pb.name: pb.matrix_basis.copy() for pb in arm.pose.bones}
        rec = dict(tag=U["tag"], blend=U["blend"], weapon=U["weapon"],
                   mount_clip=base(hact.name), mount_frame=bf, kind=U["kind"])

        # --- the ATTACK HOLD -------------------------------------------------
        if U["grip"] is None:
            rec["grip_source"] = "as built (couched charge -- his placement, untouched)"
        elif U["grip"].startswith("cfg:") or U["grip"].startswith("donor:"):
            _, f_, n_ = U["grip"].split(":")
            m, bone = cfg_grip(f_, n_)
            assert bone == wbone, "%s: grip is for %s, weapon hangs on %s" % (
                U["tag"], bone, wbone)
            w.matrix_basis = m
            rec["grip_source"] = ("his own stored attack grip"
                                  if U["grip"].startswith("cfg:")
                                  else "his stored attack grip on the same armory GLB (%s)" % n_)
        elif U["grip"].startswith("raised:"):
            # replay build_cavalry2's choice IN ITS OWN CONTEXT: it ran before any
            # arm was posed, and the score reads the weapon's world direction, so
            # the arm has to be back at rest or a different candidate can win.
            keep = {}
            for b in ("Shoulder", "Arm", "ForeArm", "Hand"):
                pb = arm.pose.bones["mixamorig:%s%s" % (side, b)]
                keep[pb.name] = pb.matrix_basis.copy()
                pb.matrix_basis = Matrix.Identity(4)
            bpy.context.view_layer.update()
            cands = sword_candidates()
            best = None
            for cn, cb in cands:
                w.matrix_basis = cb
                bpy.context.view_layer.update()
                ax_, _ = long_axis_local(w)
                z = abs((w.matrix_world.to_3x3() @ ax_).normalized().z)
                if best is None or z > best[0]:
                    best = (z, cn, cb)
            for n_, m_ in keep.items():
                arm.pose.bones[n_].matrix_basis = m_
            w.matrix_basis = best[2]
            bpy.context.view_layer.update()
            rec["grip_source"] = "his %s grip -- most raised of %d he placed" % (
                best[1], len(cands))
            print("[grip] %s" % rec["grip_source"])
        elif U["grip"].startswith("borrow:"):
            _, dn, frac = U["grip"].split(":")
            dcfg = {"he_swordsman_sword": "6_human_swordsman.json"}[dn]
            dm, _ = cfg_grip(dcfg, dn)
            borrow_grip(w, dm, donor_sword, arm, wbone, float(frac))
            rec["grip_source"] = "re-solved from his %s grip, hand %.0f%% up the haft" % (
                dn, float(frac) * 100)
        bpy.context.view_layer.update()

        # --- the APEX --------------------------------------------------------
        if U["kind"] == "asbuilt":
            rec["clip"] = "-"
            rec["frame"] = "-"
            rec["note"] = "the couch IS the attack moment; rider untouched"
        else:
            act = bpy.data.actions[U["clip"]]
            arm.animation_data_create()
            arm.animation_data.action = act
            if getattr(arm.animation_data, "action_slot", None) is None and act.slots:
                arm.animation_data.action_slot = act.slots[0]
            a0, a1 = [int(v) for v in act.frame_range]
            arm_len_ = (arm.pose.bones["mixamorig:%sArm" % side].length
                        + arm.pose.bones["mixamorig:%sForeArm" % side].length)
            if U["frame"] == "measure":
                # THE MID MOMENT OF THE SWING, which is what he asked for -- and
                # neither of the two obvious scores finds it.  Maximum forward reach
                # of the tip lands on the follow-through with the elbow at 173 deg
                # and extension 1.00, a locked-out mannequin; adding an extension
                # cap then throws it to f3, the wind-up, with the blade 0.23 m in
                # front of the chest.  A swing's middle is where the blade is
                # MOVING FASTEST, and that frame has a bent arm for free.
                sweep = []
                for f in range(a0, a1 + 1):
                    bpy.context.scene.frame_set(f)
                    bpy.context.view_layer.update()
                    tip, _ = tip_of(w)
                    sweep.append((f, tip.copy(),
                                  (arm.matrix_world
                                   @ arm.pose.bones["mixamorig:Spine1"].head).copy(),
                                  (arm.matrix_world
                                   @ arm.pose.bones["mixamorig:Hips"].head).copy(),
                                  (arm.matrix_world
                                   @ arm.pose.bones["mixamorig:%sArm" % side].head).copy(),
                                  (arm.matrix_world
                                   @ arm.pose.bones["mixamorig:%sHand" % side].head).copy()))
                bestf, bests = None, -9e9
                for k in range(1, len(sweep) - 1):
                    f, tip, chest, hips, shp_, hd_ = sweep[k]
                    fwd = (tip - chest).dot(Vector((0, -1, 0)))
                    if fwd < 0.15 or tip.z < hips.z + 0.02:
                        continue
                    if (shp_ - hd_).length / arm_len_ > 0.97:
                        continue
                    v = (sweep[k + 1][1] - sweep[k - 1][1]).length
                    if v > bests:
                        bestf, bests = f, v
                assert bestf is not None, "%s: no mid-swing frame survived" % U["tag"]
                fr = bestf
                print("[apex] %s: %s f%d of %d-%d -- fastest blade in the forward "
                      "half of the swing (%.3f m/frame)"
                      % (U["tag"], act.name, fr, a0, a1, bests))
            else:
                fr = int(U["frame"])
                print("[apex] %s: %s f%d of %d-%d (the settled beat)"
                      % (U["tag"], act.name, fr, a0, a1))
            bpy.context.scene.frame_set(fr)
            bpy.context.view_layer.update()
            frozen = {pb.name: pb.matrix_basis.copy() for pb in arm.pose.bones}
            arm.animation_data.action = None
            # THE SPLICE
            for pb in arm.pose.bones:
                short = pb.name.split(":")[-1]
                lower = any(short == k or short.endswith(k) for k in LOWER)
                pb.matrix_basis = seated[pb.name] if lower else frozen[pb.name]
            bpy.context.view_layer.update()
            rec["clip"] = act.name
            rec["frame"] = fr

        # --- the mounted one-hander licence, as a delta ----------------------
        rec["raise_deg"] = 0.0
        rec["raised"] = False
        if U["kind"] == "hand":
            sh = arm.matrix_world @ arm.pose.bones["mixamorig:%sArm" % side].head
            h0 = arm.matrix_world @ arm.pose.bones["mixamorig:%sHand" % side].head
            if h0.z < sh.z - 0.05:
                d = raise_about_shoulder(arm, side, sh.z + 0.09)
                h1 = arm.matrix_world @ arm.pose.bones["mixamorig:%sHand" % side].head
                print("[raise] %s: weapon arm swung %.0f deg about the shoulder, "
                      "hand z %.3f -> %.3f (shoulder %.3f)" % (U["tag"], d, h0.z, h1.z, sh.z))
                rec["raise_deg"], rec["raised"] = round(d, 1), True
            else:
                print("[raise] %s: hand at %.3f vs shoulder %.3f -- already up, "
                      "left as the clip put it" % (U["tag"], h0.z, sh.z))

        # --- THE RIDING HAND -------------------------------------------------
        if U["kind"] == "bow":
            rec["rein"] = None
            print("[rein] %s: archer -- both hands are on the bow, exempt by his ruling"
                  % U["tag"])
        else:
            horse = next(o for o in objs if o.type == 'MESH'
                         and o.name.split(".")[0] == "horse")
            rec["rein"] = place_rein_hand(arm, horse, "Left")
            print("[rein] %s: palm %.0f mm from the station, elbow %.0f deg, "
                  "%d horse hits" % (U["tag"], rec["rein"]["miss_mm"],
                                     rec["rein"]["elbow_deg"], rec["rein"]["horse_hits"]))
            assert rec["rein"]["miss_mm"] < 80.0, "%s: rein hand misses by %.0f mm" % (
                U["tag"], rec["rein"]["miss_mm"])
            assert 60.0 < rec["rein"]["elbow_deg"] < 130.0, (
                "%s: rein elbow at %.0f deg" % (U["tag"], rec["rein"]["elbow_deg"]))
            assert rec["rein"]["horse_hits"] == 0, (
                "%s: the rein arm is inside the horse" % U["tag"])

        # --- elbow cost, every unit -----------------------------------------
        el = arm.matrix_world @ arm.pose.bones["mixamorig:%sForeArm" % side].head
        hd = arm.matrix_world @ arm.pose.bones["mixamorig:%sHand" % side].head
        shp = arm.matrix_world @ arm.pose.bones["mixamorig:%sArm" % side].head
        chest = arm.matrix_world @ arm.pose.bones["mixamorig:Spine1"].head
        sx = -1.0 if side == "Right" else 1.0
        rec["elbow_above_hand_m"] = round(max(0.0, el.z - (hd.z + 0.10)), 4)
        rec["elbow_out_m"] = round(max(0.0, sx * (el.x - chest.x) - 0.26), 4)
        v1 = (shp - el).normalized()
        v2 = (hd - el).normalized()
        rec["elbow_deg"] = round(math.degrees(v1.angle(v2)), 1)
        arm_len = (arm.pose.bones["mixamorig:%sArm" % side].length
                   + arm.pose.bones["mixamorig:%sForeArm" % side].length)
        rec["extension"] = round((shp - hd).length / arm_len, 3)

        # --- the weapon gate --------------------------------------------------
        miss, alen = shaft_miss(w, arm, wbone)
        near = nearest_vertex(w, arm, wbone)
        rec["weapon_len_m"] = round(alen, 3)
        rec["shaft_miss_mm"] = round(miss * 1000, 1)
        rec["nearest_vertex_mm"] = round(near * 1000, 1)
        # A BOW IS NOT A POLE.  It is 1.85 m long, so a bare length test sends it
        # down the shaft-line branch and measures the distance from his fist to a
        # line through the limb tips -- which means nothing.  A bow is held in the
        # fist at the riser and is judged there, like a one-hander.
        rec["gate"] = "shaft" if (alen >= 1.20 and U["kind"] != "bow") else "nearest"
        rec["gate_mm"] = (rec["shaft_miss_mm"] if rec["gate"] == "shaft"
                          else rec["nearest_vertex_mm"])
        rec["gate_tol_mm"] = round(U["tol"] * 1000, 0)
        print("[gate] %s: %.2f m %s -- %s %.0f mm (tol %.0f)"
              % (U["tag"], alen, "pole" if rec["gate"] == "shaft" else "held in the fist",
                 rec["gate"],
                 rec["gate_mm"], rec["gate_tol_mm"]))

        # --- the seat has not moved ------------------------------------------
        seat1 = seat_frame(hrig, arm)
        d = (seat1 - seat0).length
        rec["seat_drift_mm"] = round(d * 1000, 4)
        assert d < 0.001, "%s: the seat moved %.2f mm" % (U["tag"], d * 1000)
        print("[seat] %s: hip in the Back-bone frame moved %.4f mm" % (U["tag"], d * 1000))

        # --- key it, then stand it in the row --------------------------------
        key_everything(arm, "CAV_ATK_%s_rider" % U["tag"])
        key_everything(hrig, "CAV_ATK_%s_mount" % U["tag"])
        hrig.location.x = i * SPACING
        bpy.context.view_layer.update()

        # --- a label at his feet ---------------------------------------------
        cu = bpy.data.curves.new("lbl_%s" % U["tag"], type='FONT')
        cu.body = U["tag"]
        cu.size = 0.19
        cu.align_x = 'CENTER'
        t = bpy.data.objects.new("label_%s" % U["tag"], cu)
        coll.objects.link(t)
        t.location = (i * SPACING, 1.35, 0.02)
        t.rotation_euler = (math.radians(90), 0, 0)
        rec["x"] = round(i * SPACING, 3)
        rec["side"] = side
        report.append(rec)

    bpy.data.objects.remove(donor_sword, do_unlink=True)

    # floor
    bpy.ops.mesh.primitive_plane_add(size=1.0,
                                     location=((len(ROW) - 1) * SPACING / 2, 0, 0))
    fl = bpy.context.object
    fl.name = "review_floor"
    fl.scale = (len(ROW) * SPACING, 8.0, 1.0)
    m = bpy.data.materials.new("review_floor_mat")
    m.use_nodes = True
    m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.30, 0.31, 0.33, 1)
    fl.data.materials.append(m)

    bpy.context.scene.frame_set(1)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=OUT)
    json.dump(report, open(REPORT, "w"), indent=1)
    rein = {}
    for r in report:
        if not r.get("rein"):
            continue
        # the station is solved BEFORE the unit is moved along the row, so it is
        # already in the mount's own frame -- horse at the origin, facing -Y
        rein[r["tag"]] = dict(mount_local=r["rein"]["station"],
                              miss_mm=r["rein"]["miss_mm"],
                              elbow_deg=r["rein"]["elbow_deg"])
    json.dump(dict(
        note=("Left (rein) hand station for every mounted human unit.  The reins "
              "terminate here.  mount_local is the world point with the row offset "
              "removed, i.e. the horse standing at the origin facing -Y."),
        law=("RIDING HAND LAW, Caleb 2026-08-22: on every mounted unit except the "
             "archer the free hand holds reins above the pommel and never floats "
             "off to the side."),
        shared=[round(sorted(v["mount_local"][k] for v in rein.values())[len(rein) // 2], 5)
                for k in range(3)],
        shared_note=("One point for the tack to terminate at, the median of the "
                     "per-unit stations.  They differ by up to 60 mm only because "
                     "the rider is not centred on the horse -- hip x is +26 mm on "
                     "the lance and +85 mm on the spear -- and because the charge "
                     "variants sit on a different gait."),
        units=rein),
        open(os.path.join(ROOT, "production", "rein_grip_point.json"), "w"), indent=1)
    print("\n[saved]", OUT)
    print("[report]", REPORT)


main()
