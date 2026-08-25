"""CLEAN-ROOM verify + render the mounted wave, and take the 44-px read.

    blender -b --factory-startup --python render_race_cavalry_check.py

Every blend is OPENED FROM DISK the way a consumer opens it -- a build script
cannot judge its own output (MOUNTS_README, 8/20: attempt 1 measured `Run 0.69%`
in its own session and reloaded from disk as a 0.707 m horse lying across X).

Renders go through Workbench with:
  * `view_transform = 'Standard'` -- Blender 5 renders through AgX by default and
    it crushes flat PSX texture by about a stop (blender_notes lesson 2);
  * `show_specular_highlight = False` -- the studiolight's specular lobe measured
    a bitumen-black pavise at L 105.0 in a three-quarter row against L 35.6
    face-on, a 3x lift depicting nothing.  These ship to a flat shader.

THE 44-PX READ is the section 3 judgment on the pavise, taken as a number: both
lizard variants are rendered at the RTS angle, downsampled to 44 px, alpha-
thresholded, and compared on silhouette AREA and OUTLINE WIDTH.  A mount silhouette
is what an RTS player sees; anything that does not survive 44 px is not on the
board.
"""
import json
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cavalry_lib as C                                              # noqa: E402

ROOT = C.ROOT
OUTDIR = os.path.join(ROOT, "production")
REPORT = os.path.join(ROOT, r"production\race_cavalry_verify.json")

BLENDS = {
    "undead_cavalry_skeleton":
        os.path.join(ROOT, r"assets\models\units\undead_army\undead_cavalry_skeleton.blend"),
    "lizard_cavalry_drake":
        os.path.join(ROOT, r"assets\models\units\lizardmen\lizard_cavalry_drake.blend"),
    "lizard_cavalry_drake_spearonly":
        os.path.join(ROOT, r"assets\models\units\lizardmen\lizard_cavalry_drake_spearonly.blend"),
    "tegnar_cavalry_umen_rider":
        os.path.join(ROOT, r"assets\models\units\tegnar\tegnar_cavalry_umen_rider.blend"),
}

#: the house roster angle.  At elevation 0 every flat prop is edge-on -- the
#: crossbow rendered as a single line and the shield as an outline -- and 20 deg
#: is also roughly the angle the RTS camera looks down at these men.
AZ_EL = [("front", 0.0, 12.0), ("side", 90.0, 12.0),
         ("rts", 40.0, 20.0), ("back", 180.0, 12.0)]


def setup_render(w, h):
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_WORKBENCH'
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.render.resolution_percentage = 100
    sc.render.film_transparent = True
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_mode = 'RGBA'
    try:
        sc.view_settings.view_transform = 'Standard'
    except Exception:                                                 # noqa: BLE001
        pass
    sh = sc.display.shading
    sh.light = 'STUDIO'
    sh.color_type = 'TEXTURE'
    sh.show_specular_highlight = False
    sh.show_cavity = True
    sh.show_shadows = True


def frame_all(az_deg, el_deg, pad=1.10):
    """An ORTHOGRAPHIC camera that always contains the whole rig.  `ortho_scale`
    applies to the LARGER pixel dimension -- a 420x760 portrait frame at ortho
    2.10 shows 1.16 m of WIDTH and cuts the hands off a 1.611 m T-pose."""
    bpy.context.view_layer.update()
    pts = []
    for o in bpy.data.objects:
        if o.type != 'MESH':
            continue
        pts += [o.matrix_world @ Vector(c) for c in o.bound_box]
    lo = Vector([min(p[i] for p in pts) for i in range(3)])
    hi = Vector([max(p[i] for p in pts) for i in range(3)])
    ctr = (lo + hi) * 0.5
    rad = (hi - lo).length * 0.5

    cam = bpy.data.objects.get("CavCam")
    if cam is None:
        cd = bpy.data.cameras.new("CavCam")
        cam = bpy.data.objects.new("CavCam", cd)
        bpy.context.scene.collection.objects.link(cam)
    cam.data.type = 'ORTHO'
    sc = bpy.context.scene
    aspect = max(sc.render.resolution_x, sc.render.resolution_y)
    cam.data.ortho_scale = 2.0 * rad * pad
    a, e = math.radians(az_deg), math.radians(el_deg)
    d = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
    cam.location = ctr + d * (rad * 6.0)
    cam.data.clip_start = 0.01
    cam.data.clip_end = rad * 20.0
    z = (cam.location - ctr).normalized()
    x = Vector((0, 0, 1)).cross(z).normalized()
    y = z.cross(x)
    m = cam.matrix_world.copy()
    for i, v in enumerate((x, y, z)):
        m[0][i], m[1][i], m[2][i] = v.x, v.y, v.z
    m.translation = cam.location
    cam.matrix_world = m
    sc.camera = cam
    return ctr, rad, aspect


def silhouette(path, size=44):
    """Alpha coverage of the rendered PNG, downsampled to `size` on its long side.

    Pure Python over `Image.pixels` -- and `image.pixels` on a BYTE image is
    ALREADY sRGB (byte/255).  Alpha is linear either way, which is why the read
    is taken on ALPHA and not on luminance."""
    img = bpy.data.images.load(path)
    w, h = img.size
    px = list(img.pixels)
    step_x = max(1, w // size)
    step_y = max(1, h // size)
    cols, rows_ = w // step_x, h // step_y
    cov = [[0.0] * cols for _ in range(rows_)]
    for ry in range(rows_):
        for rx in range(cols):
            s = 0.0
            n = 0
            for yy in range(ry * step_y, min(h, (ry + 1) * step_y)):
                base = (yy * w + rx * step_x) * 4
                for xx in range(step_x):
                    s += px[base + xx * 4 + 3]
                    n += 1
            cov[ry][rx] = s / max(1, n)
    bpy.data.images.remove(img)
    on = [(rx, ry) for ry in range(rows_) for rx in range(cols) if cov[ry][rx] >= 0.5]
    if not on:
        return dict(size=[cols, rows_], area=0, width=0, height=0)
    return dict(size=[cols, rows_], area=len(on),
                width=max(p[0] for p in on) - min(p[0] for p in on) + 1,
                height=max(p[1] for p in on) - min(p[1] for p in on) + 1,
                mean_cov=round(sum(sum(r) for r in cov) / (cols * rows_), 5))


def grip_block(arm):
    """Every bone-parented weapon on this rider, measured IN THE SHIPPING POSE.

    THE PALM INSTRUMENT MUST READ THE DEFORMED MESH ON A POSED FIGURE.
    `palm_frame.palm_frame()` takes the centroid from `body.data.vertices` -- the
    REST coordinates -- so on a seated rider it reads a hand that is metres from
    where the hand actually is.  That is why `build_race_cavalry.palm_at_rest()`
    re-opens the source blend at rest instead.  Measured off the EVALUATED mesh
    the datum is valid in ANY pose, and a bone-parented grip is pose-invariant by
    construction, so the mounted numbers must equal the foot unit's to the digit.
    Measured 2026-08-25 on `tg_umen_rider_sabre`: f 0.161079 / resid 126.492 mm /
    palm-to-surface 103.906 mm, identical seated and at rest.

    The transform CHANNELS are recorded raw.  A grip is master data -- Caleb's
    hand, inherited verbatim -- so the only honest regression test is a byte diff
    against the source, and that needs the numbers written down where a reader can
    do it without a Blender session."""
    import palm_frame as PF
    from mathutils import Vector as V
    body = None
    for o in bpy.data.objects:
        if o.type != 'MESH' or o.vertex_groups.get("mixamorig:RightHand") is None:
            continue
        if any(m.type == 'ARMATURE' and m.object == arm for m in o.modifiers):
            if body is None or len(o.data.vertices) > len(body.data.vertices):
                body = o
    out = {"body": body.name if body else None, "weapons": {}}
    if body is None:
        return out
    dg = bpy.context.evaluated_depsgraph_get()
    ev = body.evaluated_get(dg)
    me = ev.to_mesh()
    palms = {}
    for bone in ("mixamorig:RightHand", "mixamorig:LeftHand"):
        if body.vertex_groups.get(bone) is None:
            continue
        idx = PF.bone_verts(body, bone)
        pts = [ev.matrix_world @ me.vertices[i].co for i in idx]
        c = V((0, 0, 0))
        for p in pts:
            c += p
        palms[bone] = (c / len(pts), pts)
    ev.to_mesh_clear()
    for w in sorted((o for o in bpy.data.objects
                     if o.type == 'MESH' and o.parent == arm
                     and o.parent_type == 'BONE'), key=lambda o: o.name):
        rec = dict(bone=w.parent_bone,
                   matrix_parent_inverse_identity=(w.matrix_parent_inverse
                                                   == Matrix.Identity(4)),
                   rotation_mode=w.rotation_mode,
                   location=[float(v) for v in w.location],
                   rotation_quaternion=[float(v) for v in w.rotation_quaternion],
                   scale=[float(v) for v in w.scale],
                   world_len_m=round(max(w.dimensions), 5))
        pc = palms.get(w.parent_bone)
        if pc is not None:
            c, pts = pc
            haft = "sabre" in w.name
            f, resid = PF.station(w, c, haft)
            rec.update(haft_axis=haft, f=round(f, 6),
                       resid_mm=round(resid.length * 1000.0, 3),
                       palm_to_surface_mm=round(PF.surface_mm(w, c), 3),
                       nearest_hand_vert_mm=round(min(PF.surface_mm(w, p)
                                                      for p in pts), 3),
                       palm_centroid=[round(v, 5) for v in c])
        out["weapons"][w.name] = rec
    return out


def verdict(rec, scale):
    """PASS/FAIL, spelled out.  A report with no pass/fail field is how a broken
    number ships unseen -- `race_cavalry_report.json` carried a 769.6 mm palm
    error through a whole wave and nothing in the file said so."""
    g = []
    g.append(("seat error %.5f mm < 1.0" % rec["seat_err_mm"],
              rec["seat_err_mm"] < 1.0))
    g.append(("rein elbow %.4f deg vs his %.4f (<= 0.5)"
              % (rec["rein_elbow_deg"], C.HIS_ELBOW),
              abs(rec["rein_elbow_deg"] - C.HIS_ELBOW) <= 0.5))
    rp = rec.get("riding_pose_in_file") or {}
    if rp:
        worst = max(rp.values())
        g.append(("his seated pose is IN THE FILE: worst bone quat |d| %.6f "
                  "(<= 1e-4) %s" % (worst, sorted(rp.items())), worst <= 1e-4))
    if "anatomy_bad_frames" in rec:
        g.append(("anatomy bad frames %s" % rec["anatomy_bad_frames"],
                  not rec["anatomy_bad_frames"]))
    floor = -37.7 * scale
    for side, v in rec.get("knee", {}).items():
        if v.get("clear_mm") is not None:
            g.append(("%s knee clearance %.1f mm >= %.1f (his floor x scale)"
                      % (side, v["clear_mm"], floor), v["clear_mm"] >= floor))
    g.append(("no packed image over 1 MB: %s" % (rec.get("images_over_1MB") or "none"),
              not rec.get("images_over_1MB")))
    for wn, w in rec.get("grip", {}).get("weapons", {}).items():
        g.append(("%s bone-parented to %s, parent inverse identity"
                  % (wn, w["bone"]),
                  bool(w["bone"]) and w["matrix_parent_inverse_identity"]))
        g.append(("%s in QUATERNION mode" % wn, w["rotation_mode"] == 'QUATERNION'))
    rec["gates"] = [(t, bool(ok)) for t, ok in g]
    rec["verdict"] = "PASS" if all(ok for _, ok in g) else "FAIL"
    return rec["verdict"]


def one(tag, path):
    print("=" * 88)
    print(tag, path)
    bpy.ops.wm.open_mainfile(filepath=path)
    sc = bpy.context.scene
    sc.frame_set(1)
    bpy.context.view_layer.update()

    arm = next(o for o in bpy.data.objects
               if o.type == 'ARMATURE' and o.name.startswith("PSXRig"))
    mrig = arm.parent
    seat = next(o for o in bpy.data.objects
                if o.name.startswith("SEAT") and o.parent == mrig)
    # THE ANIMAL IS THE BIGGEST MESH ON THE MOUNT RIG, NOT THE FIRST ONE.
    # `next(... o.parent == mrig)` takes the first in bpy.data.objects order,
    # which is ALPHABETICAL: on undead_cavalry_skeleton that is
    # `tack_blanket_undead`, and the knee-vs-barrel gate was measuring the
    # rider's knee against a SADDLE BLANKET (-5.1 / +29.2 mm) instead of the
    # horse (-24.1 / +66.4 mm, which is what build_race_cavalry.py measured
    # against `spec["mount"]` and published).  Both verdicts happen to agree
    # today; a gate that reads the wrong object is still not a gate.  The drake
    # and the tegnar horse have only one mesh each, so nothing else moves.
    mount = max((o for o in bpy.data.objects
                 if o.type == 'MESH' and o.parent == mrig),
                key=lambda o: len(o.data.vertices))
    scale = round(arm.matrix_world.to_scale()[0], 4)

    for o in bpy.data.objects:
        if o.type == 'MESH':
            o.data.calc_loop_triangles()
    rec = dict(
        blend=path, bytes=os.path.getsize(path),
        rider=arm.name, mount=mount.name, mount_rig=mrig.name,
        rider_world_scale=scale,
        parent_bone=arm.parent_bone,
        seat_marker=seat.name,
        seat_err_mm=round(C.seat_error_mm(arm, seat, scale), 5),
        rein_elbow_deg=round(C.rein_elbow_deg(arm), 4),
        tris=sum(len(o.data.loop_triangles) for o in bpy.data.objects
                 if o.type == 'MESH'),
        meshes=sorted(o.name for o in bpy.data.objects if o.type == 'MESH'),
        actions=sorted(a.name for a in bpy.data.actions),
        images={i.name: (list(i.size), i.packed_file.size if i.packed_file else None)
                for i in bpy.data.images if i.name != "Render Result"},
    )
    rec["knee"] = {k: {kk: (round(vv, 4) if isinstance(vv, float) else vv)
                       for kk, vv in v.items()}
                   for k, v in C.knee_vs_barrel(arm, mount, scale=scale).items()}
    # DOES THE FILE ITSELF STILL CARRY HIS SEATED POSE?  `rein_elbow_deg` above
    # is the symptom; this is the cause, per bone, so nobody has to guess.
    rec["riding_pose_in_file"] = {
        b: round(max(abs(x - y) for x, y in
                     zip(arm.pose.bones[b].rotation_quaternion,
                         r["rotation_quaternion"])), 6)
        for b, r in C.RIDING_POSE.items() if b in arm.pose.bones}
    rec["rider_action_in_file"] = (arm.animation_data.action.name
                                   if arm.animation_data and arm.animation_data.action
                                   else None)

    # THE SHIPPING STATE, RENDERED BEFORE THIS TOOL TOUCHES THE POSE.
    # Everything below plays the beat and then WRITES the riding pose back, so
    # every panel this file has ever produced shows a pose the TOOL supplied.
    # On 2026-08-25 that hid a real regression: undead_cavalry_skeleton.blend and
    # both lizard drakes were saved with the rider at IDENTITY -- rein elbow
    # 179.0840 against his 125.2854, knees inside the animal -- and the four
    # panels still showed a correctly seated rider.  A render that does not show
    # what the file holds is not evidence.
    setup_render(560, 560)
    frame_all(40.0, 20.0)
    p_open = os.path.join(OUTDIR, "cav_%s_asopened.png" % tag)
    bpy.context.scene.render.filepath = p_open
    bpy.ops.render.render(write_still=True)
    rec["render_asopened"] = p_open
    rec["render_pose_note"] = ("cav_%s_asopened.png is the file's OWN pose. The "
                               "four AZ_EL panels are rendered after this tool "
                               "plays the beat and writes production/"
                               "mounted_riding_pose.json back, so they show the "
                               "figure as it will be posed, not as it is stored."
                               % tag)

    beat = next((a for a in bpy.data.actions if a.name.startswith("CAV_BEAT")), None)
    if beat is not None:
        rec["beat"] = beat.name
        rec["anatomy_bad_frames"] = C.anatomy_bad_frames(arm, mrig, beat)
        arm.animation_data.action = None
        C.write_riding_pose(arm)
        sc.frame_set(1)
        bpy.context.view_layer.update()
    over = {n: v for n, v in rec["images"].items() if v[1] and v[1] > 1024 * 1024}
    rec["images_over_1MB"] = over
    rec["grip"] = grip_block(arm)
    v = verdict(rec, scale)
    print("   scale %.4f  seat %.5f mm  rein %.4f deg  tris %d  bytes %d"
          % (scale, rec["seat_err_mm"], rec["rein_elbow_deg"], rec["tris"],
             rec["bytes"]))
    print("   knee %s" % {k: v_["clear_mm"] for k, v_ in rec["knee"].items()})
    print("   actions %s" % rec["actions"])
    print("   images %s   over 1MB: %s" % (rec["images"], over or "none"))
    for wn, w in rec["grip"]["weapons"].items():
        print("   grip %-24s bone %-22s f %s  resid %s mm  palm->surf %s mm  "
              "nearest hand vert %s mm"
              % (wn, w["bone"], w.get("f"), w.get("resid_mm"),
                 w.get("palm_to_surface_mm"), w.get("nearest_hand_vert_mm")))
    print("   VERDICT %s" % v)
    for txt, ok in rec["gates"]:
        print("      [%s] %s" % ("ok" if ok else "XX", txt))

    # ---- renders ----------------------------------------------------------
    setup_render(560, 560)
    rec["renders"] = {}
    for name, az, el in AZ_EL:
        frame_all(az, el)
        p = os.path.join(OUTDIR, "cav_%s_%s.png" % (tag, name))
        bpy.context.scene.render.filepath = p
        bpy.ops.render.render(write_still=True)
        rec["renders"][name] = p
    # the 44-px read, always at the RTS angle
    setup_render(352, 352)
    frame_all(40.0, 20.0)
    p44 = os.path.join(OUTDIR, "cav_%s_rts352.png" % tag)
    bpy.context.scene.render.filepath = p44
    bpy.ops.render.render(write_still=True)
    rec["read44"] = silhouette(p44, 44)
    print("   44 px read: %s" % rec["read44"])
    return rec


def main():
    # OPTIONAL TAG FILTER, and the existing report is MERGED not clobbered.
    # Re-running one blend must not delete another's verdict -- and re-running
    # every blend to refresh one is not free either: each opens a file another
    # agent may own.  `-- <tag> [<tag> ...]`.
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    want = [a for a in argv if a in BLENDS] or list(BLENDS)
    out = {}
    if os.path.exists(REPORT):
        try:
            out = json.load(open(REPORT))
        except Exception:                                             # noqa: BLE001
            out = {}
    for tag in want:
        path = BLENDS[tag]
        if not os.path.exists(path):
            out[tag] = {"MISSING": path}
            continue
        out[tag] = one(tag, path)
    a = out.get("lizard_cavalry_drake", {}).get("read44")
    b = out.get("lizard_cavalry_drake_spearonly", {}).get("read44")
    if a and b:
        out["pavise_judgment"] = dict(
            question=("research 3.4 makes the pavise the Dreadfen line's whole 44-px "
                      "read -- 'a tall oval slab beside the body, instantly legible, "
                      "and nothing else on the board has it'.  Mounted, the rein-hand "
                      "law owns the left hand, so it is either slung or dropped."),
            pavise_back=a, spear_only=b,
            area_delta=a["area"] - b["area"],
            area_delta_pct=round(100.0 * (a["area"] - b["area"]) / max(1, b["area"]), 1),
            width_delta=a["width"] - b["width"],
            height_delta=a["height"] - b["height"])
        print("\n=== PAVISE, THE 44 PX READ")
        print("    pavise_back  area %d px  %d x %d"
              % (a["area"], a["width"], a["height"]))
        print("    spear_only   area %d px  %d x %d"
              % (b["area"], b["width"], b["height"]))
        print("    delta        %+d px (%+.1f%%)  width %+d  height %+d"
              % (out["pavise_judgment"]["area_delta"],
                 out["pavise_judgment"]["area_delta_pct"],
                 out["pavise_judgment"]["width_delta"],
                 out["pavise_judgment"]["height_delta"]))
    json.dump(out, open(REPORT, "w"), indent=1)
    print("\n[written]", REPORT)


# A BARE `main()` AT MODULE SCOPE MEANS THIS FILE CANNOT BE IMPORTED.
# `render_horde_cavalry_check.py` reuses `one()` -- the whole point of which is
# that ONE clean-room instrument judges every mounted unit, race or horde -- and
# the import alone re-rendered all four RACE blends and rewrote
# `race_cavalry_verify.json`, on a night when another window owns that wave.
# (Nothing was lost: it is a regeneration by the same read-only tool and all four
# still verdict PASS.  It could as easily have raced with that window's write.)
# The guard costs nothing and the command line is unchanged.
if __name__ == "__main__":
    main()
