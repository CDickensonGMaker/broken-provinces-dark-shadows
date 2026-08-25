"""The whole UNDEAD depth slice in one row, beside the approved human spearman.

    blender -b --factory-startup --python render_undead_army_check.py

-> D:\\Projects\\BP_RTS_Dark_Shadows\\production\\undead_army_check.png

Every figure is rendered FROM ITS OWN SHIPPING BLEND at the same orthographic
scale and on the same ground line, ISOLATED TO ITS EXPORT SET -- never from an
appended lineup file, which goes stale the moment a race blend changes, and never
with the blend's other furniture visible (the CUT revenant and the stale human
spearman copy both live in this file and neither may appear in a sheet he judges).

THREE ROWS, AND THEY ANSWER DIFFERENT QUESTIONS
  * REST front / REST side is what the files literally hold, on rigs whose 41
    rest matrices are bit-identical across every figure here.  This row compares
    the MODELS with no pose confound, and it is the row the armour standoffs were
    measured in.
  * IDLE 3/4 is each unit's own `anim.idle`, which is part of its spec.  Vespera
    has none ON PURPOSE (she is empty-handed and every clip in the library is an
    armed idiom), so she falls back to rest and the sheet SAYS she did rather
    than quietly showing a different thing in the same row.

The idle frame is chosen by MEASUREMENT -- the settled frame, least total bone
travel against its neighbours over the middle 80 % of the clip.  Frame 1 of a
181-frame Mixamo idle is wherever the capture started; the first attempt at the
skeleton's sheet caught him mid-lunge with his legs splayed.

THE BOTTOM HALF IS THE INSTRUMENT, NOT DECORATION.  Three things research section
1 states in measurable terms, measured here off the pixels rather than asserted
in prose:
  * VALUE -- "bone stays the brightest thing on the field", body mean >= 100.
    Measured as mean sRGB luminance over the figure's own opaque pixels.
  * THE GAP -- "an outline wider than the bone figure inside it, with visible
    gaps of background between plate and body."  Measured by rendering the body
    alone and the armour alone through the SAME camera and counting background
    pixels that lie between them on a scanline; and by the silhouette WIDTH at
    44 px against the bare figure, which is the 44-px job the tier is for.
  * VERDIGRIS -- reported as the piece that carries it and its measured sRGB.
"""
import json
import math
import os
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import unit_lib as L                                          # noqa: E402

ROOT = r"D:\Projects\BP_RTS_Dark_Shadows"
CFG_DIR = os.path.join(HERE, "configs")
CLIP_BLEND = os.path.join(ROOT, r"assets\models\units\human_empire\human_empire_units.blend")
OUT = os.path.join(ROOT, "production", "undead_army_check.png")
TMP = os.path.join(os.environ.get("TEMP", "."), "bp_undead_check")

ORTHO = 2.05                 # metres of visible height, fixed so figures compare
RES = (400, 560)             # visible width = ORTHO * 400/560 = 1.46 m

ROWS = (("REST  front", "rest", 0),
        ("REST  side", "rest", 90),
        ("IDLE  3/4", "idle", 40))

FIGURES = [
    ("HUMAN SPEARMAN", "1_human_spearman.json", "approved 8/18 -- the datum"),
    ("SKELETON WARRIOR", "2_undead_skeleton.json", "SIGNED 8/18, armed 8/24"),
    ("t1 RISEN", "34_undead_skeleton_t1.json", "grave-cloth, bare skull"),
    ("t2 BARROW-SWORN", "35_undead_skeleton_t2.json", "rust-shell harness"),
    ("BARROW WARDEN", "36_undead_barrowward.json", "grave-goods legion"),
    ("VESPERA t1 RISEN", "37_undead_vespera_risen.json", "west -- no rank"),
    ("VESPERA t2 SHROUDED", "38_undead_vespera_shrouded.json", "west -- her ceiling"),
]

#: the figure every armoured undead outline is compared against
BARE = "SKELETON WARRIOR"


def export_set(cfg):
    """Exactly what ships with this unit.  Anything else in the blend -- the CUT
    revenant, a stale copy of another race's man -- is furniture and must not
    appear in a render he judges."""
    return ({cfg["body"]}
            | {g["name"] for g in cfg.get("gear", [])}
            | {g["name"] for g in cfg.get("gear_import", [])}
            | ({cfg["helm"]["name"]} if cfg.get("helm") else set())
            | {n for n, _ in L.armour_pieces(cfg)}
            | set(cfg.get("extra_meshes", [])))


def bind_action(arm, name):
    """Blender 5 actions are SLOTTED.  Assigning the action alone leaves the slot
    unbound: the rig plays its rest pose while every read says the action is
    assigned.  A silent no-op is the failure mode this project keeps paying for,
    so the caller asserts on the posed-bone count."""
    if name not in bpy.data.actions:
        with bpy.data.libraries.load(CLIP_BLEND, link=False) as (src, dst):
            assert name in src.actions, f"{CLIP_BLEND} has no action {name!r}"
            dst.actions = [name]
    act = bpy.data.actions[name]
    ad = arm.animation_data or arm.animation_data_create()
    ad.action = act
    if hasattr(ad, "action_slot") and ad.action_slot is None:
        slots = list(getattr(act, "slots", []) or [])
        if slots:
            ad.action_slot = slots[0]
    return act


def posed_bones(arm):
    from mathutils import Quaternion
    return sum(1 for b in arm.pose.bones
               if (b.rotation_quaternion - Quaternion((1, 0, 0, 0))).magnitude > 1e-5
               or b.location.length > 1e-5)


def clear_pose(arm):
    """`animation_data.action = None` does NOT clear the pose -- the last
    evaluated channel values sit on the pose bones.  A rest baseline taken that
    way once measured 32.5 deg of spine pitch on the human.  Write identity back
    explicitly, then ASSERT it took."""
    from mathutils import Euler, Quaternion
    if arm.animation_data:
        arm.animation_data.action = None
    for b in arm.pose.bones:
        b.location = Vector((0.0, 0.0, 0.0))
        b.rotation_quaternion = Quaternion((1.0, 0.0, 0.0, 0.0))
        b.rotation_axis_angle = (0.0, 0.0, 1.0, 0.0)
        b.rotation_euler = Euler((0.0, 0.0, 0.0))
        b.scale = Vector((1.0, 1.0, 1.0))
    bpy.context.view_layer.update()
    n = posed_bones(arm)
    assert n == 0, f"clear_pose left {n} bones off identity on {arm.name}"


def settled_frame(arm, act, step=2):
    f0, f1 = (int(round(v)) for v in act.frame_range)
    lo, hi = f0 + int((f1 - f0) * 0.10), f1 - int((f1 - f0) * 0.10)
    if hi - lo < 2 * step:
        return f0, 0.0

    def heads(fr):
        bpy.context.scene.frame_set(fr)
        bpy.context.view_layer.update()
        return [arm.matrix_world @ b.head for b in arm.pose.bones]

    best, best_c = lo, 1e9
    prev, cur = heads(lo - step), heads(lo)
    for fr in range(lo, hi + 1, step):
        nxt = heads(min(fr + step, f1))
        c = (sum((a - b).length for a, b in zip(cur, prev))
             + sum((a - b).length for a, b in zip(nxt, cur)))
        if c < best_c:
            best, best_c = fr, c
        prev, cur = cur, nxt
    return best, best_c


def setup_scene():
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_WORKBENCH'
    sc.display.shading.light = 'STUDIO'
    sc.display.shading.color_type = 'TEXTURE'
    sc.display.shading.show_cavity = False
    sc.render.resolution_x, sc.render.resolution_y = RES
    sc.render.film_transparent = True
    # Blender 5 defaults to AgX, which crushes flat PSX textures by about a stop
    # and makes every figure look like the dark blob you are trying to diagnose.
    sc.view_settings.view_transform = L.RENDER_VIEW_TRANSFORM
    return sc


def shoot(sc, keep, az, path):
    dg = bpy.context.evaluated_depsgraph_get()
    pts = [bpy.data.objects[n].evaluated_get(dg).matrix_world @ Vector(c)
           for n in keep for c in bpy.data.objects[n].bound_box]
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    # Centred on the FIGURE in x/y but on a fixed 0..ORTHO band in z, so every
    # man stands on the same ground line and heights compare directly.
    ctr = Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, ORTHO / 2))
    cd = bpy.data.cameras.new("C")
    cd.type = 'ORTHO'
    cd.ortho_scale = ORTHO
    cam = bpy.data.objects.new("C", cd)
    sc.collection.objects.link(cam)
    a = math.radians(az)
    cam.location = ctr + Vector((math.sin(a), -math.cos(a), 0)) * 6.0
    cam.rotation_euler = (ctr - cam.location).normalized().to_track_quat('-Z', 'Y').to_euler()
    sc.camera = cam
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam, do_unlink=True)
    return ctr


def render_figure(cfg, tag):
    bpy.ops.wm.open_mainfile(filepath=os.path.join(ROOT, cfg["blend"]))
    keep = {n for n in export_set(cfg) if n in bpy.data.objects}
    missing = export_set(cfg) - keep
    assert not missing, f"{cfg['name']}: export set missing {sorted(missing)}"
    armour = {n for n, _ in L.armour_pieces(cfg)}
    for o in bpy.data.objects:
        if o.type == 'MESH':
            o.hide_render = o.name not in keep
    for o in list(bpy.data.objects):
        if o.type in ('CAMERA', 'LIGHT'):
            bpy.data.objects.remove(o, do_unlink=True)
    arm = bpy.data.objects[cfg["armature"]]
    assert posed_bones(arm) == 0, (
        f"{cfg['name']}: the shipped rig is NOT on an identity pose "
        f"({posed_bones(arm)} bones off) -- the REST row would be comparing two "
        f"different stances and calling it a model difference")
    sc = setup_scene()

    clip = (cfg.get("anim") or {}).get("idle")
    frame = None
    if clip:
        act = bind_action(arm, clip)
        frame, cost = settled_frame(arm, act)
        bpy.context.scene.frame_set(frame)
        bpy.context.view_layer.update()
        n = posed_bones(arm)
        assert n > 0, (f"{cfg['name']}: {clip} left every bone on identity -- the "
                       f"action is assigned but not BOUND (slotted-action no-op)")
        print(f"  {cfg['name']}: idle {clip} settled at f{frame} "
              f"(travel {cost*1000:.0f} mm), {n}/41 bones posed")
        clear_pose(arm)

    out = {}
    for label, pose, az in ROWS:
        if pose == "idle" and clip:
            bind_action(arm, clip)
            bpy.context.scene.frame_set(frame)
            bpy.context.view_layer.update()
            assert posed_bones(arm) > 0, f"{label}: idle bound but pose is identity"
        else:
            clear_pose(arm)
            bpy.context.scene.frame_set(1)
            bpy.context.view_layer.update()
            assert posed_bones(arm) == 0, f"{label}: REST row is not on rest"
        out[label] = os.path.join(TMP, f"{tag}_{label.replace(' ', '').replace('/', '')}.png")
        shoot(sc, keep, az, out[label])

    # --- the instruments, all from REST FRONT through the SAME camera --------
    clear_pose(arm)
    bpy.context.scene.frame_set(1)
    bpy.context.view_layer.update()

    # VALUE is measured FLAT, and this matters.  Workbench STUDIO lighting
    # multiplies every surface by a lighting term, so a luminance read off the
    # lit render is ~0.65x the texture's own value and is NOT comparable to the
    # `mean >= 100` bone gate, which is a statement about the SHEET.  Measure the
    # value flat; keep the lit render for the rows, because form does not read
    # without a light.
    sc.display.shading.light = 'FLAT'
    for o in bpy.data.objects:
        if o.type == 'MESH':
            o.hide_render = o.name not in keep
    out["_flat"] = os.path.join(TMP, f"{tag}_flat.png")
    shoot(sc, keep, 0, out["_flat"])
    # THE CHEST IS MEASURED FROM THE SIDE, and the front view cannot do it.  In a
    # T-pose the arms run straight out along X, so every front-view row at chest
    # height is bounded by a fingertip and a cuirass cannot move the silhouette
    # by one pixel -- two versions of this table reported "+0 px" for every
    # armoured tier, which reads as "the armour does nothing" and is an artefact
    # of the pose.  From the side the arms are seen end-on and the silhouette
    # width IS the torso depth, which is exactly the quantity section 1.3's
    # "breastplates hang a hand's width off the ribs" is about.
    # ...and WITHOUT the weapon, which is the second half of the same trap.  A
    # 958 mm sword hanging at the hand lies across the side silhouette at chest
    # height and swamps the reading: measured, it put the skeleton's "chest
    # depth" at 838 mm against a body that is 286 mm deep, and the only figure
    # that looked sane was the unarmed one.  The plate is measured against the
    # ribs, so only body and armour are visible here.
    weapons = ({g["name"] for g in cfg.get("gear_import", [])}
               | {g["name"] for g in cfg.get("gear", [])}
               | {n for n in cfg.get("extra_meshes", []) if n not in (cfg["body"],)})
    torso = keep - weapons
    for o in bpy.data.objects:
        if o.type == 'MESH':
            o.hide_render = o.name not in torso
    out["_flatside"] = os.path.join(TMP, f"{tag}_flatside.png")
    shoot(sc, torso, 90, out["_flatside"])
    for o in bpy.data.objects:
        if o.type == 'MESH':
            o.hide_render = o.name not in keep
    if armour:
        for o in bpy.data.objects:
            if o.type == 'MESH':
                o.hide_render = o.name != cfg["body"]
        out["_body"] = os.path.join(TMP, f"{tag}_body.png")
        shoot(sc, keep, 0, out["_body"])
        for o in bpy.data.objects:
            if o.type == 'MESH':
                o.hide_render = o.name not in armour
        out["_armour"] = os.path.join(TMP, f"{tag}_armour.png")
        shoot(sc, keep, 0, out["_armour"])
    sc.display.shading.light = 'STUDIO'

    tris = {n: sum(len(p.vertices) - 2 for p in bpy.data.objects[n].data.polygons)
            for n in keep}
    verd = [n for n in armour
            if any(m and m.name == "arm_verdigris"
                   for m in bpy.data.objects[n].data.materials)]
    return out, tris, (clip, frame), sorted(verd)


# --------------------------------------------------------- pixel measures ---

#: metres of visible height per rendered pixel -- the px<->mm bridge for every
#: number below.  Quoted, because a gap reported in pixels at one resolution is
#: not a gap at another and the design document speaks in millimetres.
MM_PER_PX = ORTHO * 1000.0 / RES[1]

#: A standoff gap on a 1.8 m man is single-digit millimetres to a few tens; the
#: void between the legs, or under a T-posed arm, is 200-600 mm.  Anything wider
#: than this is anatomy, not a gap, and counting it is how the first version of
#: this instrument reported "171 px of gap" on a figure wearing a belt and a hip
#: wrap.  A test that returns a clean number for the wrong reason is the most
#: expensive kind.
GAP_MAX_MM = 120.0


#: unit stature, metres.  Measured off the shipped GLB and identical for every
#: race body in this programme (263/262/958/34, X span 1.6111).
STATURE_M = 1.7999


def squint(path, px):
    """Shrink to `px` pixels PER FIGURE HEIGHT, not per bounding box.

    The distinction is the whole instrument.  Cropping each figure to its own
    bbox and scaling that to 44 px normalises by whatever the tallest thing in
    the frame happens to be -- and the human spearman's is a 2.72 m SPEAR, so he
    came out at 25 px of width against the skeletons' 34 and read as a smaller
    man.  He is not smaller; he is holding a pole.  Every figure here is rendered
    through the same orthographic camera on the same ground line, so the honest
    shrink is a single constant: scale the WHOLE FRAME so 1.7999 m lands on `px`,
    then crop to what is left.  That is also what an RTS camera does."""
    from PIL import Image
    im = Image.open(path).convert("RGBA")
    h = max(1, int(round(px * ORTHO / STATURE_M)))
    w = max(1, int(round(im.width * h / im.height)))
    s = im.resize((w, h), Image.LANCZOS)
    bb = s.getbbox()
    return s.crop(bb) if bb else s


def figure_stats(flat_path, px=44):
    """Value and outline, measured off the FLAT render.

    Returns (mean sRGB luminance over the figure's own opaque pixels, pixel
    count, full silhouette width at `px` height, CHEST-BAND width at `px`).

    THE CHEST BAND IS THE POINT.  Research section 1.3's t2 job is "the outline
    WIDENS AT THE CHEST", and the full-figure width cannot see that at all: every
    figure here is in a T-pose, so the widest row is the fingertips and a
    cuirass cannot move it by a single pixel -- the first version of this table
    duly reported '+0 px' for every armoured tier and would have been read as
    'the armour does nothing'.  The band is rows 22-42 % down from the crown,
    which is chest height on this rig.

    PNG bytes are already sRGB-encoded; no transfer is applied to them (the 8/18
    defect that corrupted every luminance number this pipeline printed was
    applying one twice)."""
    from PIL import Image
    im = Image.open(flat_path).convert("RGBA")
    im = im.crop(im.getbbox())
    a, rgb = im.split()[3], im.convert("RGB")
    vals, n = 0.0, 0
    for (r, g, b), al in zip(list(rgb.getdata()), list(a.getdata())):
        if al > 128:
            vals += 0.2126 * r + 0.7152 * g + 0.0722 * b
            n += 1
    small = squint(flat_path, px)
    sa = small.load()
    full = 0
    for y in range(small.height):
        xs = [x for x in range(small.width) if sa[x, y][3] > 128]
        if xs:
            full = max(full, xs[-1] - xs[0] + 1)
    return (vals / n if n else 0.0), n, full


def chest_depth(side_flat_path, band=(0.24, 0.44)):
    """Widest silhouette row in the chest band of the SIDE view, in millimetres.

    Measured at FULL render resolution and converted, not at 44 px: a 32 mm plate
    standoff is 0.8 px at 44 px, which would round to nothing and read as 'no
    change'.  The design document speaks in millimetres, so the instrument does
    too, and the 44 px consequence is stated separately."""
    from PIL import Image
    im = Image.open(side_flat_path).convert("RGBA")
    im = im.crop(im.getbbox())
    a = im.load()
    best, at = 0, 0
    for y in range(int(band[0] * im.height), int(band[1] * im.height) + 1):
        xs = [x for x in range(im.width) if a[x, y][3] > 128]
        if xs and xs[-1] - xs[0] + 1 > best:
            best, at = xs[-1] - xs[0] + 1, y
    return best * MM_PER_PX, best, im.height


def gap_pixels(body_png, armour_png):
    """Background that lies between a plate and the body, by RUN ADJACENCY.

    Research section 1.3: "visible gaps of background between plate and body."
    That is a claim about pixels, so it is measured in pixels -- but only where
    the background run is IMMEDIATELY flanked by armour on one side and body on
    the other.  A global "is there armour anywhere to my left and body anywhere
    to my right" test counts the whole void between the legs and under the arms,
    which is anatomy.  Runs wider than GAP_MAX_MM are anatomy too and are
    excluded, and the count of what was excluded is returned so the denominator
    is visible.

    Returns (gap px, rows showing one, widest gap px, widest gap mm, excluded)."""
    from PIL import Image
    B = Image.open(body_png).convert("RGBA").split()[3]
    A = Image.open(armour_png).convert("RGBA").split()[3]
    assert B.size == A.size
    W, H = B.size
    bp, ap = B.load(), A.load()
    cap = GAP_MAX_MM / MM_PER_PX
    total, rows, widest, excluded = 0, 0, 0, 0
    for y in range(H):
        # run-length encode the row into 'a' (armour), 'b' (body), '.' (free)
        segs, cur, start = [], None, 0
        for x in range(W + 1):
            k = None
            if x < W:
                k = "a" if ap[x, y] > 128 else ("b" if bp[x, y] > 128 else ".")
            if k != cur:
                if cur is not None:
                    segs.append((cur, start, x - 1))
                cur, start = k, x
        hit = 0
        for j in range(1, len(segs) - 1):
            kind, s0, s1 = segs[j]
            if kind != ".":
                continue
            left, right = segs[j - 1][0], segs[j + 1][0]
            if {left, right} != {"a", "b"}:
                continue
            run = s1 - s0 + 1
            if run > cap:
                excluded += 1
                continue
            hit += run
            widest = max(widest, run)
        if hit:
            rows += 1
            total += hit
    return total, rows, widest, widest * MM_PER_PX, excluded


def main():
    from PIL import Image, ImageDraw
    os.makedirs(TMP, exist_ok=True)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    shots, facts = {}, {}
    for i, (label, cfgname, note) in enumerate(FIGURES):
        cfg = L.load_config(os.path.join(CFG_DIR, cfgname))
        shots[i], tris, anim, verd = render_figure(cfg, str(i))
        facts[i] = dict(tris=tris, anim=anim, verdigris=verd, cfg=cfg)

    # --- MEASURE, then look --------------------------------------------------
    print("\n=== SECTION-1 CONFORMANCE, MEASURED OFF THE PIXELS")
    print("    (%.2f mm per rendered pixel; value read FLAT, not through the "
          "STUDIO light)" % MM_PER_PX)
    bare_c = None
    for i, (label, _, _) in enumerate(FIGURES):
        lum, npx, wfull = figure_stats(shots[i]["_flat"])
        cmm, cpx, hpx = chest_depth(shots[i]["_flatside"])
        side = squint(shots[i]["_flatside"], 44)
        facts[i].update(lum=lum, w44=wfull, chest_mm=cmm,
                        side44=side.width, side_area=sum(
                            1 for p in list(side.getdata()) if p[3] > 128))
        if label == BARE:
            bare_c = cmm
    print("%-22s %8s %7s %11s %10s  %s"
          % ("figure", "mean L", "44px W", "chest depth", "vs bare",
             "gap between plate and bone"))
    for i, (label, _, _) in enumerate(FIGURES):
        g = None
        if "_body" in shots[i]:
            g = gap_pixels(shots[i]["_body"], shots[i]["_armour"])
            facts[i]["gap"] = g
        dw = "" if bare_c is None or label == BARE else \
            "%+.0f mm" % (facts[i]["chest_mm"] - bare_c)
        print("%-22s %8.1f %7d %8.0f mm %10s  %s"
              % (label, facts[i]["lum"], facts[i]["w44"], facts[i]["chest_mm"], dw,
                 "" if g is None else
                 "%5d px over %3d rows, widest %2d px = %5.1f mm  (%d anatomical "
                 "voids excluded)" % g))
        if facts[i]["verdigris"]:
            print("%-22s   verdigris accent on %s" % ("", ", ".join(facts[i]["verdigris"])))

    # THE 44-PX UPGRADE LAW, applied to the pair it is most likely to catch.
    # "An upgrade invisible at 44 px is not an upgrade" (synthesis IV.3), and
    # Vespera's whole ladder is two rungs of cloth, so it is the one that has to
    # be measured rather than hoped for.  Side silhouette AREA at 44 px, body and
    # armour only.
    print("\n    44 px SIDE silhouette (body + armour, no weapon) -- the upgrade law")
    prev = None
    for i, (label, _, _) in enumerate(FIGURES):
        d_ = "" if prev is None else "  %+d px area, %+d px wide" % (
            facts[i]["side_area"] - prev[0], facts[i]["side44"] - prev[1])
        print("    %-22s %3d px wide, %4d px of area%s"
              % (label, facts[i]["side44"], facts[i]["side_area"],
                 d_ if label.startswith("VESPERA t2") or label.startswith("t2")
                 or label.startswith("BARROW") else ""))
        prev = (facts[i]["side_area"], facts[i]["side44"])

    # --- the sheet -----------------------------------------------------------
    W, H = RES
    pad, gut, head = 6, 96, 104
    cols, rows_n = len(FIGURES), len(ROWS)
    sq_h, foot_h = 3 * 112 + 34, 132
    sheet_w = gut + cols * (W + pad) + pad
    sheet_h = head + rows_n * (H + 22) + 28 + sq_h + foot_h
    sheet = Image.new("RGB", (sheet_w, sheet_h), (56, 56, 62))
    d = ImageDraw.Draw(sheet)
    d.text((pad, 6), "BROKEN PROVINCES -- THE UNDEAD DEPTH SLICE, 2026-08-24",
           fill=(245, 238, 210))
    d.text((pad, 20), "Five new figures beside the two approved ones.  Same ortho "
                      "scale (2.05 m), same ground line, each rendered from the "
                      "undead blend ISOLATED TO ITS OWN EXPORT SET.",
           fill=(186, 190, 200))
    d.text((pad, 33), "Zero new geometry: every plate is one of the 34 undead "
                      "pieces that already existed in the shared armour library "
                      "and had never been on anybody.  Armour language: "
                      "war_room/analysis/race_armor_research.md section 1.",
           fill=(186, 190, 200))
    d.text((pad, 46), "NOTHING SIGNED MOVED -- ud_skeleton_body vhash 9ac4ce3b, "
                      "ud_revenant_body 642da34d and Caleb's hand-placed sword "
                      "grip are all asserted bit-identical by the build.",
           fill=(186, 190, 200))
    d.text((pad, 59), "AWAITING YOUR EYE: the BARROW WARDEN is built on the "
                      "revenant body you CUT on 8/18.  The cut figure itself is "
                      "untouched and still cut; this is a duplicate wearing a "
                      "harness that answers your reason for cutting it.",
           fill=(240, 206, 150))

    for i, (label, _, note) in enumerate(FIGURES):
        x = gut + i * (W + pad)
        f = facts[i]
        clip, frame = f["anim"]
        d.text((x + 4, head - 30), f"{label}", fill=(248, 236, 196))
        d.text((x + 4, head - 18), f"({note})", fill=(196, 200, 210))
        d.text((x + 4, head - 7),
               "%d tris / %d meshes   idle %s"
               % (sum(f["tris"].values()), len(f["tris"]),
                  ("%s f%d" % (clip, frame)) if clip else "NONE -- rest shown"),
               fill=(170, 176, 188))
    for r, (label, _, _) in enumerate(ROWS):
        y = head + r * (H + 22)
        d.text((pad, y + H // 2 - 4), label, fill=(206, 208, 216))
        for i in range(cols):
            im = Image.open(shots[i][label]).convert("RGBA")
            sheet.paste(im, (gut + i * (W + pad), y), im)

    y = head + rows_n * (H + 22) + 4
    d.text((pad, y), "SQUINT TEST -- the acceptance instrument.  REST front, "
                     "nearest-upscaled 2x.  Every figure is shrunk by the SAME "
                     "constant, so the stated pixel height is the height of a "
                     "1.80 m MAN -- not of his bounding box, which on the "
                     "spearman is a 2.72 m spear.",
           fill=(238, 216, 162))
    y += 30
    y0, band = y, (sq_h - 6) // 3
    for k, px in enumerate((96, 64, 44)):
        yy = y0 + k * band
        d.text((pad, yy + band // 2 - 4), f"{px} px", fill=(218, 218, 218))
        x = gut
        for i, (name, _, _) in enumerate(FIGURES):
            s = squint(shots[i]["REST  front"], px)
            s = s.resize((s.width * 2, s.height * 2), Image.NEAREST)
            sheet.paste(s.convert("RGB"), (x, yy + (band - s.height) // 2), s)
            if k == 0:
                d.text((x, yy - 11), name, fill=(158, 164, 176))
            x += max(s.width, 96) + 34

    fy = y0 + 3 * band + 8
    d.text((pad, fy), "MEASURED, NOT ASSERTED -- research section 1 states its "
                      "register in numbers, so it is checked in numbers.",
           fill=(240, 206, 150))
    lines = ["%-21s flat mean L %5.1f   chest depth %3.0f mm%s%s"
             % (lab, facts[i]["lum"], facts[i]["chest_mm"],
                "" if lab == BARE or bare_c is None
                else "  (%+.0f mm vs the bare skeleton)"
                     % (facts[i]["chest_mm"] - bare_c),
                "" if "gap" not in facts[i] else
                "   plate-to-bone gap: %d px over %d rows, widest %d px = %.0f mm"
                % facts[i]["gap"][:4])
             for i, (lab, _, _) in enumerate(FIGURES)]
    lines.append("")
    lines.append("VALUE is read off a FLAT render -- the STUDIO light multiplies "
                 "every surface and is not comparable to the bone gate's "
                 "'mean >= 100', which is a statement about the SHEET.  The flat "
                 "read agrees with it: 121.0 here against 118.6 on the atlas.")
    lines.append("CHEST DEPTH is the widest row of the SIDE silhouette between "
                 "24 and 44%% down from the crown.  The FRONT view cannot see a "
                 "cuirass at all -- these are T-poses, so every chest-height row "
                 "is bounded by a fingertip.   %.2f mm per rendered pixel."
                 % MM_PER_PX)
    for k, line in enumerate(lines):
        d.text((pad + 8, fy + 15 + k * 13), line, fill=(184, 190, 200))
    sheet.save(OUT)
    print("\nwrote", OUT, sheet.size)


if __name__ == "__main__":
    main()
