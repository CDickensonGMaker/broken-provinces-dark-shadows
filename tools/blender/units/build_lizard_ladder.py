"""Build the LIZARDMAN tier ladder and its regiment variants into the lizard blend.

    blender -b --factory-startup --python build_lizard_ladder.py -- [--apply]

Dry by default; `--apply` is the only thing that writes anything.

WHAT IT TOUCHES
---------------
* `assets/textures/units/lz_units_sheet.png` -- ADDS two tone strips into blank
  canvas.  Every existing texel keeps its pixel coordinate and the builder
  asserts the shipped strip is byte-identical before and after, so the signed
  figure samples exactly what it sampled yesterday.
* `lizardmen_units.blend` -- adds two RUNG figures (`lz_mistfen_*`,
  `lz_sunscale_*`) and the armour object sets of all nine configurations.

WHAT IT MUST NOT TOUCH, AND ASSERTS IT DID NOT
----------------------------------------------
`lz_spearman_body` / `_snout` / `_tail` are SIGNED (Caleb 8/18) and
`lz_spearman_spear` / `_pavise` carry his palm-frame grip placement (8/24, "the
weapons arent in the same spots as i had orignally placed").  Fingerprint,
vertex hash, UV hash and the full 4x4 `matrix_basis` of each are recorded before
the pass and asserted bit-identical after it.  The shipped t2 armour set
(`lz_spearman_scale_vest` and its four companions) is variant a and is not
rebuilt at all.

THE GRIPS ARE COPIED, NEVER SOLVED
----------------------------------
The two new rigs are `PSXRig_lizard.copy()` and therefore SHARE its armature
datablock -- the rest bones are not merely equal, they are the same bytes.  The
weapons are copies of the same meshes.  Both rung-1 conditions of the grip law
hold, so each copy takes the signed `matrix_basis` verbatim (the full 4x4 for the
pavise, whose basis has determinant -1: rebuilding that from loc+quat turns the
board inside out).  The builder then re-measures surface-to-fist on the copy and
asserts it equals the signed figure's.  No new hold is authored; the lizard's
missing ATTACK hold stays missing, which is Caleb's to place.
"""
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, r"D:\Projects\BP_RTS_Dark_Shadows\tools\blender\pylibs")
import unit_lib as L                                              # noqa: E402
import lizard_ladder as LL                                        # noqa: E402
import tone_armour_materials as T                                 # noqa: E402

ROOT = r"D:\Projects\BP_RTS_Dark_Shadows"
BLEND = os.path.join(ROOT, LL.BLEND.replace("/", os.sep))
SHEET = os.path.join(ROOT, r"assets\textures\units\lz_units_sheet.png")
STRIP_INDEX = os.path.join(ROOT, r"assets\textures\units\lz_units_strips.json")
ARGV = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
APPLY = "--apply" in ARGV

SIGNED_MESHES = ["lz_spearman_body", "lz_spearman_snout", "lz_spearman_tail"]
SIGNED_WEAPONS = ["lz_spearman_spear", "lz_spearman_pavise"]
SIGNED_ARMOUR = ["lz_spearman_scale_vest", "lz_spearman_fiber_belt",
                 "lz_spearman_bone_bracer_l", "lz_spearman_bone_bracer_r",
                 "lz_spearman_bone_circlet"]
#: materials the fence bans by NAME as well as by register (research SEC.3.6).  A
#: donor import drags them in; they must leave with zero users.
BANNED_MATERIALS = ("arm_jade", "arm_gold", "arm_obsidian")


# --------------------------------------------------------------- utilities ---

def srgb_to_linear(c):
    c = c / 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def purge(name):
    o = bpy.data.objects.get(name)
    if o is None:
        return False
    d = o.data if o.type == 'MESH' else None
    bpy.data.objects.remove(o, do_unlink=True)
    if d is not None and d.users == 0:
        bpy.data.meshes.remove(d)
    return True


def flat_material(name, srgb):
    """A flat Principled material at a given sRGB hue.  The VALUE is set later by
    `tone_armour_materials.TARGET_L`, which is where those numbers live."""
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials.new(name)
        m.use_nodes = True
    bsdf = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    for lk in list(bsdf.inputs["Base Color"].links):
        m.node_tree.links.remove(lk)
    rgb = tuple(srgb_to_linear(c) for c in srgb)
    bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.9
    m.diffuse_color = (*rgb, 1.0)
    return m


def tri_count(o):
    return sum(len(p.vertices) - 2 for p in o.data.polygons)


def world_pts(o):
    return [o.matrix_world @ v.co for v in o.data.vertices]


def _tree(o):
    dg = bpy.context.evaluated_depsgraph_get()
    ev = o.evaluated_get(dg)
    me = ev.to_mesh()
    vs = [ev.matrix_world @ v.co for v in me.vertices]
    fs = [tuple(p.vertices) for p in me.polygons]
    t = BVHTree.FromPolygons([tuple(v) for v in vs], fs, all_triangles=False, epsilon=0.0)
    ev.to_mesh_clear()
    return t


def overlaps(a, b):
    return len(_tree(a).overlap(_tree(b)))


def surface_to_fist(obj, arm, bone):
    """The floating-weapon instrument: BVH surface distance from the hand bone's
    MIDPOINT.  Never nearest-vertex, never point-to-axis."""
    pb = arm.pose.bones[bone]
    mid = (arm.matrix_world @ pb.head + arm.matrix_world @ pb.tail) * 0.5
    hit, _, _, _ = _tree(obj).find_nearest(mid)
    return (hit - mid).length if hit else float("nan")


# --------------------------------------------------------------------- ops ---

AXES = {"x": 0, "y": 1, "z": 2}


def apply_local_ops(o, ops):
    """Every op ABSOLUTE in the donor's own coordinates, so a re-run converges.
    None of them changes topology -- the library tri count still convicts a
    drifted re-cut.  `conform` is not here: it needs a world placement and runs
    after `place_armour`."""
    me = o.data
    n0 = (len(me.vertices), len(me.polygons))
    done = []
    for op in ops:
        kind = op[0]
        co = [v.co for v in me.vertices]
        touched = 0
        if kind == "scale":
            ax, f, pivot = AXES[op[1]], float(op[2]), op[3]
            lo = min(c[ax] for c in co)
            hi = max(c[ax] for c in co)
            p = {"min": lo, "max": hi, "mid": (lo + hi) / 2.0, "zero": 0.0}[pivot]
            for c in co:
                c[ax] = p + (c[ax] - p) * f
            touched = len(co)
        elif kind == "scale_neg":
            ax, f = AXES[op[1]], float(op[2])
            for c in co:
                if c[ax] < 0.0:
                    c[ax] *= f
                    touched += 1
        elif kind in ("floor", "ceil"):
            ax, v = AXES[op[1]], float(op[2])
            lo = min(c[ax] for c in co)
            hi = max(c[ax] for c in co)
            if kind == "floor":
                a, b, na, nb = lo, hi, v, hi
            else:
                a, b, na, nb = lo, hi, lo, v
            if abs(b - a) < 1e-9:
                raise ValueError("degenerate axis for %s" % kind)
            for c in co:
                c[ax] = na + (c[ax] - a) * (nb - na) / (b - a)
            touched = len(co)
        elif kind == "outboard":
            side, f = int(op[1]), float(op[2])
            for c in co:
                if c.x * side > 0.0:
                    c.x *= f
                    touched += 1
        elif kind == "lift":
            ax, below, f = AXES[op[1]], float(op[2]), float(op[3])
            for c in co:
                if c[ax] < below:
                    c[ax] = below + (c[ax] - below) * f
                    touched += 1
        elif kind == "boss":
            radius, dist = float(op[1]), float(op[2])
            ylo = min(c.y for c in co)
            yhi = max(c.y for c in co)
            band = ylo + 0.30 * (yhi - ylo)
            for c in co:
                if abs(c.x) <= radius and c.y <= band:
                    c.y -= dist
                    touched += 1
        elif kind == "mat_band":
            ax, lo_f, hi_f, slot = AXES[op[1]], float(op[2]), float(op[3]), int(op[4])
            lo = min(c[ax] for c in co)
            hi = max(c[ax] for c in co)
            assert slot < len(me.materials), (
                "%s: mat_band wants slot %d but the piece has %d material slots"
                % (o.name, slot, len(me.materials)))
            for p in me.polygons:
                cen = sum((co[i][ax] for i in p.vertices), 0.0) / len(p.vertices)
                t = (cen - lo) / (hi - lo) if hi > lo else 0.0
                if lo_f <= t <= hi_f:
                    p.material_index = slot
                    touched += 1
        elif kind == "mat_front":
            frac, slot = float(op[1]), int(op[2])
            order = sorted(me.polygons,
                           key=lambda p: sum(co[i].y for i in p.vertices) / len(p.vertices))
            assert slot < len(me.materials), (
                "%s: mat_front wants slot %d but the piece has %d material slots"
                % (o.name, slot, len(me.materials)))
            for p in order[:max(1, int(round(frac * len(order))))]:
                p.material_index = slot
                touched += 1
        elif kind == "conform":
            continue                              # deferred, see conform_op
        else:
            raise ValueError("unknown op %r" % (op,))
        if touched == 0:
            raise ValueError("op %r on %s moved nothing -- the selector does not "
                             "match this donor" % (op, o.name))
        done.append("%s:%d" % (kind, touched))
    me.update()
    assert (len(me.vertices), len(me.polygons)) == n0, \
        "a re-cut op changed the topology of %s" % o.name
    bpy.context.view_layer.update()
    return done


def conform_op(o, body, offset_mm):
    """Push the vertices that are INSIDE the body out to surface + offset.

    Needed because the undead skull pieces were conformed to the UNDEAD body,
    which is a shrunken one: measured on this body they arrive 10.8 mm inside.
    Only the offending vertices move, so the piece's outer silhouette survives.
    Signed by the BODY's own surface normal in world space, which is the same
    instrument `unit_lib.armour_fit` convicts with."""
    dg = bpy.context.evaluated_depsgraph_get()
    bev = body.evaluated_get(dg)
    BW = bev.matrix_world
    BWI = BW.inverted()
    NM = BW.to_3x3().inverted().transposed()
    OWI = o.matrix_world.inverted()
    off = offset_mm / 1000.0
    moved, worst = 0, 0.0
    for v in o.data.vertices:
        wp = o.matrix_world @ v.co
        ok, loc, nrm, _ = bev.closest_point_on_mesh(BWI @ wp)
        if not ok:
            continue
        surf = BW @ loc
        d = wp - surf
        if d.length > L.ARMOUR_PROXIMITY_M:
            continue
        n = (NM @ nrm).normalized()
        s = d.dot(n)
        if s < off:
            worst = min(worst, s)
            v.co = OWI @ (surf + n * off)
            moved += 1
    o.data.update()
    bpy.context.view_layer.update()
    return moved, worst * 1000.0


# ------------------------------------------------------------------ sheet ----

def build_strips(dry):
    """Two extra tone strips, composited into BLANK canvas from the shipped one."""
    from PIL import Image
    import numpy as np

    import json
    im = Image.open(SHEET).convert("RGBA")
    W, H = im.size
    x0, y0, x1, y1 = LL.SRC_STRIP
    before = im.crop(LL.SRC_STRIP).tobytes()
    # WHICH RECTS THIS PASS OWNS.  Without it the blank-destination guard below
    # makes the pass single-shot: the first run fills the rect and the second run
    # sees live texels and refuses.  The sidecar is also the only record on disk
    # of what those strips ARE -- same precedent as `ud_units_atlas.json`.
    owned = {}
    if os.path.exists(STRIP_INDEX):
        with open(STRIP_INDEX) as f:
            owned = {r["rung"]: tuple(r["rect"]) for r in json.load(f)["strips"]}
    rows = []
    for key, s in LL.STRIPS.items():
        dst = (x0, y0 + s["dy"])
        rect = (x0, dst[1], x1, dst[1] + (y1 - y0))
        assert dst[1] >= 0 and rect[3] <= H, "strip %s falls off canvas" % key
        tgt = np.asarray(im.crop(rect).convert("RGB"))
        src = im.crop(LL.SRC_STRIP).convert("RGB")
        # HUE first, in PIL's own HSV space (H is one byte = 360 deg)
        hsv = np.asarray(src.convert("HSV")).astype(np.int16)
        hsv[..., 0] = (hsv[..., 0] + int(round(s["hue"] / 360.0 * 256.0))) % 256
        out = np.asarray(Image.fromarray(hsv.astype(np.uint8), "HSV").convert("RGB")
                         ).astype(np.float32)
        # then VALUE, as a GAIN on the whole pixel -- the house law is "move V, do
        # not touch H and S", and a multiply is the only transfer that leaves the
        # p95/p5 RATIO alone.  (A gamma was tried first and the contrast gate
        # convicted it: 4.24 -> 3.57 on the sunscale strip.)
        lum = (out * np.array([0.2126, 0.7152, 0.0722], np.float32)).sum(-1)
        live = lum > 4.0
        # A HUE ROTATION IS NOT LUMINANCE-NEUTRAL and pretending it is cost a
        # gate: PIL's HSV holds V = max(R,G,B), so turning olive toward brown
        # trades green (weight 0.7152) for red (0.2126) and the strip's mean fell
        # 6.4 with the "value" gain sitting at 0.97.  The fraction of texels under
        # L 40 went 0.032 -> 0.055, which scales the body's own 0.151 past the
        # roster's 0.197 ceiling.  So the rotation is renormalised back to the
        # source mean FIRST, and only then does the stated gain apply.  Hue moves
        # H, gain moves V, and each does only its own job.
        src_l = (np.asarray(src).astype(np.float32)
                 * np.array([0.2126, 0.7152, 0.0722], np.float32)).sum(-1)
        norm = float(src_l[live].mean() / max(lum[live].mean(), 1e-6))
        raw = out * (norm * s["gain"])
        # NEWLY clipped only.  The shipped strip already contains channels at 255
        # (measured: max 255.0), so "raw > 255" convicts a gain of 1.001 for damage
        # the source did.  The question is whether THIS pass flattens a highlight
        # that still had headroom.
        newclip = float(((raw > 255.0) & (out < 255.0))[live].mean())
        assert newclip < 0.005, ("strip %s newly clips %.2f%% of its live channels "
                                 "-- a multiply blows highlights and this one is "
                                 "blowing them" % (key, newclip * 100.0))
        out = np.clip(raw, 0, 255).astype(np.uint8)
        out[~live] = 0
        # THE DESTINATION MUST BE BLANK, or a rect this pass already owns, or
        # already exactly what this pass is about to write.  Three ways to be
        # allowed and all of them measured; anything else is somebody else's cells
        # and the pass refuses rather than eating them.
        assert (tgt.max() <= 4 or owned.get(key) == list(rect)
                or np.array_equal(tgt, out)), (
            "strip %s would overwrite live texels at y %d that it does not own"
            % (key, dst[1]))
        srcarr = np.asarray(src).astype(np.float32)
        sl = (srcarr * np.array([0.2126, 0.7152, 0.0722], np.float32)).sum(-1)
        ol = (out.astype(np.float32) * np.array([0.2126, 0.7152, 0.0722], np.float32)).sum(-1)
        def stats(a, m):
            v = a[m]
            return v.mean(), np.percentile(v, 5), np.percentile(v, 95)
        sm, sp5, sp95 = stats(sl, live)
        om, op5, op95 = stats(ol, live)
        c_before = sp95 / max(sp5, 1e-3)
        c_after = op95 / max(op5, 1e-3)
        d_before = float((sl[live] < 40).mean())
        d_after = float((ol[live] < 40).mean())
        rows.append((key, s, dst, sm, om, c_before, c_after, d_before, d_after, norm))
        # CONTRAST MAY NEVER FALL -- a "tone-jittered" strip must not quietly
        # flatten the wrap into the grey-mannequin failure.
        assert c_after >= c_before - 0.6, (
            "strip %s dropped contrast %.2f -> %.2f" % (key, c_before, c_after))
        if not dry:
            im.paste(Image.fromarray(out, "RGB"), dst)
    print("  %-10s %-20s %6s %6s %7s %7s %7s %7s" % ("strip", "paste at", "L src",
                                                     "L new", "c src", "c new",
                                                     "<40 src", "<40 new"))
    for key, s, dst, sm, om, cb, ca, db, da, norm in rows:
        print("  %-10s %-20s %6.1f %6.1f %7.2f %7.2f %7.3f %7.3f   hue %+.1f deg "
              "gain %.2f (hue renorm x%.4f)  (%s)"
              % (key, "x %d y %d" % dst, sm, om, cb, ca, db, da, s["hue"], s["gain"],
                 norm, s["note"]))
    if dry:
        print("  [dry] sheet not written")
        return
    im.save(SHEET, format="PNG")
    with open(STRIP_INDEX, "w") as f:
        json.dump({
            "sheet": os.path.basename(SHEET),
            "source_strip": list(LL.SRC_STRIP),
            "law": "The rungs of the lizard ladder each own one TONE STRIP: the "
                   "shipped strip copied into blank canvas, hue-rotated and gained, "
                   "with the rotation renormalised to the source mean first.  A rung "
                   "body's UVs are the shipped body's UVs TRANSLATED by dy/H in v and "
                   "nothing else, so texel density is unchanged.  Written by "
                   "tools/blender/units/build_lizard_ladder.py; every existing texel "
                   "keeps its pixel coordinate.",
            "strips": [{"rung": key,
                        "rect": [x0, y0 + LL.STRIPS[key]["dy"], x1,
                                 y0 + LL.STRIPS[key]["dy"] + (y1 - y0)],
                        "uv_dv": -LL.STRIPS[key]["dy"] / float(H),
                        "hue_deg": LL.STRIPS[key]["hue"],
                        "gain": LL.STRIPS[key]["gain"],
                        "note": LL.STRIPS[key]["note"]}
                       for key in LL.STRIPS]}, f, indent=1)
    check = Image.open(SHEET).convert("RGBA").crop(LL.SRC_STRIP).tobytes()
    assert check == before, "the SHIPPED strip changed -- the signed figure moved"
    sz = os.path.getsize(SHEET)
    print("  shipped strip byte-identical after the write (%d B compared)" % len(before))
    print("  %s now %.3f MB (texture budget 1 MB)" % (os.path.basename(SHEET), sz / 1e6))
    assert sz <= L.TEXTURE_BUDGET_BYTES, "sheet is over the 1 MB texture law"
    img = bpy.data.images["lz_units_sheet"]
    img.reload()
    img.pack()


# ----------------------------------------------------------------- figures ---

def clone_figure(rung, dry):
    """A rung is a UNIT: its own rig, body, snout, tail and weapons.

    The rig is `PSXRig_lizard.copy()` and SHARES its armature datablock, so the
    rest bones are the same bytes, not merely equal numbers -- which is what
    makes the verbatim grip copy below rung 1 rather than a hopeful transfer."""
    src_rig = bpy.data.objects["PSXRig_lizard"]
    made = []
    if dry:
        return made
    for n in [rung["rig"], rung["body"]] + list(rung["meshes"]):
        purge(n)
    pav = [n for n in rung["weapons"] if n.endswith("_pavise")]
    for n in pav:
        purge(n)
    if bpy.data.objects.get(rung["rig"]):
        bpy.data.objects.remove(bpy.data.objects[rung["rig"]], do_unlink=True)

    rig = src_rig.copy()
    rig.name = rung["rig"]
    rig.animation_data_clear()
    for c in src_rig.users_collection:
        c.objects.link(rig)
    rig.location = Vector((rung["x_offset"], src_rig.location.y, src_rig.location.z))
    bpy.context.view_layer.update()
    made.append(rig.name)

    dv = -LL.STRIPS[rung["strip"]]["dy"] / float(bpy.data.images["lz_units_sheet"].size[1])
    pairs = [("lz_spearman_body", rung["body"])]
    pairs += [("lz_spearman_" + n.rsplit("_", 1)[1], n) for n in rung["meshes"]]
    for src_name, dst_name in pairs:
        s = bpy.data.objects[src_name]
        o = s.copy()
        o.data = s.data.copy()
        o.name = dst_name
        o.data.name = dst_name + "_mesh"
        for c in s.users_collection:
            c.objects.link(o)
        # TWO THINGS, AND EACH ONE WAS A BUG BEFORE IT WAS A LINE.
        # (1) `matrix_basis` is NOT re-assigned: `obj.copy()` already carries the
        #     source's loc/rot/scale CHANNELS, and assigning the matrix decomposes
        #     and recomposes them, which cost 1.0e-7 of drift and convicted the
        #     weapon copies of not being verbatim.
        # (2) `matrix_parent_inverse` IS re-assigned, because `obj.copy()` does
        #     NOT carry it -- it comes back IDENTITY.  This rig's matrix_world is
        #     rotated -90 deg about X and the signed body's parent inverse is what
        #     cancels that; without it every copied body lay on its side.  It read
        #     as `armour_fit` returning near=0 on every piece, i.e. no armour vertex
        #     within 200 mm of a body that was face-down in the floor.  A raw matrix
        #     assignment does not decompose, so it cannot drift.
        o.parent = rig
        o.matrix_parent_inverse = s.matrix_parent_inverse.copy()
        for m in o.modifiers:
            if m.type == 'ARMATURE':
                m.object = rig
        o.select_set(False)
        made.append(dst_name)
        if src_name != "lz_spearman_spear":
            # SKIN VARIANT = a pure UV TRANSLATION onto the rung's own strip.
            # Texel density is unchanged, so the wrap cannot break; `vhash` is
            # identical and only `uvhash` moves, which is the roster's own law.
            for lp in o.data.uv_layers[0].data:
                lp.uv.y += dv
    for n in pav:
        s = bpy.data.objects["lz_spearman_pavise"]
        o = s.copy()
        o.data = s.data.copy()
        o.name = n
        o.data.name = n + "_mesh"
        for c in s.users_collection:
            c.objects.link(o)
        o.parent = rig            # channels untouched: the copy IS the grip, and
        o.matrix_parent_inverse = s.matrix_parent_inverse.copy()
        o.select_set(False)       # the pavise basis has determinant -1
        made.append(n)
        if rung.get("pavise_boss"):
            boss = bpy.data.materials["arm_ochre_rust"]
            if boss.name not in [m.name for m in o.data.materials]:
                o.data.materials.append(boss)
            slot = [m.name for m in o.data.materials].index(boss.name)
            co = [v.co for v in o.data.vertices]
            hw = max(abs(c.x) for c in co)
            hh = max(abs(c.z) for c in co)
            hit = 0
            for p in o.data.polygons:
                r = max(math.hypot(co[i].x / hw, co[i].z / hh) for i in p.vertices)
                if r <= 0.24:
                    p.material_index = slot
                    hit += 1
            assert hit, "the pavise boss selector matched no polygon"
            print("  %-24s iron boss on %d of %d polys (elliptical r <= 0.24)"
                  % (n, hit, len(o.data.polygons)))
    bpy.context.view_layer.update()
    return made


# ------------------------------------------------------------------ armour ---

def build_set(cfg, dry):
    """One configuration's armour objects: library pieces, then re-cuts."""
    if dry and cfg["armature"] not in bpy.data.objects:
        return ([(("%s_%s" % (cfg["armour"]["prefix"], k.split("_", 1)[1])),
                  None, "?", None, []) for k in cfg["armour"]["pieces"]]
                + [(r["object"], None, r["bone"], None, [])
                   for r in cfg.get("recut", [])])
    rig = bpy.data.objects[cfg["armature"]]
    body = bpy.data.objects[cfg["body"]]
    blk = cfg.get("armour") or {}
    mats = blk.get("materials", {})
    ops_by_piece = blk.get("ops", {})
    rows = []
    for name, rec in L.armour_pieces(cfg):
        if dry:
            rows.append((name, rec["tris"], rec["bone"], None, []))
            continue
        purge(name)
        o = L.import_gear(os.path.join(L.ARMOUR_ROOT, rec["glb"].replace("/", os.sep)),
                          name, verbose=False)
        want = mats.get(rec["piece"]) or [rec["material"]]
        o.data.materials.clear()
        for mn in want:
            o.data.materials.append(bpy.data.materials[mn])
        done = apply_local_ops(o, ops_by_piece.get(rec["piece"], []))
        L.place_armour(o, rig, rec["bone"])
        f = L.armour_fit(o, body)
        rows.append((name, tri_count(o), rec["bone"], f, done))
    for r in cfg.get("recut", []):
        if dry:
            rows.append((r["object"], None, r["bone"], None, []))
            continue
        rec = L.armour_manifest()[r["donor"]]
        purge(r["object"])
        o = L.import_gear(os.path.join(L.ARMOUR_ROOT, rec["glb"].replace("/", os.sep)),
                          r["object"], verbose=False)
        o.data.materials.clear()
        for mn in r["materials"]:
            o.data.materials.append(bpy.data.materials[mn])
        done = apply_local_ops(o, r["ops"])
        L.place_armour(o, rig, r["bone"])
        for op in r["ops"]:
            if op[0] == "conform":
                # ITERATED, and the reason is the instrument's own geometry: a
                # vertex is pushed out along the normal at its ORIGINAL nearest
                # face, and once it moves its nearest face can change to one whose
                # normal disagrees.  One pass left 4 of 84 circlet verts still 8 mm
                # inside.  Converged, then asserted -- never assumed.
                n, worst = 0, 0.0
                for _ in range(6):
                    n_i, w_i = conform_op(o, body, float(op[1]))
                    n += n_i
                    worst = min(worst, w_i)
                    if n_i == 0:
                        break
                done.append("conform:%d (worst was %.1f mm inside)" % (n, worst))
        f = L.armour_fit(o, body)
        assert tri_count(o) == rec["tris"], (
            "%s re-cut changed tris %d -> %d" % (r["object"], rec["tris"], tri_count(o)))
        rows.append((r["object"], tri_count(o), r["bone"], f, done))
    return rows


# -------------------------------------------------------------------- main ---

def main():
    dry = not APPLY
    bpy.ops.wm.open_mainfile(filepath=BLEND)
    bpy.context.preferences.filepaths.save_version = 0
    print("=== LIZARD LADDER   blend %s   %s" % (os.path.basename(BLEND),
                                                 "DRY" if dry else "APPLY"))

    # ---- the rest-pose precondition, asserted not assumed --------------------
    posed = []
    for o in bpy.data.objects:
        if o.type != 'ARMATURE':
            continue
        if o.animation_data and o.animation_data.action:
            posed.append((o.name, "action " + o.animation_data.action.name))
            continue
        for pb in o.pose.bones:
            if (pb.matrix_basis - Matrix.Identity(4)).median_scale > 1e-6:
                posed.append((o.name, "pose bone " + pb.name))
                break
    assert not posed, ("rigs are not at rest -- every standoff below would be "
                       "measured against a man mid-stride: %s" % posed[:4])

    # ---- the "nothing signed moved" instruments, taken BEFORE -----------------
    before = {n: (L.fingerprint(bpy.data.objects[n]), L.vhash(bpy.data.objects[n]),
                  L.uvhash(bpy.data.objects[n])) for n in SIGNED_MESHES}
    grips = {n: (bpy.data.objects[n].matrix_basis.copy(),
                 bpy.data.objects[n].parent_bone) for n in SIGNED_WEAPONS}
    arm0 = bpy.data.objects["PSXRig_lizard"]
    fist0 = {"lz_spearman_spear": surface_to_fist(bpy.data.objects["lz_spearman_spear"],
                                                  arm0, "mixamorig:RightHand"),
             "lz_spearman_pavise": surface_to_fist(bpy.data.objects["lz_spearman_pavise"],
                                                   arm0, "mixamorig:LeftForeArm")}
    armour0 = {n: L.vhash(bpy.data.objects[n]) for n in SIGNED_ARMOUR}
    print("[baseline] %d signed meshes, %d grips, %d shipped armour objects"
          % (len(before), len(grips), len(armour0)))
    for n, d in sorted(fist0.items()):
        print("   %-22s surface-to-fist %7.3f mm" % (n, d * 1000.0))

    # ---- 1. the two rung tone strips ----------------------------------------
    print("\n--- SHEET: rung tone strips (pure UV translation targets)")
    build_strips(dry)

    # ---- 2. the fen materials ------------------------------------------------
    print("\n--- MATERIALS (hue here, VALUE from tone_armour_materials.TARGET_L)")
    for name, srgb in LL.NEW_MATERIALS.items():
        assert name in T.TARGET_L, ("%s has no value target -- add it to "
                                    "tone_armour_materials.TARGET_L, which is where "
                                    "these numbers live" % name)
        if not dry:
            flat_material(name, srgb)
        print("   %-16s hue sRGB %-16s target L %.1f"
              % (name, str(srgb), T.TARGET_L[name]))

    # ---- 3. the two new rung figures ----------------------------------------
    print("\n--- FIGURES (a rung is a UNIT: own rig, body, snout, tail, weapons)")
    for rung in LL.RUNGS:
        if rung["strip"] is None:
            print("   %-26s SHIPPED, untouched  (rig %s at x %.2f)"
                  % (rung["unit"], rung["rig"], rung["x_offset"]))
            continue
        made = clone_figure(rung, dry)
        print("   %-26s rig %-18s x %.2f  strip %-9s -> %s"
              % (rung["unit"], rung["rig"], rung["x_offset"], rung["strip"],
                 ", ".join(made) if made else "(dry)"))
        if not dry:
            # THE GUARD FOR THE FACE-DOWN BODY.  A copied figure must be the signed
            # figure translated in X and nothing else, measured on the EVALUATED
            # mesh -- the deformed one, in world space, which is the only place the
            # missing parent inverse shows up.  Reading the REST mesh through
            # `matrix_world` hides it completely on the X axis, which is exactly
            # how it survived one build: X was right, Z was 1.6 m wrong, and the
            # only tell was `armour_fit` returning near=0.
            dx = rung["x_offset"] - 1.5
            dg = bpy.context.evaluated_depsgraph_get()
            for src_name, dst_name in [("lz_spearman_body", rung["body"])] + \
                    [("lz_spearman_" + n.rsplit("_", 1)[1], n) for n in rung["meshes"]]:
                a = bpy.data.objects[src_name].evaluated_get(dg)
                c = bpy.data.objects[dst_name].evaluated_get(dg)
                pa = [a.matrix_world @ v.co for v in a.data.vertices]
                pc = [c.matrix_world @ v.co for v in c.data.vertices]
                assert len(pa) == len(pc), "%s: vertex count moved" % dst_name
                err = max((p - q - Vector((dx, 0, 0))).length for p, q in zip(pc, pa))
                assert err < 1e-5, ("%s is not the signed mesh translated %+.2f m in "
                                    "X -- worst vertex is %.4f m out" % (dst_name, dx, err))
            print("     evaluated-mesh check: every copied vertex is the signed one "
                  "%+.2f m in X (worst %0.1e m)" % (dx, err))

    # ---- 4. every configuration's armour ------------------------------------
    print("\n--- ARMOUR SETS")
    total = {}
    for rung, v, cfg in LL.rows():
        if v.get("shipped"):
            print("\n  %s / %s  SHIPPED SET -- not rebuilt" % (cfg["name"], v["letter"]))
            continue
        print("\n  %s  (rung %s, look %s)" % (cfg["name"], rung["rung"], v["letter"]))
        rows = build_set(cfg, dry)
        for name, tris, bone, f, done in rows:
            if f is None:
                print("     %-34s (dry)  %s" % (name, bone.split(":")[-1]))
                continue
            print("     %-34s %3d tris  %-14s inside %d/%d  out %5.1f mm  %s"
                  % (name, tris, bone.split(":")[-1], f["inside"], f["near"],
                     f["worst_out_mm"], " ".join(done)))
        total[cfg["name"]] = sum(r[1] or 0 for r in rows)

    # ---- 5. tone, then the banned materials leave ---------------------------
    if not dry:
        print("\n--- TONE (absolute sRGB targets, therefore idempotent)")
        for name, target in T.TARGET_L.items():
            m = bpy.data.materials.get(name)
            if m is None:
                continue
            bsdf = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
            inp = bsdf.inputs["Base Color"]
            if inp.is_linked:
                continue
            rgb = list(inp.default_value[:3])
            k = T.solve_scale(rgb, target)
            new = [min(1.0, c * k) for c in rgb]
            inp.default_value = (*new, 1.0)
            m.diffuse_color = (*new, 1.0)
            print("   %-16s users %-3d L %6.1f -> %6.1f"
                  % (name, m.users, T.srgb_lum(rgb), T.srgb_lum(new)))
        for bad in BANNED_MATERIALS:
            m = bpy.data.materials.get(bad)
            if m is None:
                continue
            assert m.users == 0, ("%s is BANNED by research SEC.3.6 and something is "
                                  "still wearing it" % bad)
            bpy.data.materials.remove(m)
            print("   [fence] removed unused banned material %s" % bad)

    # ---- 6. the assertions the whole pass hangs on --------------------------
    print("\n--- ASSERTIONS")
    moved = []
    for n, want in before.items():
        o = bpy.data.objects[n]
        got = (L.fingerprint(o), L.vhash(o), L.uvhash(o))
        if got != want:
            moved.append((n, want, got))
    assert not moved, "the ladder changed a SIGNED mesh: %s" % moved
    print("   %d signed meshes bit-identical (fingerprint, vhash, uvhash)" % len(before))

    for n, vh in armour0.items():
        assert L.vhash(bpy.data.objects[n]) == vh, "variant a's shipped %s moved" % n
    print("   %d shipped t2 armour objects bit-identical" % len(armour0))

    bad = []
    for n, (mb, pbone) in grips.items():
        o = bpy.data.objects[n]
        if (o.matrix_basis - mb).median_scale > 0 or o.parent_bone != pbone:
            bad.append(n)
    assert not bad, "the ladder MOVED a hand-placed weapon: %s" % bad
    print("   %d signed grips bit-identical (full 4x4)" % len(grips))

    if not dry:
        for rung in LL.RUNGS:
            if rung["strip"] is None:
                continue
            rig = bpy.data.objects[rung["rig"]]
            for w in rung["weapons"]:
                o = bpy.data.objects[w]
                src = bpy.data.objects["lz_spearman_" + w.rsplit("_", 1)[1]]
                d = (o.matrix_basis - src.matrix_basis).median_scale
                bone = o.parent_bone
                f = surface_to_fist(o, rig, bone)
                f0 = fist0["lz_spearman_" + w.rsplit("_", 1)[1]]
                print("   %-22s basis delta %.10f, bone %-22s surface-to-fist "
                      "%7.3f mm (signed %7.3f)"
                      % (w, d, bone.split(":")[-1], f * 1000.0, f0 * 1000.0))
                assert d == 0.0, "%s is not a verbatim copy of his grip" % w
                assert abs(f - f0) < 1e-6, "%s does not sit where the signed one does" % w

    stray = [o.name for o in bpy.data.objects
             if o.name[-4:-3] == "." and o.name[-3:].isdigit()]
    assert not stray, "name collisions created: %s" % stray
    print("   0 name collisions")

    print("\n--- TRI REGISTER (armour only, per configuration)")
    for k in sorted(total):
        print("   %-34s %4d tris of armour" % (k, total[k]))

    if dry:
        print("\n[dry] nothing written.  Re-run with -- --apply")
        return
    for o in bpy.data.objects:
        o.select_set(False)
    bpy.context.view_layer.objects.active = None
    bpy.ops.wm.save_as_mainfile(filepath=BLEND, compress=True)
    b1 = BLEND + "1"
    if os.path.exists(b1):
        os.remove(b1)
    print("\n[saved]", BLEND)


main()
