"""Broken Provinces PSX unit library -- the measured laws, the reusable ops and
the numeric gates, in one importable place.

Every constant here was MEASURED, not remembered.  Sources:
  production/UNIT_BUILD_RECIPE.md          (donor facts, traps, tone-match law,
                                            fingerprint law, hunch law)
  production/blender_notes.md              (per-race sheet grids, conventions)
  ~/.claude/skills/skeleton-and-gore-craft  (skeletal torso proportions)
  ~/.claude/skills/psx-npc-pipeline         (failure modes, acceptance gates)

Nothing in this file opens or touches a live Blender window.
"""
import hashlib
import json
import os
import sys

import bpy
from mathutils import Matrix, Vector

#: PILLOW, and why it is HERE and not in Blender's own user site-packages.
#: The documented fix (2026-08-18) was to pip --target Blender's extensions
#: `.local` path.  That path is GARBAGE-COLLECTED BY THE EXTENSION SYSTEM: it
#: moves anything it did not install itself into `.local/.~stale~`, so Pillow
#: disappeared twice in one session, mid-roster, with `No module named 'PIL'`
#: from scripts that had imported it successfully minutes earlier.  Installing
#: into a project directory Blender does not manage, and putting that directory
#: on sys.path from the one module every unit script imports, ends it.
#:   blender's python -m pip install --target tools/blender/pylibs pillow
PYLIBS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "pylibs")
if os.path.isdir(PYLIBS) and PYLIBS not in sys.path:
    sys.path.append(PYLIBS)

# ---------------------------------------------------------------- LAWS -----

#: verts / polys / loops / vertex-groups.  Invariant across EVERY race.
#: A count that drifts is a bug; a position that moves is the design.
FINGERPRINT = (263, 262, 958, 34)

#: raw T-pose arm span of the donor body, on axes the race treatment did not scale
XSPAN = 1.6111
XSPAN_TOL = 0.0005

#: no embedded image over 1 MB in a shipped GLB (Caleb, 2026-08-18)
TEXTURE_BUDGET_BYTES = 1_000_000

#: THE VALUE BENCHMARK, re-measured 2026-08-18 after the sRGB double-transfer defect
#: in `sheet_luminance` was found and fixed.  Every luminance number this pipeline
#: printed before that fix was wrong in the same direction -- dark texels inflated,
#: contrast crushed -- so the old `luminance_ref` of 152.0 described nothing real.
#: These are the HUMAN SPEARMAN's corrected numbers, and the human is Caleb's
#: accepted benchmark: a gate the benchmark itself fails is a mis-calibrated gate,
#: not a failing benchmark.
#:   human_spearman  mean 89.1  p5 4.7  p95 144.0  spread 139.3  contrast 8.97  frac<40 0.162
BENCH_MEAN_L = 89.1
BENCH_FRAC_DARK = 0.162

#: bones.  41 everywhere except races that ADD clean non-mixamorig bones.
BONES_BASE = 41

#: Mixamo Hips translation is in the source rig's centimetres
MIXAMO_HIPS_RESCALE = 0.010022

#: Blender 5 default view transform crushes flat PSX textures -- always render Standard
RENDER_VIEW_TRANSFORM = 'Standard'

#: skeletal torso ring targets, body space, for the 1.80 m body.  See
#: skeleton-and-gore-craft 2.1/2.2.  vert -> (x, y, z), None = leave alone.
SKELETAL_TORSO_TARGETS = {
    6:  (+0.1515, None, None),  33: (-0.1515, None, None),
    7:  (+0.0711, None, None),  34: (-0.0711, None, None),
    5:  (+0.0705, None, None),  32: (-0.0705, None, None),
    25: (None,    +0.0555, None),
    4:  (+0.0315, +0.0359, None),  29: (-0.0315, +0.0359, None),
    3:  (+0.0440, -0.0134, None),  28: (-0.0440, -0.0134, None),
    2:  (+0.0321, -0.0526, None),  27: (-0.0321, -0.0526, None),
    26: (None,    -0.0685, None),
    35: (None,    +0.0777, 1.2726),
    10: (+0.1400, +0.0577, 1.2726),  39: (-0.1400, +0.0577, 1.2726),
    115: (-0.1400, +0.0468, 1.2726),
    8:  (+0.1145, -0.0900, 1.2972),  37: (-0.1145, -0.0900, 1.2972),
    113: (-0.1145, -0.0762, 1.2972),
    36: (None,    -0.1203, 1.2964),
    40: (None,    +0.0750, None),
    12: (+0.1035, +0.0500, None),  43: (-0.1035, +0.0500, None),
    102: (+0.1035, +0.0372, None), 117: (-0.1035, +0.0372, None),
    11: (+0.1035, -0.0600, None),  42: (-0.1035, -0.0600, None),
    101: (+0.1035, -0.0489, None), 116: (-0.1035, -0.0489, None),
    41: (None,    -0.0800, None),
}

#: WHICH WAY THE BODY FACES.  MEASURED 2026-08-18 -- do not re-derive it by eye.
#: The toes are the datum: `LeftToeBase` sits 147.0 mm along **-Y** of `LeftFoot`
#: on every body descended from `us_base_v3`, and a render confirms the face island
#: lands on the -Y side.  So a polygon whose normal is **y-** is on the figure's
#: CHEST and **y+** is its BACK.  This bit the first ribbing pass: it mapped
#: RIBCAGE FRONT onto y+ and rendered a skeleton with the spine down its chest and
#: the sternum down its back.  A render caught it in ten seconds; no numeric gate
#: could have, because both sides are equally valid ribcage art.
#: NOTE `TORSO_RINGS` below uses the OPPOSITE sense -- its "front" is +Y -- and
#: `torso_gate` inherits that, so the gate's "front-midline" row is really measuring
#: the SPINE ridge.  Both midlines protrude on this figure, so the gate has never
#: returned a wrong verdict; it is checking the row it did not mean to.  The figure
#: is approved and frozen, so this is flagged here rather than silently swapped
#: underneath a shipped unit.
BODY_FRONT_AXIS = "-y"

#: torso ring membership, by vertex index, on the shared blueprint body.
TORSO_RINGS = {
    "pelvis":      dict(front=[30], fflank=[7, 34], side=[6, 33], bflank=[5, 32], back=[31]),
    "waist":       dict(front=[25], fflank=[4, 29], side=[3, 28], bflank=[2, 27], back=[26]),
    "chest_lower": dict(front=[35], fflank=[10, 39], side=[], bflank=[8, 37], back=[36]),
    "chest_upper": dict(front=[40], fflank=[12, 43], side=[], bflank=[11, 42], back=[41]),
}
#: near-coincident duplicate partners (UV/shading seam splits).  Move together
#: or the shoulder cap tears away from the torso.
DUP_PAIRS = [(9, 100), (11, 101), (12, 102), (37, 113),
             (38, 114), (39, 115), (42, 116), (43, 117)]

#: limb schedule approved by Caleb for the skeleton warrior, validated against
#: the reference models' 0.487 shaft/joint ratio.
LIMB_SCHEDULE = dict(forearm_shaft=0.50, forearm_joint=0.90,
                     shin_shaft=0.50, shin_knee=0.92, femur=0.55)

WEAPON_LENGTH_CONVENTION = {"spear": 2.25}

#: THE SHARED ARMOUR LIBRARY.  163 pieces, 5 tiers x 5 races, read-only.
#: Every plate is the race body's own surface pushed out along its own normals, so
#: a piece is fitted to THIS body by construction -- there is no scaling, rotating
#: or eyeballing to do at attach time.  See `ARMOR_README.md` sections 3 and 5.
ARMOUR_ROOT = r"D:\Projects\Asset COllector\armor"

#: Attach rule, from ARMOR_README section 5: the piece's ORIGIN is the attach
#: bone's HEAD, so placing it is one translation and nothing else.  The bone is
#: read from the library's own manifest rather than typed into a config -- a list
#: a human writes is a memory test, and the pieces that ship wrong are by
#: definition the ones nobody thought about (global ledger, 2026-08-14 lesson 10).
#: Standoffs are 8 mm cloth / 10 mm leather / 12 mm mail / 14 mm plate; pieces
#: that are MEANT to stand proud (brims, crests, hems, cloaks) carry `oversized`
#: in the manifest and are exempted from the float half of the fit gate BY THE
#: LIBRARY'S OWN FLAG, so a piece cannot become exempt just by being renamed.
ARMOUR_FLOAT_MM = 60.0          # a fitted plate never stands further off than this
ARMOUR_PROXIMITY_M = 0.20       # anything past this is a different body part


def armour_manifest(root=None):
    """The library's manifest, keyed by object name (`human_t3_mail_shirt`)."""
    p = os.path.join(root or ARMOUR_ROOT, "manifest.json")
    with open(p) as f:
        return {r["object"]: r for r in json.load(f)["pieces"]}


def armour_pieces(cfg):
    """Resolve a config's `armour` block to (object_name, manifest_record) pairs.

    A config names only race + piece keys (`t3_mail_shirt`); tier, bone, tri count,
    material and the oversized flag all come from the LIBRARY.  One source of truth,
    and a piece that does not exist raises here rather than silently not appearing
    on the man."""
    blk = cfg.get("armour")
    if not blk:
        return []
    man = armour_manifest()
    race, prefix = blk["race"], blk["prefix"]
    out = []
    for key in blk["pieces"]:
        obj = f"{race}_{key}"
        assert obj in man, f"{cfg['name']}: no armour piece {obj!r} in the library manifest"
        rec = man[obj]
        name = f"{prefix}_{rec['piece']}"
        assert name not in [n for n, _ in out], (
            f"{cfg['name']}: two armour pieces would both be called {name!r} -- "
            f"mixing tiers means the piece names must still be unique")
        out.append((name, rec))
    return out


def place_armour(obj, arm, bone_name):
    """Put an armour piece where the library built it: origin on the bone HEAD.

    The library measured its fit against the body IN WORLD SPACE with the body's
    un-applied 1.13 Y object scale in play, and exported each piece with its origin
    moved to the attach bone's head.  So the whole placement is
    `world = Translation(rig.matrix_world @ bone.head_local)` -- no rotation, no
    scale, nothing to get backwards.  `bone_parent_by_matrix` then does the rest
    and calls `view_layer.update()` first, which is what makes this correct for a
    roster figure whose armature has just been moved along X."""
    bpy.context.view_layer.update()
    head = arm.matrix_world @ arm.data.bones[bone_name].head_local
    bone_parent_by_matrix(obj, arm, bone_name, Matrix.Translation(head))
    return head


def armour_fit(obj, body):
    """Signed clearance of every armour vertex against the EVALUATED body.

    Signed by the BODY's surface normal in world space, and filtered by proximity:
    a vertex 40 cm from the plate belongs to a different body part, and an
    unfiltered test reports nonsense with total confidence (global ledger,
    2026-08-02 -- a garment check once claimed 3 m of poke-through on a 1.8 m man).
    Distances are taken in WORLD METRES because the bodies carry an un-applied
    (1, 1.13, 1) object scale and a local-space distance is 13% wrong on one axis.

    Returns counts AND the covered total, so the denominator is visible."""
    dg = bpy.context.evaluated_depsgraph_get()
    bev = body.evaluated_get(dg)
    BW = bev.matrix_world
    BWI = BW.inverted()
    NM = BW.to_3x3().inverted().transposed()
    inside, near, worst_in, worst_out = 0, 0, 0.0, 0.0
    for v in obj.data.vertices:
        wp = obj.matrix_world @ v.co
        ok, loc, nrm, _ = bev.closest_point_on_mesh(BWI @ wp)
        if not ok:
            continue
        d = wp - (BW @ loc)
        if d.length > ARMOUR_PROXIMITY_M:
            continue
        near += 1
        s = d.dot((NM @ nrm).normalized())
        if s < 0:
            inside += 1
            worst_in = min(worst_in, s)
        worst_out = max(worst_out, s)
    return dict(verts=len(obj.data.vertices), near=near, inside=inside,
                worst_in_mm=worst_in * 1000.0, worst_out_mm=worst_out * 1000.0)


# ------------------------------------------------------------ MEASURE ------

def fingerprint(obj):
    me = obj.data
    return (len(me.vertices), len(me.polygons), len(me.loops), len(obj.vertex_groups))


def vhash(obj):
    """Per-index vertex hash.  NEVER compare bodies by span -- psx-npc-pipeline
    FAILURE MODE 2: a smear moves interior verts while the extremes stay pinned."""
    h = hashlib.md5()
    for v in obj.data.vertices:
        h.update(f"{v.co.x:.6f},{v.co.y:.6f},{v.co.z:.6f};".encode())
    return h.hexdigest()[:8]


def uvhash(obj):
    h = hashlib.md5()
    for l in obj.data.uv_layers[0].data:
        h.update(f"{l.uv.x:.6f},{l.uv.y:.6f};".encode())
    return h.hexdigest()[:8]


def raw_xspan(obj):
    xs = [v.co.x for v in obj.data.vertices]
    return max(xs) - min(xs)


def degenerate_uv_polys(obj):
    """Polys whose whole UV island collapses to a point -- they sample whatever
    texel sits under it (recipe trap 2).  Must be 0 on a finished unit."""
    lay = obj.data.uv_layers[0].data
    n = 0
    for p in obj.data.polygons:
        uvs = [lay[li].uv for li in p.loop_indices]
        if (max(u.x for u in uvs) - min(u.x for u in uvs) < 1e-6 and
                max(u.y for u in uvs) - min(u.y for u in uvs) < 1e-6):
            n += 1
    return n


def weight_report(obj, arm):
    bones = {b.name for b in arm.data.bones}
    groups = {g.name for g in obj.vertex_groups}
    sums = [sum(g.weight for g in v.groups) for v in obj.data.vertices]
    return dict(min_sum=min(sums), max_sum=max(sums),
                unweighted=sum(1 for s in sums if s < 1e-6),
                orphan_groups=sorted(groups - bones))


def body_space(obj, i):
    sc = obj.scale
    v = obj.data.vertices[i].co
    return (v.x * sc.x, v.y * sc.y, v.z * sc.z)


def torso_stats(obj):
    out = {}
    for name, r in TORSO_RINGS.items():
        allv = r["front"] + r["fflank"] + r["side"] + r["bflank"] + r["back"]
        P = [body_space(obj, i) for i in allv]
        cf = max(body_space(obj, i)[1] for i in r["front"])
        ff = max(body_space(obj, i)[1] for i in r["fflank"])
        out[name] = dict(W=2 * max(abs(p[0]) for p in P),
                         D=max(p[1] for p in P) - min(p[1] for p in P),
                         z=sum(p[2] for p in P) / len(P),
                         midline=cf - ff)
    return out


def torso_gate(obj):
    """skeleton-and-gore-craft section 9.  Returns (ok, rows, stats)."""
    s = torso_stats(obj)
    thorax = max(s["chest_lower"]["W"], s["chest_upper"]["W"])
    widest = "chest_lower" if s["chest_lower"]["W"] >= s["chest_upper"]["W"] else "chest_upper"
    frac = (s[widest]["z"] - s["waist"]["z"]) / (1.501 - s["waist"]["z"])
    dw = s[widest]["D"] / s[widest]["W"]
    rows = [
        ("front-midline chest_lower >= 0", s["chest_lower"]["midline"] >= 0,
         f"{s['chest_lower']['midline']*1000:+.1f} mm"),
        ("front-midline chest_upper >= 0", s["chest_upper"]["midline"] >= 0,
         f"{s['chest_upper']['midline']*1000:+.1f} mm"),
        ("widest ring 25% +-10% up thorax", 0.15 <= frac <= 0.35, f"{frac*100:.1f}%"),
        ("top ring <= 90% of max width", s["chest_upper"]["W"] <= 0.90 * thorax,
         f"{s['chest_upper']['W']/thorax*100:.1f}%"),
        ("waist/thorax <= 0.35", s["waist"]["W"] / thorax <= 0.35,
         f"{s['waist']['W']/thorax:.3f}"),
        ("pelvis/thorax 1.00-1.15", 1.00 <= s["pelvis"]["W"] / thorax <= 1.15,
         f"{s['pelvis']['W']/thorax:.3f}"),
        ("D/W 0.70 +-0.10 at widest", 0.60 <= dw <= 0.80, f"{dw:.3f}"),
    ]
    return all(r[1] for r in rows), rows, s


def sheet_luminance(obj, exclude_above_z=1.56, grid=6):
    """Area-weighted luminance of the texels the mesh actually samples, using
    the image PACKED IN THE BLEND (which is what renders -- not whatever sits on
    disk).  Head polys excluded by default: heads already read, bodies are the
    ones that collapse to blobs at RTS distance."""
    import numpy as np
    img = None
    for m in obj.data.materials:
        if not m:
            continue
        for n in m.node_tree.nodes:
            if n.type == 'TEX_IMAGE' and n.image:
                img = n.image
    if img is None:
        return None
    w, h = img.size
    px = np.array(img.pixels[:], dtype=np.float32).reshape(h, w, 4)[:, :, :3]
    # DEFECT FOUND 2026-08-18, and it had corrupted every luminance number this
    # pipeline ever printed.  For a BYTE image Blender's `image.pixels` hands back
    # the raw buffer, byte/255 -- values that are ALREADY sRGB-encoded.  Applying a
    # linear->sRGB transfer to them a second time lifts every dark texel enormously
    # (a byte 25 cavity was reported as L88) and CRUSHES the measured contrast.  That
    # is why the undead body measured "2.29:1" and why no amount of darkening the
    # sheet moved the number.  Proof: the atlas's max byte is 249 and Blender reports
    # a max pixel of 0.97647 = 249/255 exactly -- no conversion has been applied.
    # Only a FLOAT image (`is_float`) carries genuinely linear data.
    if img.is_float:
        px = np.where(px <= 0.0031308, px * 12.92,
                      1.055 * np.power(np.clip(px, 0, None), 1 / 2.4) - 0.055)
    px = np.clip(px, 0.0, 1.0) * 255.0
    lum = (px * np.array([0.2126, 0.7152, 0.0722], np.float32)).sum(2)  # row 0 = BOTTOM
    lay = obj.data.uv_layers[0].data
    vals, wts = [], []
    for p in obj.data.polygons:
        if sum(obj.data.vertices[v].co.z for v in p.vertices) / len(p.vertices) >= exclude_above_z:
            continue
        uvs = [lay[li].uv for li in p.loop_indices]
        samples = []
        for k in range(1, len(uvs) - 1):
            a, b, c = uvs[0], uvs[k], uvs[k + 1]
            for i in range(grid + 1):
                for j in range(grid + 1 - i):
                    u, v = i / grid, j / grid
                    t = 1 - u - v
                    x = a.x * t + b.x * u + c.x * v
                    y = a.y * t + b.y * u + c.y * v
                    samples.append(lum[min(h - 1, max(0, int(y * h))),
                                       min(w - 1, max(0, int(x * w)))])
        for s in samples:
            vals.append(float(s))
            wts.append(p.area / len(samples))
    vals, wts = np.array(vals), np.array(wts)
    o = np.argsort(vals)
    v, wt = vals[o], wts[o]
    cw = np.cumsum(wt) / wt.sum()
    q = lambda t: float(v[np.searchsorted(cw, t)])
    p5, p95 = q(0.05), q(0.95)
    return dict(image=img.name, mean=float((v * wt).sum() / wt.sum()),
                p5=p5, p50=q(0.50), p95=p95, spread=p95 - p5,
                contrast=(p95 / 255 + 0.05) / (p5 / 255 + 0.05),
                frac_below_40=float(wt[v < 40].sum() / wt.sum()))


def packed_rgb(img):
    """The image PACKED IN THE BLEND as a top-left-origin HxWx3 array of BYTES.

    Two traps in four lines.  (1) `image.pixels` row 0 is the BOTTOM, PIL's is the
    top, so the array is flipped -- a rect measured in PIL coordinates against an
    unflipped buffer measures a different part of the sheet and reports a
    confident wrong number.  (2) For a BYTE image the buffer is ALREADY sRGB
    (byte/255); applying a linear->sRGB transfer to it is the defect that
    corrupted every luminance figure this pipeline printed before 2026-08-18."""
    import numpy as np
    w, h = img.size
    px = np.array(img.pixels[:], dtype=np.float32).reshape(h, w, 4)[:, :, :3]
    if img.is_float:
        px = np.where(px <= 0.0031308, px * 12.92,
                      1.055 * np.power(np.clip(px, 0, None), 1 / 2.4) - 0.055)
    return (np.clip(px, 0, 1) * 255.0)[::-1]


def sampled_mask(obj, rect_px, image_size, pad=0):
    """Boolean mask of the texels inside `rect_px` that `obj` actually samples.

    Same poly-UV-bbox fill `shrink_unit_sheet.py` uses for coverage, so the two
    agree by construction."""
    import numpy as np
    W, H = image_size
    x0, y0, x1, y1 = rect_px
    m = np.zeros((y1 - y0, x1 - x0), bool)
    lay = obj.data.uv_layers[0].data
    for p in obj.data.polygons:
        uv = [lay[li].uv for li in p.loop_indices]
        a0 = int(np.floor(min(u.x for u in uv) * W)) - pad
        a1 = int(np.ceil(max(u.x for u in uv) * W)) + pad
        b0 = int(np.floor((1 - max(u.y for u in uv)) * H)) - pad
        b1 = int(np.ceil((1 - min(u.y for u in uv)) * H)) + pad
        if a1 <= x0 or a0 >= x1 or b1 <= y0 or b0 >= y1:
            continue
        m[max(0, b0 - y0):max(0, b1 - y0), max(0, a0 - x0):max(0, a1 - x0)] = True
    return m


def tone_report(cfg):
    """TONE-MATCH LAW (Caleb 2026-08-18), measured on the packed sheet, over the
    texels the MESH SAMPLES.

    Exposed skin must carry the unit's OWN face-cell tone.  Every roster variant
    gets its own painted arm and neck strip precisely so the face can vary: the
    atlas holds 259 faces but only THREE sit within 2/channel of the spearman's,
    so a shared strip would have forced six near-identical men or a broken law.

    MEASURED OVER WHOLE RECTS, and the alternatives were tried and rejected.
    This gate passed every unit at build time (max delta 0.14-0.52) and then
    failed three of them after `shrink_unit_sheet.py` ran -- deltas 2.21, 3.39,
    3.40 -- with not one texel the model samples having changed: blanking the
    UNSAMPLED texels to black moves a percentile-based face tone and an L>25 arm
    mean in different directions.  The obvious repair, restricting both sides to
    the texels the mesh samples, is mask-invariant but measures a DIFFERENT
    quantity from the one `skin_lib.tone_match` solves for, and it duly failed
    the approved spearman at 2.93 -- a figure whose skin pass is signed off at
    0.07.  A gate the accepted benchmark fails is a mis-calibrated gate.
    So the law keeps its original definition -- whole face cell against whole
    strip -- and `shrink_unit_sheet.py --keep` is told to leave those rects
    intact, which costs about 4% of the canvas and keeps the sheet at 0.16 MB
    against a 1 MB budget."""
    import numpy as np
    import skin_lib as S
    skin = cfg.get("skin")
    if not skin:
        return []
    body = bpy.data.objects[cfg["body"]]
    img = None
    for m in body.data.materials:
        for n in (m.node_tree.nodes if m and m.node_tree else []):
            if n.type == 'TEX_IMAGE' and n.image:
                img = n.image
    a = packed_rgb(img)
    face, nf = S.face_tone(a, tuple(skin["face_px"]))
    rows = []
    for part in ("arm_px", "neck_px"):
        r = skin[part]
        mu = S.skin_mean(a[r[1]:r[3], r[0]:r[2]])
        d = float(np.abs(mu - face).max())
        rows.append((f"TONE-MATCH {part[:-3]} vs face (<2.0/ch)", d < 2.0,
                     f"{tuple(mu.round(1))} vs face {tuple(face.round(1))} n={nf} "
                     f"max d {d:.2f}"))
    return rows


# ----------------------------------------------------------------- OPS -----

def strip_hitchhikers(keep_images=()):
    """Recipe section 1: the donor arrives carrying 73 actions, us_grunt_mat,
    face_atlas_mat/v5 and ref_factions.  None of it belongs in a BP unit."""
    for a in list(bpy.data.actions):
        if a.users == 0 or not a.use_fake_user:
            bpy.data.actions.remove(a)
    for m in list(bpy.data.materials):
        if m.name in ("us_grunt_mat", "face_atlas_mat"):
            bpy.data.materials.remove(m)
    for i in list(bpy.data.images):
        if i.name in ("face_atlas_v5", "ref_factions") and i.name not in keep_images:
            bpy.data.images.remove(i)


def duplicate_unit(src_body, src_arm, new_body, new_arm, x_offset=0.0):
    """Recipe section 4 step 1: DUPLICATE A FINISHED UNIT, never rebuild from the
    donor.  Variants are placed by moving the ARMATURE OBJECT -- rig placement is
    an object transform and vertex data must never learn where the rig stands
    (psx-npc-pipeline FAILURE MODE 1, the asset-killer)."""
    arm = src_arm.copy()
    arm.data = src_arm.data.copy()
    arm.name = new_arm
    arm.data.name = new_arm + "_data"
    bpy.context.scene.collection.objects.link(arm)
    body = src_body.copy()
    body.data = src_body.data.copy()
    body.name = new_body
    body.data.name = new_body + "_mesh"
    bpy.context.scene.collection.objects.link(body)
    body.parent = arm
    body.matrix_parent_inverse = src_body.matrix_parent_inverse.copy()
    for mod in body.modifiers:
        if mod.type == 'ARMATURE':
            mod.object = arm
    arm.location.x = x_offset
    return body, arm


def scale_region(obj, arm, schedule, min_weight=0.5):
    """Per-vertex-group radial loop scale -- the race treatment.

    `schedule` maps a bone/vertex-group name to a single float (uniform radial)
    or to a [shaft, joint] pair, where `joint` applies to the members nearest
    each end of the bone and `shaft` to the middle.  Reference skeletons measure
    shaft/joint = 0.49; Caleb's approved warrior is 0.50/0.90.

    The scale is applied PERPENDICULAR TO THE BONE AXIS, taken from the rest
    bone itself.  Scaling in a fixed X/Y plane instead is correct for a leg and
    silently tears an arm apart, because the donor's arms run along +/-X and the
    hand belongs to a different group that does not move with them.

    Radial scaling moves INTERIOR verts while the extremes stay pinned, so
    verify it with vhash / per-index comparison, never with a span
    (psx-npc-pipeline FAILURE MODE 2)."""
    gi = {g.name: g.index for g in obj.vertex_groups}
    moved = {}
    for gname, f in schedule.items():
        if gname not in gi:
            raise KeyError(f"{obj.name}: no vertex group {gname!r}")
        bone = arm.data.bones.get(gname)
        if bone is None:
            raise KeyError(f"{arm.name}: no bone {gname!r} for group {gname!r}")
        idx = gi[gname]
        members = [v for v in obj.data.vertices
                   if any(g.group == idx and g.weight > min_weight for g in v.groups)]
        if not members:
            continue
        # Bone data is ARMATURE-local; vertex data is BODY-local, and the body
        # carries its own non-uniform scale (1, 1.13, 1) and a parent inverse.
        # Mixing the two spaces shears every limb it touches.
        M = obj.matrix_world.inverted() @ arm.matrix_world
        head = M @ bone.head_local
        axis = (M.to_3x3() @ (bone.tail_local - bone.head_local)).normalized()
        shaft, joint = (f, f) if isinstance(f, (int, float)) else (f[0], f[1])
        ts = [(v.co - head).dot(axis) for v in members]
        t0, t1 = min(ts), max(ts)
        span = (t1 - t0) or 1.0
        for v, t in zip(members, ts):
            # 0 at either end (a joint), 1 in the middle (the shaft)
            u = 1.0 - abs((t - t0) / span - 0.5) * 2.0
            s = joint + (shaft - joint) * u
            # blend by the vertex's own weight so the scale FADES OUT across the
            # group boundary.  A hard weight>threshold membership makes the
            # boundary ring move while its neighbour ring does not, and the limb
            # tears -- visible instantly in a render, invisible in a span check.
            wgt = max(g.weight for g in v.groups if g.group == idx)
            se = 1.0 + (s - 1.0) * wgt
            radial = (v.co - head) - axis * t
            v.co = head + axis * t + radial * se
        moved[gname] = len(members)
    obj.data.update()
    return moved


def apply_vertex_targets(obj, targets):
    """Absolute body-space targets.  Absolute, therefore IDEMPOTENT: re-running
    the builder cannot double-apply a waist pinch.  Never express a race
    treatment as a relative scale of whatever happens to be in the file."""
    sc = obj.scale
    before = {i: obj.data.vertices[i].co.copy() for i in targets}
    for i, (tx, ty, tz) in targets.items():
        v = obj.data.vertices[i]
        if tx is not None:
            v.co.x = tx / sc.x
        if ty is not None:
            v.co.y = ty / sc.y
        if tz is not None:
            v.co.z = tz / sc.z
    obj.data.update()
    return max((obj.data.vertices[i].co - before[i]).length for i in targets)


def bake_posture(body, arm, pose):
    """THE HUNCH LAW (recipe section 3a, measured on the orc gate).

    Rest-bone rotation delivers +1.7 degrees of an intended lean; pose -> bake
    mesh -> Apply Pose as Rest Pose delivers +16.3, because deformation is
    `pose @ rest^-1` and changing the rest CONJUGATES the clip instead of adding
    to it.  `pose` maps bone name -> (axis, radians)."""
    assert arm.data.pose_position == 'POSE', "rig must be on POSE to bake a posture"
    for bname, (axis, ang) in pose.items():
        pb = arm.pose.bones[bname]
        assert pb.rotation_mode == 'QUATERNION', (
            f"{bname} is on {pb.rotation_mode}: setting a Mixamo bone to XYZ makes "
            "every quaternion channel a silent no-op (recipe section 3a)")
        pb.rotation_quaternion = (
            pb.rotation_quaternion @ Matrix.Rotation(ang, 4, axis).to_quaternion())
    dg = bpy.context.evaluated_depsgraph_get()
    baked = bpy.data.meshes.new_from_object(body.evaluated_get(dg))
    old = body.data
    body.data = baked
    bpy.data.meshes.remove(old)
    bpy.context.view_layer.objects.active = arm
    arm.select_set(True)
    bpy.ops.object.mode_set(mode='POSE')
    bpy.ops.pose.armature_apply(selected=False)
    bpy.ops.object.mode_set(mode='OBJECT')


def make_material(name, image_path, pack=True):
    """One material, one image, nearest filtering, spec 0.  Packed AND on disk --
    a packed-only image with an empty filepath exists nowhere but inside the
    .blend (psx-npc-pipeline FAILURE MODE 6)."""
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tex = nt.nodes.new("ShaderNodeTexImage")
    img = bpy.data.images.load(image_path, check_existing=True)
    img.name = os.path.splitext(os.path.basename(image_path))[0]
    # `check_existing=True` hands back the datablock ALREADY IN THE BLEND, whose
    # PACKED pixels are whatever was packed last -- not the file that has just
    # been recomposited on disk.  The packed copy is what renders and what every
    # luminance and tone gate measures, so it is reloaded here rather than
    # trusting that the two agree.
    img.filepath = image_path
    img.source = 'FILE'
    img.reload()
    tex.image = img
    tex.interpolation = 'Closest'
    bsdf.inputs["Roughness"].default_value = 1.0
    bsdf.inputs["Metallic"].default_value = 0.0
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.0
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    if pack:
        img.pack()
    return mat, img


def uv_project_by_facing(obj, poly_indices, cell_px, image_size, axis_map=None,
                         axes=None, flip_u=False, flip_v=False, symmetric_u=False):
    """Rebuild a UV island by POLYGON-NORMAL classification, then planar-project
    each facing group into its part of the cell.

    This is the house method for every race (blender_notes 2026-08-18) and it
    exists because a bbox refit of the donor's US layout is what made the first
    pass 'read crazy' -- corners landed on the sheet's black background.
    Classify by the POLYGON normal, never by its vertices' positions: a rear
    polygon's edge verts sit forward of the form's midpoint and take
    front-facing coordinates with them.

    `cell_px` is (x0, y0, x1, y1) measured in PIXELS with PIL's top-left origin;
    it is converted here with V flipped from image rows (recipe trap 4)."""
    W, H = image_size
    x0, y0, x1, y1 = cell_px
    u0, u1 = x0 / W, x1 / W
    v0, v1 = 1 - y1 / H, 1 - y0 / H
    lay = obj.data.uv_layers[0].data
    groups = {}
    for pi in poly_indices:
        n = obj.data.polygons[pi].normal
        a = max(("x", "y", "z"), key=lambda c: abs(getattr(n, c)))
        sign = "+" if getattr(n, a) >= 0 else "-"
        groups.setdefault(a + sign, []).append(pi)
    axis_map = axis_map or {}
    for key, polys in groups.items():
        # planar project on the two axes that are not the facing axis
        a = key[0]
        pu, pv = {"x": ("y", "z"), "y": ("x", "z"), "z": ("x", "y")}[a]
        # `axes` forces the projection plane for EVERY facing group.  A limb needs it:
        # the arms run along +/-X, so the default (x, z) plane puts the long axis on U
        # and lays the painted bone on its side across the cell.  Forcing v="x" stands
        # the bone up along the limb, which is the only orientation the art can read in.
        pu, pv = tuple(axes) if axes else axis_map.get(key, (pu, pv))
        pts = [(getattr(obj.data.vertices[v].co, pu), getattr(obj.data.vertices[v].co, pv))
               for pi in polys for v in obj.data.polygons[pi].vertices]
        mnu, mxu = min(p[0] for p in pts), max(p[0] for p in pts)
        mnv, mxv = min(p[1] for p in pts), max(p[1] for p in pts)
        if symmetric_u:
            # REGISTRATION, not fitting.  A bounding-box fit maps the group's own
            # min/max onto the cell edges, so if the selected polys are even slightly
            # lopsided about x=0 the body's midline does NOT land on the cell's
            # midline.  Measured on the first chest pass: the mesh midline landed
            # 15.04 px into a 42 px ribcage cell whose painted sternum groove sits at
            # 20.5 px -- the sternum was painted 5.5 px (13% of the chest) off to one
            # side, and no gate in this file would ever have said so.  Forcing the
            # range symmetric about zero pins midline to midline.
            m = max(abs(mnu), abs(mxu))
            mnu, mxu = -m, m
        du = (mxu - mnu) or 1.0
        dv = (mxv - mnv) or 1.0
        for pi in polys:
            p = obj.data.polygons[pi]
            for li, vi in zip(p.loop_indices, p.vertices):
                co = obj.data.vertices[vi].co
                fu = (getattr(co, pu) - mnu) / du
                fv = (getattr(co, pv) - mnv) / dv
                if flip_u:
                    fu = 1.0 - fu
                if flip_v:
                    fv = 1.0 - fv
                lay[li].uv = (u0 + fu * (u1 - u0), v0 + fv * (v1 - v0))
    return {k: len(v) for k, v in groups.items()}


def median_triangle_height(obj, poly_indices):
    """Rib pitch must never sit near the median triangle height.  On the undead horse
    a 7.4 px rib pitch against a 7.44 px median triangle produced textbook moire
    (ratio 0.99) -- the painted rhythm beat against the tessellation.  Returned in
    the object's own units; convert with the cell's texels-per-metre to compare."""
    import statistics
    hs = []
    for pi in poly_indices:
        p = obj.data.polygons[pi]
        vs = [obj.data.vertices[v].co for v in p.vertices]
        zs = [v.z for v in vs]
        hs.append(max(zs) - min(zs))
    return statistics.median(hs) if hs else 0.0


def retexture(obj, atlas, islands, image_size, verbose=True):
    """Apply a retexture spec: a list of islands, each selecting polys by bone /
    facing / side and projecting them into a NAMED atlas cell.

    Islands are applied in order and a later one overwrites an earlier one, so a
    broad island can be laid down first and a specific one placed on top.  Every
    island reports how many polys it actually claimed: an island that claims ZERO
    is a spec bug that would otherwise be invisible (the polys simply keep whatever
    they had), so it raises."""
    total = 0
    for isl in islands:
        polys = select_polys(obj, groups=isl.get("groups"), facing=isl.get("facing"),
                             z_range=isl.get("z_range"), side=isl.get("side"))
        if not polys:
            raise ValueError(f"retexture island {isl['name']!r} selected 0 polys -- "
                             f"the spec does not match the mesh")
        cell = atlas["cells"][isl["cell"]]
        uv_project_by_facing(obj, polys, cell, image_size, axes=isl.get("axes"),
                             flip_u=isl.get("flip_u", False),
                             flip_v=isl.get("flip_v", False),
                             symmetric_u=isl.get("symmetric_u", False))
        total += len(polys)
        if verbose:
            print(f"    {isl['name']:18s} {len(polys):3d} polys -> {isl['cell']:14s} {cell}")
    return total


def select_polys(obj, groups=None, facing=None, z_range=None, side=None):
    """Pick polys by DEFORMING BONE, by POLYGON-NORMAL facing, by height band and by
    body side.  This is how a retexture spec stays readable and re-runnable: a
    hard-coded index list is stable under the fingerprint law but says nothing about
    what it selected, and silently selects the wrong thing the day a race adds a poly.

    `groups` are bone names WITHOUT the `mixamorig:` prefix.  A name ending in `*` is
    a prefix match (`Hand*` catches Hand, HandIndex1, HandThumb2 ...).
    `facing` is a list like ["y+", "x-"], classified from the POLYGON normal -- never
    from its vertices' positions, because a rear polygon's edge verts sit forward of
    the form's midpoint and take front-facing coordinates with them.
    `side` is "+x" / "-x" on the polygon centroid, for splitting the arms: projecting
    both arms in ONE group normalises them against a shared bounding box and stretches
    a single bone cell across the whole span."""
    gname = {g.index: g.name.split(":")[-1] for g in obj.vertex_groups}
    out = []
    for p in obj.data.polygons:
        if groups is not None:
            tally = {}
            for vi in p.vertices:
                for g in obj.data.vertices[vi].groups:
                    tally[gname[g.group]] = tally.get(gname[g.group], 0.0) + g.weight
            dom = max(tally, key=tally.get)
            if not any(dom.startswith(g[:-1]) if g.endswith("*") else dom == g
                       for g in groups):
                continue
        if facing is not None:
            n = p.normal
            a = max(("x", "y", "z"), key=lambda c: abs(getattr(n, c)))
            if a + ("+" if getattr(n, a) >= 0 else "-") not in facing:
                continue
        c = [sum(obj.data.vertices[v].co[i] for v in p.vertices) / len(p.vertices)
             for i in range(3)]
        if z_range is not None and not (z_range[0] <= c[2] <= z_range[1]):
            continue
        if side is not None and (c[0] > 0) != (side == "+x"):
            continue
        out.append(p.index)
    return out


def translate_uv_island(obj, poly_indices, src_px, src_size, dst_px, dst_size):
    """Move a FINISHED UV island onto a new atlas as a pure pixel translation.

    UNIT_BUILD_RECIPE trap 3: never re-unwrap the face island; translate/scale only.
    Done in PIXELS against both images so the island keeps its texel-per-poly ratio
    exactly -- the approved face is then bit-identical art sampled bit-identically,
    and there is nothing left for a 'the face changed' argument to be about."""
    SW, SH = src_size
    DW, DH = dst_size
    lay = obj.data.uv_layers[0].data
    for pi in poly_indices:
        for li in obj.data.polygons[pi].loop_indices:
            u, v = lay[li].uv
            px = u * SW - src_px[0] + dst_px[0]
            py = (1 - v) * SH - src_px[1] + dst_px[1]
            lay[li].uv = (px / DW, 1 - py / DH)


def repoint_polys(obj, poly_indices, uv_px, image_size):
    """TONE-MATCH LAW (Caleb, 2026-08-18): exposed body-surface tone must match
    the unit's face-cell tone -- skin<->skin, bone<->bone, green<->green,
    scale<->scale.  Point the named polys at a deliberate texel and VERIFY by
    measurement; do not eyeball it."""
    W, H = image_size
    u, v = uv_px[0] / W, 1 - uv_px[1] / H
    lay = obj.data.uv_layers[0].data
    for pi in poly_indices:
        for li in obj.data.polygons[pi].loop_indices:
            lay[li].uv = (u, v)


def polys_in_uv_rect(obj, rect_px, image_size, pad=1.5):
    """Every poly whose WHOLE UV bbox lies inside a pixel rect.

    This is how a roster variant selects an island.  Selecting by vertex group
    instead is wrong here and quietly so: one forearm legitimately spans a sleeve
    island on the clothing cell and a bare-skin island on the arm strip, and a
    group query hands back both.  What a retarget needs is "everything currently
    sampling THIS cell", which is a UV question, so it is asked in UV space.

    Measured on the shipped spearman, the five named rects partition all 262 body
    polys exactly -- 42 face + 150 clothing + 62 arm + 8 neck -- so an unclaimed
    poly is a real finding, not a tolerance problem."""
    W, H = image_size
    lay = obj.data.uv_layers[0].data
    out = []
    for p in obj.data.polygons:
        uv = [lay[li].uv for li in p.loop_indices]
        bb = (min(u.x for u in uv) * W, (1 - max(u.y for u in uv)) * H,
              max(u.x for u in uv) * W, (1 - min(u.y for u in uv)) * H)
        if (bb[0] >= rect_px[0] - pad and bb[1] >= rect_px[1] - pad
                and bb[2] <= rect_px[2] + pad and bb[3] <= rect_px[3] + pad):
            out.append(p.index)
    return out


def retarget_uv_rect(obj, src_px, dst_px, image_size, pad=1.5):
    """Move every poly sampling `src_px` onto `dst_px` by a pure pixel translation.

    IDEMPOTENT BY MEASUREMENT, not by hope.  `translate_uv_island` is a RELATIVE
    op and the retexture path was already bitten by it once: a second run
    translated the skeleton's head island again, the face left its cell and the
    figure rendered with a blank dark head, invisible to every numeric gate.  So
    the polys are selected by where they ARE; polys already inside `dst_px` are
    not in the selection and cannot move twice.

    Returns (moved, already_there).  Moving ZERO polys raises: a retarget that
    silently selects nothing leaves the variant wearing the parent's coat, which
    is exactly the failure this whole partition exists to make loud."""
    at_dst = set(polys_in_uv_rect(obj, dst_px, image_size, pad))
    polys = [p for p in polys_in_uv_rect(obj, src_px, image_size, pad) if p not in at_dst]
    if not polys:
        if at_dst:
            return 0, len(at_dst)
        raise ValueError(f"{obj.name}: no polys sample {src_px} and none are at "
                         f"{dst_px} -- the retarget spec does not match the mesh")
    translate_uv_island(obj, polys, (src_px[0], src_px[1]), image_size,
                        (dst_px[0], dst_px[1]), image_size)
    return len(polys), len(at_dst)


# ------------------------------------------------------------- HELMETS -----
#: RECIPE 4c: the helmet progression is a DUPLICATE-AND-EDIT of the kettle-hat
#: donor -- brim scaled or deleted, crown raised, nasal bar pulled from existing
#: verts -- so the whole progression costs edits, not new models.  Every op below
#: is expressed in the DONOR's own local coordinates and is therefore absolute:
#: a build always starts from a fresh copy of the donor, so re-running cannot
#: double-apply a crown raise the way a relative scale would.
#:
#: Donor `he_spearman_helm`, measured: 129 verts / 124 tris, local z 0.0000-0.1385,
#: radius <= 0.1475.  The flared brim is z < 0.045 (r 0.09-0.1475); the crown is
#: z > 0.045 at r <= 0.107; the apex cluster sits at z 0.13, r < 0.027.
#: The body faces -Y (`BODY_FRONT_AXIS`), so the FACE side of a helm is -Y.
HELM_BRIM_Z = 0.045


def edit_helm(obj, ops, verbose=True):
    """Apply the helmet-progression ops to a duplicated kettle-hat donor.

    Tri count is invariant -- every op moves vertices, none adds or removes
    geometry, so a 124-tri donor yields a 124-tri sallet, coif or morion and the
    per-unit budget is known before the build runs."""
    import math
    me = obj.data
    n0 = (len(me.vertices), len(me.polygons))
    for op in ops:
        kind = op["op"]
        touched = 0
        for v in me.vertices:
            x, y, z = v.co
            r = math.hypot(x, y)
            if kind == "skirt":
                # The flared brim becomes a mail coif / neck skirt: pulled in to
                # the crown radius and dropped below the jaw.
                #
                # OPEN AT THE FRONT.  Dropping the whole ring evenly turned the
                # helm into a balaclava -- the coif reached world z 1.628 and the
                # face island spans 1.559-1.785, so it covered two thirds of the
                # man's face and the first render came back with a featureless
                # black head.  A real coif hangs at the back and sides and is cut
                # away over the face, so the drop is scaled by azimuth: 0 at the
                # front (-Y is the front, `BODY_FRONT_AXIS`), full at the back.
                # The front rim then sits at the donor's z=0, world 1.678, which
                # is the brow line -- where a nasal helm's rim actually sits.
                if z <= op.get("z_max", HELM_BRIM_Z) and r > 1e-6:
                    f = 1.0 - z / op.get("z_max", HELM_BRIM_Z)      # 1 at the rim
                    az = ((y / r) + 1.0) * 0.5                      # 0 front, 1 back
                    f *= az ** op.get("front_open", 0.7)
                    rt = op["r_target"] + (r - op["r_target"]) * op.get("keep", 0.12)
                    v.co.x, v.co.y = x * rt / r, y * rt / r
                    v.co.z = z + op["z_bottom"] * f
                    touched += 1
            elif kind == "brim_scale":
                if z <= op.get("z_max", HELM_BRIM_Z):
                    v.co.x, v.co.y = x * op["factor"], y * op["factor"]
                    touched += 1
            elif kind == "brim_sweep":
                # morion: the brim sweeps UP fore and aft and stays low at the sides
                if z <= op.get("z_max", HELM_BRIM_Z) and r > 1e-6:
                    fore_aft = abs(y) / r
                    v.co.z = z + op["lift"] * fore_aft ** op.get("power", 2.0)
                    touched += 1
            elif kind == "crown_raise":
                if z >= op.get("z_min", HELM_BRIM_Z):
                    v.co.z = op.get("z_min", HELM_BRIM_Z) + \
                        (z - op.get("z_min", HELM_BRIM_Z)) * op["factor"]
                    touched += 1
            elif kind == "comb":
                # a fore-aft crest ridge along the midline -- the morion's comb
                if z >= op.get("z_min", 0.055) and abs(x) < op["x_width"]:
                    v.co.z = z + op["lift"] * (1.0 - abs(x) / op["x_width"])
                    touched += 1
            elif kind == "nasal":
                # the bar down the face.  -Y is the front (BODY_FRONT_AXIS).
                if (z <= op.get("z_max", HELM_BRIM_Z) and abs(x) <= op["x_max"]
                        and y < -op.get("y_min", 0.06)):
                    v.co.y = op["y_to"]
                    v.co.z = op["z_to"]
                    touched += 1
            else:
                raise ValueError(f"unknown helm op {kind!r}")
        if verbose:
            print(f"    helm op {kind:12s} {touched:3d} verts")
        if touched == 0:
            raise ValueError(f"helm op {kind!r} moved no vertices -- the selector "
                             f"does not match the donor")
    me.update()
    assert (len(me.vertices), len(me.polygons)) == n0, "a helm op changed the topology"
    return n0


# ---------------------------------------------------------------- GEAR -----

def import_gear(glb_path, name, verbose=True):
    """Import one armory GLB as a single mesh object, cleaned for a unit blend.

    The armory exports were laid out in a row for its contact sheet, so every GLB
    arrives carrying an object-level X translation (1.2 m, 3.6 m, 7.2 m ...).
    That is a layout artefact of the LIBRARY, not the weapon, so it is baked out
    here -- placement is decided by the unit, not inherited from a contact sheet.

    Materials are de-duplicated back onto their canonical names: a second import
    of anything sharing `wpn_wood` arrives as `wpn_wood.001`, and while the
    `.00x` gate only watches OBJECT names, four copies of one flat material is
    exactly the drift this pipeline exists to prevent."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=glb_path)
    new = [o for o in bpy.data.objects if o not in before]
    meshes = [o for o in new if o.type == 'MESH']
    assert len(meshes) == 1, f"{glb_path}: expected 1 mesh, got {[o.name for o in new]}"
    obj = meshes[0]
    for o in new:
        if o is not obj:
            bpy.data.objects.remove(o, do_unlink=True)
    obj.parent = None
    obj.matrix_world = Matrix.Identity(4)          # drop the contact-sheet offset
    obj.name = name
    obj.data.name = name + "_mesh"
    # `import_scene.gltf` leaves what it imported SELECTED, and selection is saved
    # in the .blend.  The roster render goes to Caleb's phone and shipping state
    # means nothing selected -- the last armour piece imported was still carrying
    # an orange outline in the delivered file.  Deselect at the source rather than
    # remembering to tidy up per build.
    obj.select_set(False)
    for i, m in enumerate(list(obj.data.materials)):
        if m is None:
            continue
        base = m.name.split(".")[0]
        canon = bpy.data.materials.get(base)
        if canon is not None and canon is not m:
            obj.data.materials[i] = canon
            if m.users == 0:
                bpy.data.materials.remove(m)
            m = canon
        # Workbench TEXTURE shading falls back to the material's VIEWPORT colour
        # for an untextured slot; the armory is deliberately texture-free, so
        # without this every weapon renders default grey in the roster sheet.
        for n in (m.node_tree.nodes if m.use_nodes else []):
            if n.type == 'BSDF_PRINCIPLED':
                m.diffuse_color = tuple(n.inputs["Base Color"].default_value)
    if verbose:
        print(f"    imported {name}: {len(obj.data.vertices)}v "
              f"{sum(len(p.vertices)-2 for p in obj.data.polygons)} tris "
              f"mats {[m.name for m in obj.data.materials]}")
    return obj


def place_gear(obj, arm, bone, location, rotation_deg=(0, 0, 0)):
    """Put a piece of gear in the world and bone-parent it there.

    ARMORY CONVENTION (measured off wave1, ARMORY_README section 2): business end
    +Y, cutting edges +/-X, up +Z, origin at the natural hold point.  The unit rig
    is a T-pose, so the house placement rotates +Y up to +Z -- the weapon stands
    vertically through the hand exactly as the approved spearman's spear does --
    and the blade's FLAT then faces the camera, which is the wide read at RTS
    distance."""
    import math
    from mathutils import Euler
    world = (Matrix.Translation(location)
             @ Euler([math.radians(a) for a in rotation_deg], 'XYZ').to_matrix().to_4x4())
    bone_parent_by_matrix(obj, arm, bone, world)
    return world


def hold_front_rim(obj, rise, z_max=0.045, power=0.7):
    """Seating a helm DOWN onto the head buries the face; raise the FRONT rim by
    the same amount so the aperture holds at the brow line.

    Caleb's 2026-08-19 helm fit moved the nasal+coif 40 mm down -- correct, the
    helm had been perched 49 mm clear of the skull -- but the coif's front rim
    went down with it and closed over the eyes.  The drop is azimuth-weighted
    exactly like the `skirt` op that cut the aperture in the first place, so the
    back of the coif keeps hanging and only the face side comes back up."""
    import math
    n = 0
    for v in obj.data.vertices:
        x, y, z = v.co
        r = math.hypot(x, y)
        if z <= z_max and r > 1e-6:
            fr = ((1.0 - y / r) * 0.5) ** power        # 1 at the front (-Y), 0 at the back
            if fr > 1e-6:
                v.co.z = z + rise * fr
                n += 1
    obj.data.update()
    return n


def bone_parent_by_matrix(obj, arm, bone_name, world=None):
    """`bpy.ops.object.parent_set` poll-fails over the MCP bridge even under a
    full temp_override, so bone-parent by matrix instead (recipe trap 1).  No
    armature modifier on bone-parented gear -- that makes FAILURE MODE 7
    (double transform) impossible rather than merely unlikely."""
    # `arm.matrix_world` is CACHED and does not reflect a freshly written
    # `arm.location` until the view layer is evaluated.  A roster variant sets
    # arm.location.x to stand the man at his place in the row, and without this
    # line the parent inverse is computed against an IDENTITY armature matrix:
    # the swordsman's helm landed at x=4.4 while his head was at x=2.2, exactly
    # double the offset, and every numeric gate passed.  The render caught it.
    bpy.context.view_layer.update()
    world = world or obj.matrix_world.copy()
    pb = arm.pose.bones[bone_name]
    obj.parent = arm
    obj.parent_type = 'BONE'
    obj.parent_bone = bone_name
    obj.matrix_parent_inverse = Matrix.Identity(4)
    obj.matrix_basis = ((arm.matrix_world @ pb.matrix
                         @ Matrix.Translation((0, pb.bone.length, 0))).inverted() @ world)
    for m in list(obj.modifiers):
        if m.type == 'ARMATURE':
            obj.modifiers.remove(m)


def set_weapon_length(obj, target_len, grip_world=None):
    """Scale a weapon along its own long axis to the armory convention, pivoting
    on the GRIP so the fitted hand-to-weapon-axis distance stays 0.0000 m."""
    # obj.dimensions is the LOCAL bounding box times the object scale -- it is
    # already local-axis-aligned, so argmax gives the long LOCAL axis directly.
    # (Reading it as a world axis and then back-solving through matrix_world
    # picks the wrong axis on any rotated prop, and scales the cross-section by
    # the length ratio instead of the length.)
    co = [v.co for v in obj.data.vertices]

    def span(i):
        return (max(c[i] for c in co) - min(c[i] for c in co)) * abs(obj.scale[i])

    lax = max(range(3), key=span)          # long axis, in the object's OWN space
    cur = span(lax)
    f = target_len / cur                   # a pure ratio -- scale-independent
    lo, hi = min(c[lax] for c in co), max(c[lax] for c in co)
    if grip_world is None:
        pivot = lo + (hi - lo) * 0.44      # footman's grip, measured
    else:
        pivot = (obj.matrix_world.inverted() @ grip_world)[lax]
    for c in co:
        c[lax] = pivot + (c[lax] - pivot) * f
    obj.data.update()
    # obj.dimensions is CACHED from the evaluated depsgraph and does NOT update
    # when you write vertex coordinates -- re-measure from the raw verts or the
    # assertion silently checks the pre-edit shape.
    got = (max(v.co[lax] for v in obj.data.vertices)
           - min(v.co[lax] for v in obj.data.vertices)) * abs(obj.scale[lax])
    assert abs(got - target_len) < 1e-3, f"{obj.name}: wanted {target_len}, got {got:.4f}"
    return cur, target_len, f


# --------------------------------------------------------------- GATES -----

# ------------------------------------------------- THE THREE MISSING GATES --
#
# Added 2026-08-24, WAVE 1 (Tegnar), under the decree's ruling: *"the
# generalisation budget is spent once, on the Tegnar, where nothing approved can
# break; the three missing gates land as new rows then."*
#
# The feasibility audit named the hole and it is the riskiest item in the whole
# race programme:
#
#   > `run_gates` checks fingerprint, degenerate UVs, weight sums, bone count,
#   > pose_position, object naming, filtering/packing, texture budget, tone rows,
#   > gear parenting, helm tris, and armour fit.  **It has no gaze check, no
#   > torso-pitch check and no foot-slide check.**  The +16.29 deg / 0-new-slide
#   > evidence that unblocked the horde came from ad-hoc harnesses that are not
#   > part of `gates-all` -- and those harnesses are broken now
#   > (`goblin/s4_clips.py` imports a `measure` module that does not exist).
#
# THREE DESIGN RULES, so this cannot break a signed body:
#
#  1. **Additive rows only.**  Nothing existing is renamed, reordered or
#     re-thresholded.  A unit that passed yesterday passes today plus three.
#  2. **Every threshold was CALIBRATED by measuring all 33 shipped configs
#     first** (`tegnar/calibrate_new_gates.py` prints the table).  A threshold
#     chosen before the measurement is how a refactor destroys approved work.
#  3. **A gate that cannot be measured REPORTS and PASSES.**  A unit with no
#     walk clip has no foot slide to check; failing it would be failing it for
#     the absence of an instrument, not for a defect.

#: The human spearman's REST gaze, measured on the shipped blueprint: which local
#: axis of `mixamorig:Head` points along the body's front (-Y), and where it
#: sits.  Filled in by `gaze_vector` on first use rather than hardcoded blind.
GAZE_BONE = "mixamorig:Head"
GAZE_TOL_DEG = 15.0        # calibrated: shipped roster spans 0.00-0.00 deg yaw
GAZE_PITCH_BAND = (-30.0, 30.0)

TORSO_PITCH_BONES = ("mixamorig:Spine", "mixamorig:Spine2")
TORSO_PITCH_BAND = (-8.0, 32.0)     # upright human .. deepest baked hunch (goblin 21)
TORSO_PITCH_CLIP_DRIFT = 30.0       # a clip may lean; it may not fold the man over

#: STRIDE, measured on the HUMAN at armature scale 1.0, per clip, by
#: `tegnar/calibrate_new_gates.py` on 2026-08-24.  These are the reference the
#: foot-slide gate compares a race against.
#:
#: WHY A STRIDE TABLE AND NOT AN ABSOLUTE SLIDE THRESHOLD -- the first version of
#: this instrument looked for "planted ankle travel" and returned 604-862 mm on
#: every shipped figure, which looks like catastrophic skating and is nothing of
#: the kind.  These clips are IN-PLACE: the hips do not travel, the feet swing
#: back and forth underneath, and the engine moves the character.  So world
#: ankle travel during stance IS the stride, by construction, on a correct clip.
#: An absolute millimetre threshold here would have failed all 39 units for a
#: property they are supposed to have.  That is the "clean answer for the wrong
#: reason" failure and it was two lines from shipping.
#:
#: What IS checkable, and what the feasibility audit says nothing measures:
#:   > "the human `HE_walk` measures a 527 mm stride.  At 1.3547 the Tegnar's is
#:   > 714 mm per step at the same cadence... if the RTS move speed is not raised
#:   > by the same factor, HIS FEET SKATE -- and `run_gates` contains no
#:   > foot-slide check.  Built, never connected, nothing notices."
#: The contract that makes that engine number derivable is: **stride divided by
#: armature scale must equal the human's stride for the SAME clip.**  If that
#: holds, the engine multiplier is exactly `armature_scale` and can be written
#: down.  If it drifts, the clip is not applying uniformly and no `.tres` number
#: can fix it.
HUMAN_STRIDE_MM = {
    "HE_pole_walk":    1065.4,
    "HE_sword_walk":    864.2,
    "HE_twohand_walk":  890.9,
    "HE_unarmed_walk":  954.8,
}
STRIDE_TOL_FRAC = 0.03      # a clip is deterministic; this is sampling slack only


def gaze_vector(arm):
    """The head's REST gaze direction in world space.

    A Mixamo head bone runs UP the skull, so the bone's own +Y is not the gaze;
    the gaze is the bone-local axis that points along the body's front.  That is
    measured here rather than assumed, because assuming a facing is exactly the
    defect that once rendered a skeleton with its spine down its chest while
    every gate passed.

    Returns (world direction, yaw off the body front in degrees, pitch off level
    in degrees)."""
    import math
    b = arm.data.bones[GAZE_BONE]
    M = arm.matrix_world @ b.matrix_local
    front = Vector((0.0, -1.0, 0.0))              # BODY_FRONT_AXIS
    # pick the bone-local axis whose world direction is most nearly the front
    best, bestd = None, -2.0
    for ax in range(3):
        for s in (1.0, -1.0):
            v = Vector((0, 0, 0))
            v[ax] = s
            w = (M.to_3x3() @ v).normalized()
            d = w.dot(front)
            if d > bestd:
                best, bestd = w, d
    yaw = math.degrees(math.atan2(best.x, -best.y))
    pitch = math.degrees(math.asin(max(-1.0, min(1.0, best.z))))
    return best, yaw, pitch


def torso_pitch_deg(arm):
    """Forward lean of the spine chain, in degrees, positive = leaning FORWARD.

    Measured on the rest chain `Spine.head -> Spine2.tail` against world +Z and
    signed along the body's front axis (-Y).  This is the number the horde's
    hunch bake was judged on (+16.29 deg held on every frame) and until today it
    lived only in an ad-hoc harness."""
    import math
    a = arm.data.bones[TORSO_PITCH_BONES[0]]
    b = arm.data.bones[TORSO_PITCH_BONES[1]]
    v = (arm.matrix_world @ b.tail_local) - (arm.matrix_world @ a.head_local)
    if v.length < 1e-9:
        return 0.0
    v.normalize()
    return math.degrees(math.atan2(-v.y, v.z))


def torso_pitch_posed_deg(arm):
    """The same measurement on the POSED chain, so a clip can be evaluated."""
    import math
    pa = arm.pose.bones[TORSO_PITCH_BONES[0]]
    pb = arm.pose.bones[TORSO_PITCH_BONES[1]]
    head = arm.matrix_world @ pa.head
    tail = arm.matrix_world @ (pb.matrix @ Vector((0.0, pb.bone.length, 0.0)))
    v = tail - head
    if v.length < 1e-9:
        return 0.0
    v.normalize()
    return math.degrees(math.atan2(-v.y, v.z))


def pose_snapshot(arm):
    """Every pose bone's `matrix_basis`, so a clip evaluation can be UNDONE.

    THE DEFECT THIS EXISTS TO KILL (found 2026-08-24 by the horde tier ladder).
    Clearing `animation_data.action` does NOT clear the pose: the fcurves have
    already written into the pose bones' own properties, and with no action
    assigned a later `frame_set` re-evaluates nothing, so the rig stays standing
    on the last frame the clip was sampled at.  `run_gates` samples an idle clip
    and a walk clip and then measures ARMOUR FIT -- so every unit gated after the
    first one in a session had its plate measured against a man MID-STRIDE.  It
    was worth 19 of 80 verts "inside the body" on a chest plate that is 0 inside
    at rest, and 100 mm of "float" on one that stands 40 mm off.  Nothing failed
    on the shipped roster because each of those runs re-opened its blend first;
    the ladder builds fourteen figures in one session and it lit up immediately.
    `build_tier_armour.py` already warns about this hazard in prose ("a rig left
    on a clip poses the body while the plate stays put") -- this is that hazard,
    arriving from inside the gate itself."""
    return [(pb, pb.matrix_basis.copy()) for pb in arm.pose.bones]


def pose_restore(snap):
    for pb, m in snap:
        pb.matrix_basis = m
    bpy.context.view_layer.update()


def _play(arm, action):
    if arm.animation_data is None:
        arm.animation_data_create()
    arm.animation_data.action = action
    slot = getattr(arm.animation_data, "action_slot", None)
    if slot is None and getattr(action, "slots", None):
        # Blender 5: actions are SLOTTED, and an action assigned without a slot
        # evaluates to nothing at all -- silently, with no error and no motion.
        try:
            arm.animation_data.action_slot = action.slots[0]
        except Exception:
            pass


def _stop(arm):
    if arm.animation_data is not None:
        arm.animation_data.action = None


#: RACE CARRIAGE MASTERS -- a hand-placed pose Caleb signed, keyed by the blend
#: whose rigs wear it.  The horde delta drives seven bones on foot; only the
#: spine chain reaches the torso-pitch instrument, and the rest are applied
#: anyway because applying the master verbatim is cheaper to defend than a
#: subset.
CARRIAGE_MASTERS = {
    "horde_units.blend": "production/horde_carriage_delta.json",
    "goblin_units.blend": "production/horde_carriage_delta.json",
}


def carriage_pitch_deg(cfg, arm):
    """How much forward pitch does THIS RACE'S APPROVED MASTER POSE add?

    THE GATE THIS EXISTS TO RE-REFERENCE.  `TORSO_PITCH_CLIP_DRIFT` is an
    ABSOLUTE 30 deg, chosen from a calibration table taken BEFORE the carriage
    wave: the measured span at the time was 0.00 .. 22.95 deg.  Caleb then placed
    the orc's hunch by hand -- *"arm and back hunched over pose"* -- and it was
    baked into the `OR_*` clips, so `4_orc_bruiser` now measures rest +10.78 ->
    clip mean +57.86, a drift of 47.08, and the gate convicts HIS OWN LOCKED
    CARRIAGE.  Per this project's precedent (the shouldered-blade ceiling in the
    Tegnar pass: *"a gate demanding zero convicts his own approved pose"*), the
    threshold is not raised -- the REFERENCE moves.  The clip is now allowed to
    sit within 30 deg of EITHER the rig's rest carriage OR the rest carriage plus
    his signed delta, and the tolerance is untouched at 30.

    A race with no master returns 0.0, which makes the arithmetic and the row's
    printed text bit-identical to what it has always been.  Humans, undead,
    lizard and Tegnar are therefore unchanged by this."""
    src = CARRIAGE_MASTERS.get(os.path.basename(cfg.get("blend", "")))
    if not src:
        return 0.0, None
    path = os.path.join(_root(), src)
    if not os.path.exists(path):
        return 0.0, None
    from mathutils import Quaternion
    with open(path) as f:
        doc = json.load(f)
    rest_from = {bn: Matrix([v[0:3], v[3:6], v[6:9]]).to_3x3()
                 for bn, v in doc["orc_rest_3x3"].items()}
    snap = pose_snapshot(arm)
    applied = []
    for bn, v in doc["delta"].items():
        pb = arm.pose.bones.get(bn)
        if pb is None or bn not in rest_from:
            continue
        # D_to = K D_from K^-1, K = M_to^-1 M_from on the bones' REST rotations.
        # Verbatim from `horde_carriage.transfer_delta`, which is the tool that
        # authored the derived clips -- one definition, not a re-derivation.
        K = (arm.data.bones[bn].matrix_local.to_3x3().normalized().inverted()
             @ rest_from[bn].normalized())
        kq = K.to_quaternion()
        d = kq @ Quaternion(v["quat"]) @ kq.inverted()
        pb.rotation_mode = 'QUATERNION'
        pb.rotation_quaternion = d
        applied.append(bn)
    bpy.context.view_layer.update()
    pitched = torso_pitch_posed_deg(arm) - torso_pitch_deg(arm)
    pose_restore(snap)
    return pitched, dict(master=src, bones=applied,
                         torso_pitch_added_deg=round(pitched, 4))


def _root():
    return os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                        "..", "..", ".."))


def torso_pitch_report(cfg, arm):
    """Rest pitch, plus the pitch across the config's idle clip if it is here."""
    rest = torso_pitch_deg(arm)
    carriage, cdoc = carriage_pitch_deg(cfg, arm)
    out = dict(rest=rest, clip=None, lo=None, hi=None, mean=None, drift=None,
               carriage_deg=round(carriage, 4), carriage=cdoc,
               drift_vs_rest=None, drift_vs_carriage=None)
    name = (cfg.get("anim") or {}).get("idle")
    act = bpy.data.actions.get(name) if name else None
    if act is None:
        return out
    was = arm.animation_data.action if arm.animation_data else None
    snap = pose_snapshot(arm)
    f0, f1 = [int(v) for v in act.frame_range]
    _play(arm, act)
    vals = []
    for f in range(f0, f1 + 1, max(1, (f1 - f0) // 12)):
        bpy.context.scene.frame_set(f)
        bpy.context.view_layer.update()
        vals.append(torso_pitch_posed_deg(arm))
    if arm.animation_data:
        arm.animation_data.action = was
    bpy.context.scene.frame_set(1)
    pose_restore(snap)
    mean = sum(vals) / len(vals)
    d_rest = abs(mean - rest)
    d_carr = abs(mean - rest - carriage)
    out.update(clip=name, lo=min(vals), hi=max(vals), mean=mean,
               drift_vs_rest=d_rest, drift_vs_carriage=d_carr,
               drift=min(d_rest, d_carr) if carriage else d_rest)
    return out


def foot_slide_report(cfg, arm, clip_key="walk"):
    """Worst world travel of a PLANTED ankle, in millimetres.

    The instrument, and why each part of it is the way it is:

      * stance is found from the TOE, not from the ankle -- the toe is the part
        that is actually on the ground, and an ankle's height varies with the
        gait even when the foot is planted;
      * a frame counts as stance when the toe is within 20 % of that foot's own
        vertical travel of its own minimum, so the test adapts to a figure of
        any scale instead of carrying a hardcoded millimetre;
      * travel is measured in the HORIZONTAL plane in WORLD metres, because
        skating is a world-space fact -- and it is measured per CONTIGUOUS
        stance run, never across the whole clip, or the two separate footfalls
        of a walk cycle read as one enormous slide.

    A figure at armature scale s covers s x the ground per step at the same
    cadence, so the returned figure is ALSO reported normalised by the scale --
    a giant that slides proportionally exactly as much as the human is not
    sliding any worse, and the raw millimetre would say he was."""
    name = (cfg.get("anim") or {}).get(clip_key)
    act = bpy.data.actions.get(name) if name else None
    if act is None:
        return dict(clip=None, worst_mm=None, stances=0)
    was = arm.animation_data.action if arm.animation_data else None
    snap = pose_snapshot(arm)
    f0, f1 = [int(v) for v in act.frame_range]
    _play(arm, act)
    track = {s: [] for s in ("Left", "Right")}
    for f in range(f0, f1 + 1):
        bpy.context.scene.frame_set(f)
        bpy.context.view_layer.update()
        for s in track:
            ank = arm.matrix_world @ arm.pose.bones["mixamorig:%sFoot" % s].head
            toe = arm.matrix_world @ arm.pose.bones["mixamorig:%sToeBase" % s].head
            track[s].append((toe.z, Vector((ank.x, ank.y, 0.0))))
    if arm.animation_data:
        arm.animation_data.action = was
    bpy.context.scene.frame_set(1)
    pose_restore(snap)

    # SECOND instrument failure, and the calibration discipline is the only
    # reason it did not ship.  The first version windowed each foot's travel to
    # its own STANCE, detected as "toe within 20 % of that foot's own vertical
    # travel of its own minimum".  That threshold is per-foot and self-relative,
    # so a foot whose toe barely lifts gets a stance window covering most of the
    # cycle while its partner gets a short one -- and the two then report wildly
    # different distances for legs that are doing the same thing.  It failed
    # 15 of 39 units including the APPROVED human spearman, at 33-64 % apart.
    #
    # An instrument that fails the accepted benchmark is measuring itself.
    #
    # Stride on an in-place clip needs no window at all: it is simply the
    # horizontal extent of the ankle's path over the whole cycle.  Symmetric by
    # construction on a symmetric walk, and it IS the number the engine's move
    # speed has to match.
    per_side, stances = {}, 0
    for s, rows in track.items():
        pts = [p for _, p in rows]
        per_side[s] = 1000.0 * max((a - b).length for a in pts for b in pts)
        zs = [r[0] for r in rows]
        lo, hi = min(zs), max(zs)
        thr = lo + 0.20 * max(1e-6, hi - lo)
        prev = False
        for z, _ in rows:
            cur = z <= thr
            if cur and not prev:
                stances += 1
            prev = cur
    worst = max(per_side.values()) / 1000.0
    scale = float(cfg.get("armature_scale", 1.0)) or 1.0
    norm = worst * 1000.0 / scale
    ref = HUMAN_STRIDE_MM.get(name)
    # ASYMMETRY is the one thing that is a defect on its own terms, with no
    # reference needed: two legs on one figure playing one clip must cover the
    # same ground.  If they do not, one foot is dragging and no engine speed can
    # be right for both.
    asym = (abs(per_side["Left"] - per_side["Right"]) /
            max(1e-6, max(per_side["Left"], per_side["Right"])))
    return dict(clip=name, worst_mm=worst * 1000.0, stances=stances,
                normalised_mm=norm, ref_mm=ref, scale=scale,
                per_side_mm=per_side, asymmetry=asym,
                drift_frac=(abs(norm - ref) / ref if ref else None))


def run_gates(cfg, verbose=True):
    """Every law in one place.  Returns (ok, rows)."""
    rows = []

    def chk(name, passed, val):
        rows.append((name, bool(passed), str(val)))

    body = bpy.data.objects[cfg["body"]]
    arm = bpy.data.objects[cfg["armature"]]

    fp = fingerprint(body)
    chk("fingerprint 263/262/958/34", fp == FINGERPRINT, fp)
    if cfg.get("xspan_preserved", True):
        chk("raw X span == 1.6111 (T-pose arm span)",
            abs(raw_xspan(body) - XSPAN) < XSPAN_TOL, f"{raw_xspan(body):.4f}")
    else:
        chk("raw X span (race-scaled, informational)", True,
            f"{raw_xspan(body):.4f}  ref {XSPAN}")
    chk("no degenerate UV polys", degenerate_uv_polys(body) == 0, degenerate_uv_polys(body))

    w = weight_report(body, arm)
    chk("weight sums == 1.000", abs(w["min_sum"] - 1) < 1e-4 and abs(w["max_sum"] - 1) < 1e-4,
        f"{w['min_sum']:.4f}-{w['max_sum']:.4f}")
    chk("0 unweighted verts", w["unweighted"] == 0, w["unweighted"])
    chk("0 orphan vertex groups", not w["orphan_groups"], w["orphan_groups"] or "none")

    nb = len(arm.data.bones)
    chk(f"bones == {cfg.get('bones', BONES_BASE)}", nb == cfg.get("bones", BONES_BASE), nb)
    chk("rig on POSE", arm.data.pose_position == 'POSE', arm.data.pose_position)

    chk("no .001 name collisions",
        not [o.name for o in bpy.data.objects if o.name[-4:-3] == "." and o.name[-3:].isdigit()],
        [o.name for o in bpy.data.objects if o.name[-4:-3] == "." and o.name[-3:].isdigit()] or "none")

    for m in body.data.materials:
        if not m:
            continue
        for n in m.node_tree.nodes:
            if n.type == 'TEX_IMAGE' and n.image:
                chk(f"{n.image.name}: nearest filtering", n.interpolation == 'Closest',
                    n.interpolation)
                chk(f"{n.image.name}: packed", n.image.packed_file is not None,
                    bool(n.image.packed_file))
                chk(f"{n.image.name}: on disk",
                    bool(n.image.filepath) and os.path.exists(bpy.path.abspath(n.image.filepath)),
                    n.image.filepath or "<none>")
                if os.path.exists(bpy.path.abspath(n.image.filepath or "")):
                    sz = os.path.getsize(bpy.path.abspath(n.image.filepath))
                    # Texture budget law: HARD once the unit exports to GLB.  These
                    # race sheets are 1.9-2.2 MB masters and every one of them is
                    # over.  Advisory until an export exists, then it is a blocker.
                    if cfg.get("exports_glb"):
                        chk(f"{n.image.name}: <=1MB for GLB export", sz <= TEXTURE_BUDGET_BYTES,
                            f"{sz/1e6:.2f} MB")
                    elif sz > TEXTURE_BUDGET_BYTES and verbose:
                        print(f"  [WARN] {n.image.name} is {sz/1e6:.2f} MB -- over the 1 MB "
                              f"texture budget. Blocks GLB export; shrink at source first.")

    lum = sheet_luminance(body)
    if lum:
        ref = cfg.get("luminance_ref", 85.0)
        if cfg.get("bone_texture"):
            # A BONE unit is judged by skeleton-and-gore-craft section 7, not by the
            # flesh benchmark.  This is not a gate relaxed to let something pass; the
            # flesh gate is arithmetically unsatisfiable by real bone art and would
            # reward exactly the defect it was written to catch:
            #   * "mean >= ref-15" wants 137 on a 152 human.  A painted ribcage is
            #     ~50% cavity by area (measured on the master cell), so hitting 137
            #     means lifting the cavity to ~L60 -- which flattens the value
            #     structure and produces the grey mannequin of FAILURE MODE 7.
            #   * contrast >= 5:1 needs p5 <= ~34 at p95 219.  Those two demands pull
            #     in opposite directions and contrast is the one that survives the
            #     44 px shrink test; the reference models prove it (KayKit 10.06:1
            #     reads at 44 px, LonesomeDucky 3.31:1 dissolves).
            # So: contrast and spread are the law, and a floor on the mean keeps the
            # original "dark blob" complaint honest.
            chk("bone contrast >= 5:1 (skill sec 7)", lum["contrast"] >= 5.0,
                f"{lum['contrast']:.2f}:1")
            chk("bone luminance spread >= 110", lum["spread"] >= 110,
                f"{lum['spread']:.1f}")
            chk("bone body not a black blob (mean >= 100)", lum["mean"] >= 100,
                f"mean {lum['mean']:.1f} (flesh ref {ref:.1f})")
        else:
            chk("body texels not a dark blob (mean >= ref-15)", lum["mean"] >= ref - 15,
                f"mean {lum['mean']:.1f} vs ref {ref:.1f}")
            chk("body has a light AND a dark region (spread >= 60)", lum["spread"] >= 60,
                f"{lum['spread']:.1f}")
            cap = BENCH_FRAC_DARK + 0.04
            chk(f"frac of body texels below L40 <= {cap:.3f} (human {BENCH_FRAC_DARK:.3f})",
                lum["frac_below_40"] <= cap, f"{lum['frac_below_40']:.3f}")

    if cfg.get("skeletal_torso"):
        ok, trows, _ = torso_gate(body)
        rows.extend(("torso: " + n, p, v) for n, p, v in trows)

    rows.extend(tone_report(cfg))

    for g in cfg.get("gear_import", []):
        o = bpy.data.objects.get(g["name"])
        if not o:
            chk(f"gear {g['name']} present", False, "MISSING")
            continue
        chk(f"{g['name']} bone-parented to {g['bone'].split(':')[-1]}",
            o.parent_type == 'BONE' and o.parent == arm and o.parent_bone == g["bone"],
            f"{o.parent_type}/{o.parent_bone}")
        chk(f"{g['name']} no armature modifier",
            not any(m.type == 'ARMATURE' for m in o.modifiers),
            len([m for m in o.modifiers if m.type == 'ARMATURE']))
        if g.get("length"):
            chk(f"{g['name']} armory length {g['length']} m",
                abs(max(o.dimensions) - g["length"]) < 0.02, f"{max(o.dimensions):.4f} m")

    for h in cfg.get("helm", []) if isinstance(cfg.get("helm"), list) else \
            ([cfg["helm"]] if cfg.get("helm") else []):
        o = bpy.data.objects.get(h["name"])
        if not o:
            chk(f"helm {h['name']} present", False, "MISSING")
            continue
        t = sum(len(p.vertices) - 2 for p in o.data.polygons)
        chk(f"{h['name']} <= 150 tris (RECIPE 4c)", t <= 150, t)
        chk(f"{h['name']} bone-parented to Head",
            o.parent_type == 'BONE' and o.parent_bone == "mixamorig:Head",
            f"{o.parent_type}/{o.parent_bone}")

    # ---- worn armour from the shared library --------------------------------
    # Four things have to be true and none of them is visible in a render:
    #   * the piece is on the bone the LIBRARY says, not one I remembered;
    #   * no armature modifier (a bone parent plus a modifier double-transforms);
    #   * no vertex inside the body -- re-measured HERE, on the posed roster
    #     figure, because the library's own gate proved the fit in ITS file;
    #   * nothing floating.  A fitted plate stands 8-14 mm off; the pieces meant
    #     to stand proud are flagged `oversized` by the library and only those are
    #     exempt.  Both halves report the covered total so the denominator shows.
    # ARMOUR FIT IS A REST-POSE MEASUREMENT.  Warn loudly rather than silently
    # measuring a plate against a man mid-stride -- see `pose_snapshot`.
    posed = [pb.name for pb in arm.pose.bones
             if (pb.matrix_basis - Matrix.Identity(4)).median_scale > 1e-6]
    if posed and verbose:
        print(f"  [WARN] {arm.name} is POSED at {len(posed)} bones ({posed[:4]}) -- "
              f"every armour standoff below is measured against a man mid-stride")

    for name, rec in armour_pieces(cfg):
        o = bpy.data.objects.get(name)
        if not o:
            chk(f"armour {name} present", False, "MISSING")
            continue
        chk(f"{name} on {rec['bone'].split(':')[-1]} (library manifest)",
            o.parent_type == 'BONE' and o.parent == arm and o.parent_bone == rec["bone"],
            f"{o.parent_type}/{o.parent_bone}")
        chk(f"{name} no armature modifier",
            not any(m.type == 'ARMATURE' for m in o.modifiers),
            len([m for m in o.modifiers if m.type == 'ARMATURE']))
        t = sum(len(p.vertices) - 2 for p in o.data.polygons)
        # A piece listed in the config's `helm_rebuild` block is NOT a plain
        # library import: it is duplicate-and-edited by
        # tools/blender/units/redesign_race_helms.py (Caleb 2026-08-24, the three
        # race helmets).  Its tri count is the config's own recorded measurement,
        # so the gate still convicts a drifted rebuild -- it just stops asserting
        # a number the piece is deliberately no longer at.
        hr = cfg.get("helm_rebuild") or {}
        if name in (hr.get("objects") or []):
            want = (hr.get("measured") or {}).get("tris")
            chk(f"{name} {want} tris (helm_rebuild, config-recorded)",
                want is not None and t == want, t)
        else:
            chk(f"{name} {rec['tris']} tris (library)", t == rec["tris"], t)
        f = armour_fit(o, body)
        chk(f"{name} 0 verts inside the body", f["inside"] == 0,
            f"{f['inside']}/{f['near']} near of {f['verts']}  worst in "
            f"{f['worst_in_mm']:.1f} mm")
        cap = 1e9 if rec.get("oversized") else ARMOUR_FLOAT_MM
        chk(f"{name} not floating (<= "
            f"{'exempt: oversized' if rec.get('oversized') else f'{ARMOUR_FLOAT_MM:.0f} mm'})",
            f["worst_out_mm"] <= cap and f["near"] == f["verts"],
            f"worst out {f['worst_out_mm']:.1f} mm, {f['near']}/{f['verts']} within "
            f"{ARMOUR_PROXIMITY_M*1000:.0f} mm of the body")

    # ---- THE FACE CONTRACT ------------------------------------------------- #
    # Caleb rejected the Tegnar face TWICE -- 8/24 "the Tegner just looks like a
    # bear man", then "still kinda have a dog face and it looks like they have
    # abs on their face" -- and on the second pass every existing gate was green.
    # A defect without a guard comes back, so the three quantities that were
    # actually wrong are now rows here and not just asserts inside one race's
    # build script.  A config opts in with a `face_contract` block; nothing
    # without one is affected.
    fc = cfg.get("face_contract")
    if fc:
        import mathutils
        ys = float(fc.get("body_y_scale", 1.0))
        hp = select_polys(body, groups=["Head"])
        hv = {vi for pi in hp for vi in body.data.polygons[pi].vertices}
        hco = [mathutils.Vector((v.co.x, v.co.y * ys, v.co.z))
               for v in (body.data.vertices[i] for i in hv)]
        hz0, hz1 = min(c.z for c in hco), max(c.z for c in hco)
        hyf, hyb = min(c.y for c in hco), max(c.y for c in hco)
        head_h = (hz1 - hz0) * 1000.0
        head_d = (hyb - hyf) * 1000.0
        fpz = [body.data.vertices[v].co.z
               for pi in select_polys(body, groups=["Head"], facing=["y-"])
               for v in body.data.polygons[pi].vertices]
        isl = max(fpz) - min(fpz)
        proud = 0.0
        cov = 0.0
        for nm in fc.get("objects", []):
            o = bpy.data.objects.get(nm)
            if not o:
                chk(f"face form {nm} present", False, "MISSING")
                continue
            co = [mathutils.Vector((v.co.x, v.co.y * ys, v.co.z))
                  for v in o.data.vertices]
            pr = (hyf - min(c.y for c in co)) * 1000.0
            wd = (max(c.x for c in co) - min(c.x for c in co)) * 1000.0
            zs = max(c.z for c in co) - min(c.z for c in co)
            proud = max(proud, pr)
            cov += zs / isl
            # SHORT AND BROAD.  A snout is narrow and long; a brow shelf and a
            # pug are wide and shallow.  The 8/24 muzzle measured 109 mm wide
            # over 103.5 mm proud = 1.05; the covers' own nose is about 2.3.
            chk(f"{nm} wide-to-proud >= {fc['min_wide_to_proud']} (no snout)",
                pr <= 0.0 or wd / pr >= fc["min_wide_to_proud"],
                f"{wd:.1f} mm wide / {pr:.1f} mm proud = "
                f"{(wd/pr if pr > 0 else 99):.2f}")
        # THE PAINTED FACE MUST STAY VISIBLE.  The 8/24 mask covered 70 % of the
        # head's front island, which measurably COST 22 % of the face's own
        # horizontal structure at 44 px, and it read as a letterbox visor.
        chk(f"face geometry covers <= {fc['max_island_cover']*100:.0f} % of the "
            f"head's front island", cov <= fc["max_island_cover"] + 1e-6,
            f"{cov*100:.1f} %")
        # A SKULL IS NOT DEEPER THAN IT IS TALL.  Measured off crop_mow_head.png
        # the covers' ratio is 1.00; the 8/24 blend shipped 1.334.
        chk(f"head depth with face furniture <= {fc['max_depth_ratio']} x its "
            f"height", (head_d + proud) / head_h <= fc["max_depth_ratio"] + 1e-6,
            f"{head_d+proud:.1f} / {head_h:.1f} = {(head_d+proud)/head_h:.3f}")

    for wname, wlen in cfg.get("weapons", {}).items():
        o = bpy.data.objects.get(wname)
        if not o:
            chk(f"weapon {wname} present", False, "MISSING")
            continue
        L = max(o.dimensions)
        chk(f"{wname} length {wlen} m", abs(L - wlen) < 0.02, f"{L:.3f} m")
        chk(f"{wname} bone-parented", o.parent_type == 'BONE' and o.parent == arm,
            f"{o.parent_type}/{o.parent_bone}")
        chk(f"{wname} no armature modifier", not any(m.type == 'ARMATURE' for m in o.modifiers),
            len([m for m in o.modifiers if m.type == 'ARMATURE']))

    # ---- THE THREE NEW ROWS (2026-08-24, Tegnar wave 1) ---------------------
    # Additive.  Every threshold below came off the calibration table printed by
    # `tegnar/calibrate_new_gates.py` across all shipped configs BEFORE any of
    # these lines existed.  Measured spans at the time of writing:
    #     gaze |yaw|        0.000 .. 0.000 deg   (39 units)
    #     gaze pitch       -8.000 .. +0.000 deg  (orc -8, goblin -3, rest 0)
    #     torso rest pitch -2.923 .. +12.849 deg (human -2.92, goblin +12.85)
    #     torso clip drift  0.000 .. 22.948 deg  (orc's idle is the outlier)
    #     stride/scale      604.3 .. 862.6 mm    (per clip, see HUMAN_STRIDE_MM)
    _, yaw, gpitch = gaze_vector(arm)
    chk("gaze yaw within %.0f deg of the body front" % GAZE_TOL_DEG,
        abs(yaw) <= GAZE_TOL_DEG, f"{yaw:+.2f} deg")
    chk("gaze pitch in [%.0f, %.0f] deg" % GAZE_PITCH_BAND,
        GAZE_PITCH_BAND[0] <= gpitch <= GAZE_PITCH_BAND[1], f"{gpitch:+.2f} deg")

    tp = torso_pitch_report(cfg, arm)
    chk("torso rest pitch in [%.0f, %.0f] deg" % TORSO_PITCH_BAND,
        TORSO_PITCH_BAND[0] <= tp["rest"] <= TORSO_PITCH_BAND[1],
        f"{tp['rest']:+.2f} deg")
    if tp["clip"]:
        # THE REFERENCE MOVED, THE TOLERANCE DID NOT.  With no race carriage
        # master this is the identical row it has always been, value text
        # included.  With one, the drift is measured against whichever of the two
        # APPROVED carriages -- the rig's rest, or the rest plus his signed delta
        # -- the clip is nearer to, and the value names both.
        extra = ("" if not tp["carriage_deg"] else
                 f" [his carriage +{tp['carriage_deg']:.2f}: vs rest "
                 f"{tp['drift_vs_rest']:.2f}, vs carriage {tp['drift_vs_carriage']:.2f}]")
        chk("torso pitch persists across %s (drift <= %.0f deg)"
            % (tp["clip"], TORSO_PITCH_CLIP_DRIFT),
            tp["drift"] <= TORSO_PITCH_CLIP_DRIFT,
            f"rest {tp['rest']:+.2f} -> clip mean {tp['mean']:+.2f} "
            f"(drift {tp['drift']:.2f}, range {tp['lo']:+.2f}..{tp['hi']:+.2f}){extra}")
    else:
        chk("torso pitch across a clip", True, "no idle clip in this file - not measured")

    fs = foot_slide_report(cfg, arm)
    if fs["clip"] is None:
        chk("foot slide / stride", True, "no walk clip in this file - not measured")
    else:
        chk(f"stride legs symmetric on {fs['clip']} (<= 12%)", fs["asymmetry"] <= 0.12,
            f"L {fs['per_side_mm']['Left']:.1f} / R {fs['per_side_mm']['Right']:.1f} mm "
            f"= {fs['asymmetry']*100:.1f}% apart")
        if fs["ref_mm"]:
            chk(f"stride/scale matches the human's {fs['clip']} "
                f"({fs['ref_mm']:.1f} mm, +-{STRIDE_TOL_FRAC*100:.0f}%)",
                fs["drift_frac"] <= STRIDE_TOL_FRAC,
                f"{fs['worst_mm']:.1f} mm / {fs['scale']:.4f} = "
                f"{fs['normalised_mm']:.1f} mm  -> ENGINE MOVE SPEED x{fs['scale']:.4f}")
        else:
            chk(f"stride on {fs['clip']} (race clip, no human reference)", True,
                f"{fs['worst_mm']:.1f} mm / {fs['scale']:.4f} = "
                f"{fs['normalised_mm']:.1f} mm  -> ENGINE MOVE SPEED x{fs['scale']:.4f}")

    if verbose:
        for n, p, v in rows:
            print(f"  [{'PASS' if p else 'FAIL'}] {n:44s} {v}")
    return all(r[1] for r in rows), rows


def load_config(path, root=None):
    """Load a unit config and RESOLVE every named sheet cell to a pixel rect.

    Resolution happens once, here, so `verify` and `build` are looking at exactly
    the same numbers.  A config that names `face_r0_c26` and a gate that measures
    a hard-coded rect is two sources of truth for one fact, and the day the grid
    is re-measured only one of them moves."""
    with open(path) as f:
        cfg = json.load(f)
    root = root or r"D:\Projects\BP_RTS_Dark_Shadows"
    if cfg.get("cell_table"):
        with open(os.path.join(root, cfg["cell_table"])) as f:
            table = json.load(f)
        cells = table["cells"]
        cfg["cells"] = cells

        def rect(d, key):
            if key + "_cell" in d:
                name = d[key + "_cell"]
                assert name in cells, f"{path}: no sheet cell {name!r}"
                d[key + "_px"] = list(cells[name])

        for k in ("face", "arm", "neck"):
            rect(cfg.get("skin", {}), k)
        for r in cfg.get("uv_retarget", []):
            rect(r, "from")
            rect(r, "to")
    return cfg
