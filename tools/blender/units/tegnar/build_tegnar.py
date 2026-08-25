"""Build the TEGNAR UMEN RIDER -- BLACK BEAST-MAN REWORK, 2026-08-24.  Re-runnable.

    blender -b --factory-startup --python build_tegnar.py -- [--apply]

Dry run by default; `--apply` is the only thing that writes.

WHAT CHANGED AND WHY
--------------------
Caleb, verbatim: *"the Tegner just looks like a bear man which isnt quite what we
want ... its a mix of a frank frazzeta beasty man, waering barbarian helmets and
cloth.  think like ultra ripped black skinned beast man that almost looks like
how the orc does but black and not green."*

Deleted: `_muzzle` and `_ears` as built from the LIZARD SNOUT (a blunt forward
animal muzzle and small round ursine ears -- that is a bear), the fur `_mantle`,
and the five-row `_lamellar` cuirass (his direction supersedes the lamellar
language; a covered torso cannot read as ripped).

Built: an APE/OGRE face mass duplicated **out of the orc's own head**, pointed
swept-back ears, the orc's signed tusks, a five-part barbarian helm, a shoulder
yoke that buys the trapezius wedge and the deltoid cap, a one-shoulder oxblood
cloak, and a bone-white apron.

WHAT THE ORC DONOR ACTUALLY GAVE, MEASURED
------------------------------------------
The brief said *"rebuild the head from the shipped ORC's head."*  Measured, the
orc has **no head mesh**: `or_bruiser_body` is `he_spearman_body` verbatim (434 t
/ 263 v, same fingerprint), and the orc's beast read is carried by exactly two
things -- `or_bruiser_tusks` (6 t / 8 v) and the green face paint.  So "the orc's
head" IS the shared human head, and rebuilding from it means duplicating **the
head's own front-facing polygons** and editing them.  That is what happens below,
and it is strictly better than the lizard snout: the donor patch is already
curved like a skull and already registered to it, so the brow shelf lands on the
brow instead of being flown there.

Taken from the orc donor blend (`horde_units.blend`, opened read-only):
  * `or_bruiser_tusks`  -> `tg_umen_rider_tusks`, the SIGNED tusk register
    (Caleb approved those 8/18), re-seated on the Tegnar jaw.
  * `or_bruiser_tusks`  -> five COMB BLADES on the helm crown.  A tusk is
    already a small swept triangular spike; five of them standing on the crown
    is the *Union Forever* comb, for 15 tris and no new primitive.
  * `or_bruiser_crude_cap` -> the helm's skullcap shell, re-domed and re-seated.

THE FACE, from `crop_uf_head.png` / `crop_mow_head.png` / `crop_nsr_head.png`
----------------------------------------------------------------------------
Read off the paintings, not remembered:
  * almost no forehead -- the cranium slopes back hard from the brow;
  * ONE continuous rolled brow shelf, deeply undercut, casting a hard black band.
    At 44 px the eye IS the brow shadow;
  * the muzzle is SHORT and BROAD, hanging off the LOWER half of the face under
    that shelf, never at eye level;
  * a broad flat upturned PUG nose with large forward-flaring nostrils;
  * a wide lipless slash and a massive square jutting jaw.

The donor mid-face band is therefore subdivided once and driven into three
stations -- brow shelf proud, eye slot pulled BACK (the undercut), muzzle proud
and lower -- then solidified, so the piece is a closed shell with a genuine
undercut rather than a box bolted to the face.

  THE OLD BUILD'S OWN RECORD OF WHY THIS MATTERS, kept because it is the same
  trap: *"the first table was a constant-height, barely-tapering tube, which
  rendered as a flat pale BOX bolted to the face at eye level, reading as a
  visor.  Every number in that table was inside its stated tolerance and the
  moire, fingerprint, weight and fit gates all passed."*  Only a render says.

THE BODY IS STILL THE HUMAN BODY, UNTOUCHED
-------------------------------------------
Decree 8/24: body at `armature_scale 1.3547`, **NO rest surgery**.  Fingerprint
263/262/958/34, `vhash` bit-identical, 41 rest bones bit-identical -- asserted
below.  Height 1.7999 x 1.3547 = 2.4384 m = 8 ft.  "Ultra ripped" is bought in
the TEXTURE (the four-step value ladder, `build_tegnar_sheet.py`) and in the
additive yoke's outline, never in body geometry.

SEPARATION FROM THE ORC -- five features, deliberate
----------------------------------------------------
  1. SCALE          1.3547 -> 2.4383 m against the orc's 1.05 -> 1.89 m
  2. POSTURE        the orc stoops (18 deg baked into its rest); the Tegnar
                    stands bolt upright, rest bit-identical to the human's
  3. CLOTH vs SLAB  yoke + one-shoulder cloak + apron + painted bindings against
                    the orc's bare chest, one pauldron and a brown kilt
  4. HEAD OUTLINE   a jagged five-blade comb against the orc's smooth flat cap
  5. VALUE + HUE    warm charcoal, R-dominant, hide 43-160 in four steps against
                    the orc's flat olive (84,107,60)

No procedural geometry: every object below is a DUPLICATE of existing mesh with
its vertices edited.
"""
import json
import math
import os
import sys

import bpy
import bmesh
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import unit_lib as L                                            # noqa: E402

ROOT = r"D:\Projects\BP_RTS_Dark_Shadows"
ARMOR = r"D:\Projects\Asset COllector\armor\exports"
HUMAN = os.path.join(ROOT, r"assets\models\units\human_empire\human_empire_units.blend")
HORDE = os.path.join(ROOT, r"assets\models\units\horde\horde_units.blend")
OUT_DIR = os.path.join(ROOT, r"assets\models\units\tegnar")
OUT = os.path.join(OUT_DIR, "tegnar_units.blend")
SHEET = os.path.join(ROOT, r"assets\textures\units\tg_units_sheet.png")
ATLAS = os.path.join(ROOT, r"assets\textures\units\tg_units_atlas.json")

U = "tg_umen_rider"
RIG = "PSXRig_tegnar"
MAT = "tg_units_mat"

import tegnar_spec as TS                                          # noqa: E402

#: Caleb, 2026-08-24: *"i would say the tegners horses and maybe them need to be
#: liek 20 percent bigger too."*  1.3547 x 1.20.  ONE definition, in
#: `tegnar_spec.py`, because six files carried this literal and five of them
#: agreeing is a rig, a horse and a grip that disagree with each other while
#: every gate passes.
SCALE = TS.SCALE                    # 1.6256
TEGNAR_H = TS.TEGNAR_H              # 2.9261 m

#: the human body's own un-applied object scale.  A vertex edit on any object
#: that shares this parenting is in BODY space: y must be divided by 1.13 to be
#: read as metres.  Mixing the two spaces sheared every limb it touched.
BODY_YS = TS.BODY_YS

PARTS = ("_muzzle", "_ears", "_tusks", "_helm", "_yoke", "_cloak", "_apron", "_belt")

#: MEASURED on `he_spearman_body`, printed by the build and asserted.  Every head
#: station below is quoted in these coordinates: WORLD metres on the UNSCALED
#: body (multiply by 1.3547 for the shipped figure).
HEAD_Z0, HEAD_Z1 = 1.5677, 1.7999          # chin .. crown, 232.2 mm
HEAD_HX = 0.0811                           # half-width
HEAD_YF = -0.1317                          # face plane (most forward point)


# ------------------------------------------------------------------ helpers --

def tris(o):
    return sum(len(p.vertices) - 2 for p in o.data.polygons)


def bbox(o, world=False):
    if world:
        # `matrix_world` is CACHED and reading it straight after a re-parent
        # returns the PREVIOUS evaluation's matrix.
        bpy.context.view_layer.update()
    m = o.matrix_world if world else Matrix.Identity(4)
    co = [m @ v.co for v in o.data.vertices]
    return (Vector((min(c.x for c in co), min(c.y for c in co), min(c.z for c in co))),
            Vector((max(c.x for c in co), max(c.y for c in co), max(c.z for c in co))))


def purge(name):
    o = bpy.data.objects.get(name)
    if o is not None:
        d = o.data
        bpy.data.objects.remove(o, do_unlink=True)
        if d is not None and d.users == 0:
            (bpy.data.meshes if isinstance(d, bpy.types.Mesh)
             else bpy.data.armatures).remove(d)
        return True
    return False


def append_object(blend, name, as_name):
    """Append ONE object out of another blend.  `wm.append` drags the object's
    PARENT in with it -- asking for one cap brings `PSXRig_orc` as well, and left
    unhandled that is a second armature living in a race blend that names one."""
    d = blend + os.sep + "Object" + os.sep
    before = set(bpy.data.objects)
    bpy.ops.wm.append(directory=d, files=[{"name": name}], link=False)
    new = [o for o in bpy.data.objects if o not in before]
    got = [o for o in new if o.name.split(".")[0] == name]
    assert len(got) == 1, f"append {name} brought {[o.name for o in new]}"
    o = got[0]
    for x in new:
        if x is not o:
            bpy.data.objects.remove(x, do_unlink=True)
    o.name = as_name
    o.data.name = as_name + "_mesh"
    return o


def bake_world(o):
    """Bake an appended donor's own world transform into its vertices and drop
    its parenting, so every edit below is in ONE space.

    Unlike the previous build's `clear_local_rest` this keeps the TRANSLATION,
    because the orc donors are bone-parented head gear whose world position is
    the thing we want to see; the roster X offset is removed separately and
    explicitly, with the amount printed."""
    bpy.context.view_layer.update()
    mw = o.matrix_world.copy()
    o.parent = None
    for m in list(o.modifiers):
        o.modifiers.remove(m)
    for vg in list(o.vertex_groups):
        o.vertex_groups.remove(vg)
    for v in o.data.vertices:
        v.co = mw @ v.co
    o.matrix_world = Matrix.Identity(4)
    o.data.update()
    return o


def centre_x(o):
    """Drop a donor's ROSTER LAYOUT offset in X and prove it landed.

    `or_bruiser_*` arrive at x ~1.5 -- the orc's place in his own roster row.
    Baking that in and then rescaling about max|x| collapsed the previous
    build's muzzle onto ONE SIDE of the head, which reads as a half-built mesh
    and not as an offset."""
    xs = [v.co.x for v in o.data.vertices]
    dx = (min(xs) + max(xs)) / 2.0
    for v in o.data.vertices:
        v.co.x -= dx
    o.data.update()
    xs = sorted(round(v.co.x, 5) for v in o.data.vertices)
    assert abs(xs[0] + xs[-1]) < 1e-4, f"{o.name} still not symmetric about x=0"
    return dx


def dup_polys(src, poly_indices, name, mat):
    """Duplicate a set of the BODY's polygons into a new object, in the body's
    own object space.  This is the duplicate-and-edit donor for every head part:
    the patch is already curved like a skull and already registered to it."""
    me = bpy.data.meshes.new(name + "_mesh")
    vmap, verts, faces = {}, [], []
    for pi in poly_indices:
        p = src.data.polygons[pi]
        f = []
        for vi in p.vertices:
            if vi not in vmap:
                vmap[vi] = len(verts)
                verts.append(src.data.vertices[vi].co.copy())
            f.append(vmap[vi])
        faces.append(f)
    me.from_pydata([tuple(v) for v in verts], [], faces)
    # A mesh built by `from_pydata` has NO UV LAYER, and `uv_project_by_facing`
    # indexes `uv_layers[0]` -- so the omission surfaces as an IndexError three
    # stages later, nowhere near its cause.  Create it here, once, at birth.
    me.uv_layers.new(name="UVMap")
    me.update()
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    o.data.materials.append(mat)
    return o, {k: v for k, v in vmap.items()}


def skin_to_bone(o, arm, body, bone):
    """Rigid-skin an additive race part to ONE bone at weight 1.0, parented
    exactly like the body.

    Chosen over bone-parenting for every HEAD part on purpose: it keeps the part
    in the BODY's object space, so a brow vertex and a skull vertex are directly
    comparable numbers.  Deformation is identical at weight 1.0 -- the only
    difference is which space the author works in, and one space is what stops
    the class of bug that has cost this pipeline the most time."""
    o.parent = arm
    o.parent_type = 'OBJECT'
    o.matrix_parent_inverse = body.matrix_parent_inverse.copy()
    o.matrix_basis = body.matrix_basis.copy()
    vg = o.vertex_groups.new(name=bone)
    vg.add([v.index for v in o.data.vertices], 1.0, 'REPLACE')
    md = o.modifiers.new("Armature", 'ARMATURE')
    md.object = arm
    md.use_vertex_groups = True


def attach_scaled(o, arm, bone, s):
    """Bone-parent a rigid worn piece at the bone HEAD **carrying the race
    scale**.

    `unit_lib.place_armour` builds a PURE TRANSLATION, so the rig scale cancels
    out and a library piece lands at the correctly-scaled bone head at its own
    1.0 size -- an 1.80 m man's coat on a 2.44 m chest.  The scale is therefore
    put into the world matrix explicitly, here, where it can be measured."""
    bpy.context.view_layer.update()
    head = arm.matrix_world @ arm.data.bones[bone].head_local
    world = Matrix.Translation(head) @ Matrix.Diagonal(Vector((s, s, s)).to_4d())
    L.bone_parent_by_matrix(o, arm, bone, world)
    return head


def import_armour(piece, name):
    return L.import_gear(os.path.join(ARMOR, "human", piece + ".glb"), name, verbose=False)


def solidify(o, thickness):
    """Give a duplicated one-sided patch a closed inner shell.

    A one-sided face mask shows its back faces the moment the camera leaves dead
    centre, and no scalar in this build would say so.  The inner shell is pushed
    INWARD, so it and every rim quad end up buried inside the skull."""
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.solidify(bm, geom=list(bm.faces), thickness=-abs(thickness))
    bm.to_mesh(o.data)
    bm.free()
    o.data.update()
    nb = boundary_edges(o)
    assert nb == 0, f"{o.name} still has {nb} boundary edges after solidify"


def boundary_edges(o):
    bm = bmesh.new()
    bm.from_mesh(o.data)
    n = sum(1 for e in bm.edges if e.is_boundary)
    bm.free()
    return n


def mirror_x(o):
    """Duplicate every face, mirror it in X and FLIP THE WINDING.  Without the
    flip the mirrored half renders inside-out and only a render would say so."""
    bm = bmesh.new()
    bm.from_mesh(o.data)
    ret = bmesh.ops.duplicate(bm, geom=list(bm.verts) + list(bm.edges) + list(bm.faces))
    for g in ret["geom"]:
        if isinstance(g, bmesh.types.BMVert):
            g.co.x = -g.co.x
    bmesh.ops.reverse_faces(
        bm, faces=[g for g in ret["geom"] if isinstance(g, bmesh.types.BMFace)])
    bm.to_mesh(o.data)
    bm.free()
    o.data.update()


def join_into(dst, src):
    """Append `src`'s mesh into `dst`'s, in dst's own space, then delete src."""
    # `matrix_world` is CACHED: clearing a parent does not refresh it, so without
    # this the guard below reads the transform the object had BEFORE it was
    # un-parented and convicts a correct call.
    bpy.context.view_layer.update()
    off = len(dst.data.vertices)
    M = dst.matrix_world.inverted() @ src.matrix_world
    sc = M.to_scale()
    assert max(abs(c - 1.0) for c in sc) < 1e-4, (
        f"join_into({dst.name} <- {src.name}): the composed transform carries a "
        f"scale {tuple(round(c,4) for c in sc)}.  Both meshes must already be in "
        f"the same space; a parented source drags the rig scale in.")
    vs = [tuple(M @ v.co) for v in src.data.vertices]
    faces = [tuple(i + off for i in p.vertices) for p in src.data.polygons]
    bm = bmesh.new()
    bm.from_mesh(dst.data)
    new = [bm.verts.new(v) for v in vs]
    bm.verts.ensure_lookup_table()
    for f in faces:
        try:
            bm.faces.new([bm.verts[i] for i in f])
        except ValueError:
            pass
    bm.to_mesh(dst.data)
    bm.free()
    dst.data.update()
    bpy.data.objects.remove(src, do_unlink=True)


def worst_inside_band(o, body):
    """WHERE the poke-through is, not just how deep.  A depth on its own sends
    you tuning the wrong number; the z band names the body part."""
    dg = bpy.context.evaluated_depsgraph_get()
    bev = body.evaluated_get(dg)
    BW = bev.matrix_world
    BWI = BW.inverted()
    NM = BW.to_3x3().inverted().transposed()
    worst, wz, zs = 0.0, None, []
    for v in o.data.vertices:
        wp = o.matrix_world @ v.co
        ok, loc, nrm, _ = bev.closest_point_on_mesh(BWI @ wp)
        if not ok:
            continue
        d = wp - (BW @ loc)
        if d.length > L.ARMOUR_PROXIMITY_M:
            continue
        s = d.dot((NM @ nrm).normalized())
        if s < 0:
            zs.append(wp.z)
            if s < worst:
                worst, wz = s, wp
    if wz is None:
        return "(nothing inside)"
    return (f"worst inside at world ({wz.x:+.3f},{wz.y:+.3f},{wz.z:.3f}); "
            f"inside verts span z {min(zs):.3f}..{max(zs):.3f}")


# ------------------------------------------------------------------- edits ---

#: THE BEAST FACE, in WORLD metres on the UNSCALED body.  Absolute stations, never
#: a relative scale -- two passes of a `x0.85` halve a form twice with no way to
#: tell from the file, where an absolute table converges.
#:
#: Rows, after TWO horizontal subdivisions of the donor mid-face band:
#:   BROW   the rolled shelf.  Proud of everything, and the top of the undercut.
#:   EYE    pulled BACK behind the brow -- this is the undercut, and at 44 px the
#:          shadow it makes IS the eye.  Nothing else on the figure has one.
#:   MUZZ   the short broad pug, hanging off the LOWER half of the face.
#:   UNDER  the muzzle tucks BACK and DOWN toward the jaw.
#:
#: THE FOURTH ROW IS NOT DECORATION.  Built with three rows, the mask's lowest
#: edge was its most forward point, so the muzzle ended in mid-air with a hard
#: horizontal cut and there was no downward-forward polygon for the nose pad to
#: land on at all -- the nose-cell selector matched nothing, which is how it was
#: caught.  A muzzle has an underside.
#: Half-widths widen downward from the brow to the muzzle (broad and blunt), then
#: draw in again at the jaw tuck.
#:
#: THE HALF-WIDTHS ARE TIED TO THE HEAD'S FRONT FACET (+-0.0614), NOT TO THE HEAD.
#: Built at +-0.079 the mask spanned the whole skull and rendered as a rectangular
#: BOX bolted across the face -- a knight's letterbox visor, which is the one
#: thing this race must not be.  Two things were wrong and they are the same
#: thing: the mask was wider than the painted face it sits on, so it could not be
#: put in register with it, and it buried the eyes.  Held to the front facet's own
#: width the mask IS the face, and the painting projects onto it (see
#: `face_subrect`).
#:
#: TWO SEPARATE FORMS, NOT ONE CONTINUOUS PATCH -- AND THAT IS THE WHOLE FIX.
#:
#: Built as one solidified band from the brow down to the jaw, the mask rendered
#: as a DUCK BILL: a rectangular slab across the face with a Z-bracket profile,
#: three times, through three different y tables.  Flat-shaded per-part diagnostic
#: renders (front / three-quarter / profile) are what finally said why, and the
#: reason is structural rather than numerical: a brow shelf and a muzzle are
#: different masses at different widths with a GAP between them, and joining them
#: into one skin makes a plate no matter what the stations are.
#:
#: So `_muzzle` is now two closed forms in one object:
#:   BROW  a bar across the upper face, proud, with its underside undercut.
#:   MUZZ  a short broad pug wedge below it, narrower, leading everything.
#: Between them the head's own painted eyes are VISIBLE, deep-set under the
#: shelf, which is exactly what the covers show and what the single patch could
#: never do because it covered them.
#:
#: All in WORLD metres on the UNSCALED body.  Absolute stations, never a relative
#: scale -- two passes of a `x0.85` halve a form twice with no way to tell from
#: the file, where an absolute table converges.
#: SHORTENED AND BROADENED 2026-08-24 to Caleb's second verdict, verbatim:
#: *"tegners look alot better, still kinda have a dog face."*  He is right, and
#: it was 3-for-1 wrong -- measured, not argued:
#:
#: MEASURED ON THE SHIPPED 8/24 BLEND (clean-room, body-local, y taken back
#: through the body's 1.13): the joined mask's most-proud vertex sat at
#: y -0.2352 against a head face plane of -0.1317, i.e. **103.5 mm proud = 44.6 %
#: of the head's own 232.2 mm height**.  With the mask on, the head measured
#: 309.7 mm deep against 232.2 mm tall -- a skull a THIRD deeper than it is tall.
#: (The old build printed "58.3 mm" for the same thing: `proj_mm` was computed off
#: the raw table, so it missed the centre lead, the solidify offset AND the /1.13,
#: and it was the number every decision was taken against.)
#:
#: MEASURED ON THE COVERS (`crop_mow_head.png`, the clearest full profile in the
#: set; contour taken off the blue-ground segmentation and the ruler crop):
#:   * head height crown-to-chin 822 px, head depth occiput-to-nose ~821 px --
#:     **the reference skull is as deep as it is tall, ratio 1.00**;
#:   * the forward-most point of the whole face is the NOSE BULB, and it leads
#:     the brow shelf's own front by **24 px = 2.9 % of head height**.  There is
#:     no snout on that painting at all.  The brief said so in words -- *"SHORT
#:     and BROAD, projects roughly half a head-length, no more"* -- and the
#:     measurement is harsher than the words.
#:   * vertical: brow front 0.524 up the head, eye 0.553, nose base 0.352, mouth
#:     0.136.  The mid-face is SHORT; the mass is brow and jaw.
#:
#: So three things change and the third is the one his eye actually named:
#:   1. PROJECTION.  The mask is pinned so the head's total depth with it on is
#:      <= 1.06 x head height (`MASK_PROUD_MM`), against 1.334 shipped.
#:   2. WIDTH.  The pug was 0.88 of the brow bar's half-width -- a form that
#:      NARROWS as it comes forward, which is the definition of a snout.  It is
#:      now 1.02 of it: the muzzle is the BROADEST thing on the face, as a
#:      lipless slash "nearly ear to ear" has to be.
#:   3. HEIGHT.  The muzzle mass spanned z 1.6040..1.6760 = 72 mm of a 232 mm
#:      head.  It now spans 44 mm.  A long muzzle is a dog even at zero
#:      projection.
#:
#: The half-widths still cannot exceed the head's own FRONT FACET (+-0.0614) --
#: that fence is the 8/24 letterbox-visor defect and it is still live, because
#: `face_subrect` puts the painting on the mask by projecting the mask's own x
#: range into the FACE cell.  Broad here means "as wide as the painted face",
#: which is what the covers show, not "wider than the skull".
#: THE THIRD PASS, AND THE ONE THAT ACTUALLY ANSWERS HIM.
#:
#: Shortening the mask and pinning its projection killed the dog and produced a
#: KNIGHT: two pale horizontal slabs with a black slot between them, which is the
#: universal signature of a visor.  Tucking the rim helped and did not fix it,
#: and the head-only render says why in one number -- the mask spanned z
#: 1.638..1.732 at the FULL facet width, so it **covered 70 % of the painted
#: face**.  Everything a face reads by (eyes, nostrils, the lipless slash, the
#: tusk corners, the jaw) was underneath it, and what showed instead was two
#: re-projected slices of the same painting stretched over two slabs.
#:
#: THE ORC IS THE PROOF THAT THIS IS THE WRONG SHAPE.  Measured 8/24:
#: `or_bruiser_body` IS `he_spearman_body`, so the orc has NO head geometry at
#: all -- its whole beast read is 6 tris of tusk plus a painted face, and Caleb
#: signed it.  His brief for this race is *"almost looks like how the orc does
#: but black and not green."*  So the Tegnar's face is PAINT on the head's own
#: facet, and the geometry's job is only to cast the two shadows a painting
#: cannot: a brow shelf over the eyes, and a nose over the mouth.
#:
#: The mask shrinks to those two jobs and stops covering anything:
#:   BROW  a 16 mm shelf ear-to-ear, its top seated AT the helm rim (1.7160), its
#:         undercut lip 8 mm above the painted eye row (z 1.6939, derived from
#:         the sheet's own recorded paste), so the eyes sit in its shadow.
#:   PUG   a NOSE, not a muzzle: 60 mm wide across the painting's own nose band
#:         (cell rows 24..33), leaving the mouth, the tusk corners and the jaw on
#:         the head's own polygons where the painting can be seen.
#: Painted rows covered: 17.0-21.0 and 24.2-33.5 of a 9..42 painting -- 40 %, and
#: none of it is the eye row (23.0) or the mouth row (34.7).
#: FOURTH PASS, AND THE PUG IS GONE.  MEASURED, NOT PREFERRED.
#:
#: Head-only renders of the same blend with the mask on and with it off, both
#: reduced to the face's own patch at 26x33 and again at 11x14 (= a 44 px
#: figure):
#:
#:      bare face   sd 25.84   |grad| y 11.85   x 10.03
#:      with mask   sd 23.63   |grad| y 10.63   x  7.79
#:
#: The mask **costs 22 % of the face's horizontal structure** and 9 % of its
#: value spread.  It is not adding a beast, it is subtracting one: every forward
#: form it puts on the face covers painted anatomy that reads better than the
#: form does, and then re-projects a stretched slice of that same painting onto
#: its own flat front, which at 52 tris is three hard stripes.  That is the
#: visor, and it is why the face went dark and blank the moment the mask was
#: switched on.
#:
#: The race's own stated sibling settles it.  `or_bruiser_body` IS
#: `he_spearman_body` -- measured 8/24, the orc has NO head geometry at all, its
#: whole beast read is 6 tris of tusk plus a painted face, and Caleb signed it.
#: His brief here is *"almost looks like how the orc does but black and not
#: green."*
#:
#: So the painted face carries the ape/ogre skull, the tusks and ears carry the
#: family, the helm carries the 44 px outline, and the geometry keeps exactly ONE
#: job the painting cannot do: the BROW SHELF -- a silhouette event in profile
#: and a cast shadow from the front.  Cut to 12 mm of z so it covers painting
#: rows 17.0-20.0 (forehead, above the eyes) and nothing that reads, and its
#: projection comes down from 30 mm to 14 mm so it is a ridge and not a bar.
#: 32 tris go back to the tier ladder.
BROW_ROWS = [
    #  z        y (forward is -)   half-width
    dict(z=1.7180, y=-0.1520, hx=0.0614),      # top of the shelf, at the helm rim
    dict(z=1.7060, y=-0.1430, hx=0.0605),      # its undercut lip, over the eyes
]
#: KEPT AS THE RECORD OF WHAT WAS TRIED AND MEASURED.  The build no longer cuts
#: it.  Restoring it means restoring the numbers above with it.
MUZZ_ROWS_RETIRED = [
    dict(z=1.6900, y=-0.1420, hx=0.0230),
    dict(z=1.6700, y=-0.1620, hx=0.0300),
    dict(z=1.6520, y=-0.1400, hx=0.0250),
]
#: the centre column runs further forward than the outer one on every row -- a
#: face is a wedge in plan, not a slab.  Halved with the projection: at 23 mm on
#: a mask now only ~34 mm proud, the lead WAS the muzzle.
FACE_CENTRE_LEAD = 0.0120

#: the contract the whole face fix is written against, in mm on the UNSCALED
#: body.  head height 232.2, head depth 206.2, so 1.06 x height leaves
#: 232.2*1.06 - 206.2 = 40.9 mm of headroom; 34 mm is taken, giving a total head
#: depth of 240.2 mm = 1.035 x height against the covers' 1.00.
MASK_PROUD_MM = 14.0
MASK_DEPTH_RATIO_MAX = 1.06


def mask_proud_mm(o, face_plane_y):
    """How far the beast-face mask's most-forward vertex stands in front of the
    head's own face plane, in mm on the unscaled body.

    IN BODY SPACE, WITH y TAKEN BACK THROUGH THE BODY'S 1.13.  The 8/24 build
    reported this straight off the station table and was out by 78 %: the table
    is read before `FACE_CENTRE_LEAD`, before `solidify`, and in units that are
    not metres.  Measure the mesh."""
    return (face_plane_y - min(v.co.y * BODY_YS for v in o.data.vertices)) * 1000.0


def pin_projection(o, face_plane_y, target_mm):
    """Scale the mask's DEPTH about the head's own face plane until its most
    proud vertex lands exactly on the contract.

    Solved rather than tabulated on purpose.  The realised projection is the sum
    of a station, a centre lead and a solidify offset in a space that is not
    metres, and the 8/24 build proves what happens when those are added up by
    hand: the table said 58.3 mm, the mesh said 103.5.  A closed-form pin turns
    the number into something the build DELIVERS instead of something it hopes
    for, and the delivered figure is asserted below.

    x and z are untouched, so the widths and heights the tables state are exactly
    what ships.  This is a vertex edit on a duplicated mesh -- no procedural
    geometry, and no new vertices."""
    got = mask_proud_mm(o, face_plane_y)
    k = target_mm / max(1e-6, got)
    for v in o.data.vertices:
        y = v.co.y * BODY_YS
        v.co.y = (face_plane_y + (y - face_plane_y) * k) / BODY_YS
    o.data.update()
    return got, k, mask_proud_mm(o, face_plane_y)


def face_subrect(cell, isl_x, isl_z, obj_x, obj_z):
    """The sub-rectangle of the FACE cell that a piece sitting IN FRONT OF the
    head occupies, so the painted face lands on it IN REGISTER.

    This is the fix for the letterbox.  The beast-face mask covers the middle of
    the head, so whatever the head's own front polygons would have shown there is
    hidden -- including the painted eyes.  Projecting the mask into the WHOLE face
    cell would squash a full face onto a 112 mm band; projecting it into the band
    the mask actually occupies puts the brow on the brow, the eyes in the eye slot
    and the mouth on the muzzle, at the painting's own scale.

    `cell` is (x0,y0,x1,y1) in PIL top-left pixels; v is flipped because the UV
    projection runs +z upward and PIL rows run downward."""
    x0, y0, x1, y1 = cell
    W, H = x1 - x0, y1 - y0
    u0 = (obj_x[0] - isl_x[0]) / (isl_x[1] - isl_x[0])
    u1 = (obj_x[1] - isl_x[0]) / (isl_x[1] - isl_x[0])
    v0 = (obj_z[0] - isl_z[0]) / (isl_z[1] - isl_z[0])
    v1 = (obj_z[1] - isl_z[0]) / (isl_z[1] - isl_z[0])
    r = [x0 + u0 * W, y0 + (1.0 - v1) * H, x0 + u1 * W, y0 + (1.0 - v0) * H]
    assert x0 - 0.6 <= r[0] < r[2] <= x1 + 0.6 and y0 - 0.6 <= r[1] < r[3] <= y1 + 0.6, (
        f"the mask's sub-rect {tuple(round(c,2) for c in r)} runs outside the FACE "
        f"cell {cell} -- the mask is wider or taller than the head facet it sits "
        f"on, so it cannot be put in register with the painting")
    return [max(x0, r[0]), max(y0, r[1]), min(x1, r[2]), min(y1, r[3])]


#: How much of the centre column's projection the OUTER columns keep.
#:
#: RENDER-ONLY DEFECT, 2026-08-24, second pass.  With the projection pinned and
#: the muzzle shortened the dog was gone -- and the head came back as a KNIGHT IN
#: A GREAT HELM: two pale horizontal slabs across a dark face with a black slot
#: between them.  Every number passed.  The cause is that the mask's whole
#: outline, its rim included, stood 18-30 mm proud of the skull, so it read as a
#: riveted PLATE bolted on rather than as the front of a skull.  On
#: `crop_mow_head.png` the brow, cheek, muzzle and jaw are ONE continuous mass;
#: what separates them is shadow, not a seam.
#:
#: So the outer columns tuck back toward the face plane and only the centre
#: leads.  The mask becomes a swelling of the head instead of a slab in front of
#: it, and the silhouette from three-quarter stops having a rim.
#: (The 8/24 duck-bill lesson is not undone: the brow and the pug are still TWO
#: closed forms with the painted eyes in the gap between them.  What changed is
#: their CROSS-SECTION, not their number.)
RIM_TUCK = 0.22


def drive_rows(o, rows, face_plane_y=None):
    """Drive a duplicated 2-row face patch onto an absolute station table.

    `len(rows) - 2` horizontal subdivisions are cut first, so a 3-station table
    gets its middle row.  Rows are assigned by the vertex's own z FRACTION down
    the patch, never by index.

    `face_plane_y` is the head's own most-forward y IN THE SAME UNITS AS THE
    TABLE (metres on the unscaled body).  Given it, the outer columns are tucked
    back to `RIM_TUCK` of the centre's projection -- see RIM_TUCK."""
    n_cuts = len(rows) - 2
    if n_cuts > 0:
        bm = bmesh.new()
        bm.from_mesh(o.data)
        # CLUSTER the z values, do not count distinct ones: the centre column of
        # this patch sits 3 mm off its own row (v96 at 1.6369 against v77/v97 at
        # 1.6402), so a `set(round(z,4))` reports four rows on a two-row patch
        # and the guard convicts a healthy donor.
        zs = []
        for z in sorted(v.co.z for v in bm.verts):
            if not zs or z - zs[-1] > 0.020:
                zs.append(z)
        assert len(zs) == 2, f"donor band has {len(zs)} z-rows, not 2 -- donor changed"
        bmesh.ops.subdivide_edges(
            bm, edges=[e for e in bm.edges
                       if abs(e.verts[0].co.z - e.verts[1].co.z) > 0.03],
            cuts=n_cuts, use_grid_fill=False)
        bm.to_mesh(o.data)
        bm.free()
        o.data.update()

    zz = sorted(v.co.z for v in o.data.vertices)
    ztop, zbot = zz[-1], zz[0]
    nrow = 1
    for a, b in zip(zz, zz[1:]):
        if b - a > 0.015:
            nrow += 1
    assert nrow == len(rows), f"patch has {nrow} z-rows, wanted {len(rows)}"
    for v in o.data.vertices:
        t = (v.co.z - zbot) / max(1e-9, ztop - zbot)          # 0 = bottom
        i = min(len(rows) - 1, int(round(t * (len(rows) - 1))))
        r = rows[len(rows) - 1 - i]                            # rows are top-down
        centre = abs(v.co.x) < 1e-4
        v.co.x = 0.0 if centre else math.copysign(r["hx"], v.co.x)
        yc = r["y"] - FACE_CENTRE_LEAD                      # the centre column
        if centre:
            y = yc
        elif face_plane_y is None:
            y = r["y"]
        else:
            y = face_plane_y + RIM_TUCK * (yc - face_plane_y)
        v.co.y = y / BODY_YS
        v.co.z = r["z"]
    o.data.update()


#: EAR station, WORLD metres on the unscaled body.  From the covers: pointed,
#: swept back AND up, standing clear of the head OUTLINE near its widest point --
#: never two round bumps on top, which is what the previous build shipped and
#: which is a bear.  The helm's cheek crescents cover their bases at t2.
#: SEATED BELOW THE HELM RIM (z 1.7160).  At z 1.728 the pair sat INSIDE the
#: skullcap and rendered as two green hairlines in the diagnostic -- 12 tris that
#: nothing could see from any angle.  The brief does say the helm's cheek lobes
#: cover them at t2, but "covered" and "buried" are different things: they now
#: emerge below and behind the rim, where they break the head's outline at the
#: side, and the t1 tier that has no helm inherits the same part.
EAR = dict(x=0.0800, y=0.0250, z=1.6790, len=0.0530, w=0.0155, sweep=0.0300)


def edit_ears(o):
    """Two swept pointed ears, built from the ORC'S OWN TUSK spike.

    The tusk is already a small swept triangular blade with 4 verts and 3 faces;
    an ear at PSX budget is the same object at a different station.  Using the
    orc's part rather than inventing one is what keeps the two races in the same
    family, which is the thing Caleb asked for."""
    lo, hi = bbox(o)
    ctr, ext = (lo + hi) * 0.5, (hi - lo)
    for v in o.data.vertices:
        f = Vector(((v.co.x - ctr.x) / (ext.x or 1),
                    (v.co.y - ctr.y) / (ext.y or 1),
                    (v.co.z - ctr.z) / (ext.z or 1)))
        # donor spike axis is +Z; an ear's axis is BACK and UP
        v.co = Vector((EAR["x"] + f.x * EAR["w"],
                       (EAR["y"] + f.y * EAR["w"] + f.z * EAR["sweep"]) / BODY_YS,
                       EAR["z"] + f.z * EAR["len"]))
    o.data.update()
    mirror_x(o)


def edit_tusks(o, x, y):
    """Re-seat the orc's SIGNED tusks on the Tegnar jaw.

    `x` and `y` are MEASURED OFF THE FINISHED MASK by the caller and are not
    literals any more.  They were, and on 2026-08-24 the face fix moved the mask
    back by 69 mm while the tusk table stayed where it was: the pair ended up
    31 mm in front of the whole face, hanging in mid-air, and every existing
    assert still passed because all of them test the tusks against the MOUTH LINE
    and the HELM, neither of which moved.  A station quoted against a form that
    can move has to be derived from that form.

    Not redesigned.  Caleb approved this tusk register on 8/18 and his standing
    note is *"the tusks don't look like they are coming out of the mouth"* -- so
    the emergence point is measured against the painted mouth line, below, and
    the shape is left exactly as he accepted it."""
    lo, hi = bbox(o)
    ctr, ext = (lo + hi) * 0.5, (hi - lo)
    #: WORLD metres, unscaled body.  Emergence at the CORNERS of the lower jaw,
    #: curving up, thin pale hooks -- restrained, never comedy horns.
    #: At x 0.0405 / y -0.1420 the pair sat INSIDE the mask (whose muzzle row is
    #: 54 mm half-width at y -0.196) and were invisible -- a tusk buried behind
    #: the lip is the exact complaint Caleb made on 8/18.  They now emerge at the
    #: mouth CORNERS, just outboard of the mask's own silhouette, and curve up
    #: past the painted mouth line at z 1.6461.
    T = dict(x=x, y=y, z=1.6180, w=0.0260, d=0.0260, h=0.0520)
    for v in o.data.vertices:
        f = Vector(((v.co.x - ctr.x) / (ext.x or 1),
                    (v.co.y - ctr.y) / (ext.y or 1),
                    (v.co.z - ctr.z) / (ext.z or 1)))
        v.co = Vector((math.copysign(T["x"], v.co.x - ctr.x) + f.x * T["w"] * 0.5,
                       (T["y"] + f.y * T["d"]) / BODY_YS,
                       T["z"] + (f.z + 0.5) * T["h"]))
    o.data.update()
    return T


#: THE TEGNAR HELM, WORLD metres on the unscaled body.  Caleb's own approved
#: kettle-hat ratios: the rim seats AT THE BROW and the crown stands clear.
#: Never below the brow -- that is the defect his eye caught twice.
#: THE RIM IS NOT AT THE HUMAN'S 47 %.  That figure is Caleb's kettle-hat ratio
#: and it is correct for the human's own face atlas; on THIS face it sits at
#: z 1.6768, which is 21 mm BELOW the painted eyes (derived at z ~1.698) and
#: below the brow shelf, so the helm swallowed both.  The brief's own words are
#: the resolution: *"the helm rim sits DIRECTLY ON THE BROW; there is no forehead
#: to show."*  So the rim is seated at the brow shelf's own top -- 64 % up the
#: head -- and the clearance is measured against the painted eye line, not
#: inherited as a percentage from a different face.
HELM = dict(
    rim_z=1.7160,                                    # ON the brow shelf (64 %)
    crown_z=HEAD_Z1 + 0.0220,                        # +22 mm -> +29.8 mm shipped
    stand_off=0.0115,                                # off the cranium, all round
    lift=0.0170,
    y0=-0.1330, y1=+0.0870,
    comb_n=5, comb_h=0.0890, comb_rake=20.0,
    boss_out=0.0068, boss_z=1.7420,
)


def edit_helm_shell(o, head_ctr):
    """A close skullcap hugging the cranium from brow to nape.

    THE ORC'S `crude_cap` WAS THE FIRST DONOR AND IT CANNOT WORK.  The orc's rest
    pose has an 18-degree hunch BAKED IN (`armature_apply`, config 4), and the cap
    is bone-parented to that hunched Head -- so `bake_world` produces a cap that
    is not merely offset but ROTATED.  Re-seated by normalising its own bbox it
    laid across the skull diagonally, a flat plate over the back of the head with
    daylight at the brow, and no amount of station-tuning fixes a rotation that
    the normaliser cannot see.  The per-part flat-shaded diagnostic render is what
    named it; every scalar the build printed said the cap was 106 mm tall and
    seated at the brow, which was true and useless.

    So the shell is duplicated from the HEAD'S OWN CROWN POLYGONS -- the same
    donor as the face mask, and the same argument: it is already the shape of the
    thing it has to fit.  It is then inflated off the skull and lifted, which is
    what a helmet is.  The orc still supplies the tusks and the comb blades."""
    lo, hi = bbox(o)
    n = 0
    for v in o.data.vertices:
        # inflate about the head's own vertical axis, so the cap stands off the
        # cranium by a constant margin instead of being scaled about the origin
        dx, dy = v.co.x - head_ctr[0], v.co.y - head_ctr[1]
        r = math.hypot(dx, dy * BODY_YS)
        k = 1.0 + (HELM["stand_off"] / r if r > 1e-4 else 0.0)
        v.co.x = head_ctr[0] + dx * k
        v.co.y = head_ctr[1] + dy * k
        v.co.z += HELM["lift"]
        # and pin the RIM: anything that would fall below the brow is brought up
        # to it.  Caleb's eye has caught a helm below the brow twice.
        if v.co.z < HELM["rim_z"]:
            v.co.z = HELM["rim_z"]
    # EAR BOSS -- a raised disc over each ear.  Bought as a DISPLACEMENT of the
    # shell's own side polygons, so it costs zero tris; at 44 px a 7 mm boss is a
    # value break, never a silhouette event, and paying tris for it would be
    # paying for something the instrument cannot see.
    hx1 = max(abs(v.co.x) for v in o.data.vertices) or 1.0
    for v in o.data.vertices:
        if abs(v.co.x) > 0.74 * hx1 and abs(v.co.z - HELM["boss_z"]) < 0.030:
            v.co.x *= 1.0 + HELM["boss_out"] / max(1e-6, abs(v.co.x))
            n += 1
    o.data.update()
    return n


def make_comb(tusk_src, mat):
    """Five short triangular blades rising from the top centreline, tallest at
    the front, each swept back ~20 deg.

    THE 44-PX SIGNATURE.  Read off `crop_uf_head.png` and confirmed on
    `crop_mow_head.png` and `crop_nsr_head.png` -- it is the same helmet on all
    eight covers.  At 44 px this is a JAGGED TOP EDGE, and nothing else on the
    board has one; the orc's cap is smooth and the goblin's is a lens.

    Each blade is a duplicate of the ORC'S TUSK (4 v / 3 t)."""
    out = None
    n = HELM["comb_n"]
    for i in range(n):
        f = i / (n - 1.0)                              # 0 = front, 1 = back
        o = tusk_src.copy()
        o.data = tusk_src.data.copy()
        o.name = "tg_comb_%d" % i
        bpy.context.scene.collection.objects.link(o)
        # STRIP THE COPY'S PARENTING FIRST.  `tusk_src` has already been
        # rigid-skinned, so a plain `.copy()` inherits the armature parent and its
        # `matrix_world` carries the rig's 1.3547 -- and `join_into` composes
        # matrices, so the comb landed 755 mm above the skull and the helm's
        # measured crown read +1022 mm clear.  Every vertex is already in
        # body-local space; the object transform must be identity to say so.
        o.parent = None
        o.matrix_parent_inverse = Matrix.Identity(4)
        o.matrix_basis = Matrix.Identity(4)
        for m in list(o.modifiers):
            o.modifiers.remove(m)
        lo, hi = bbox(o)
        ctr, ext = (lo + hi) * 0.5, (hi - lo)
        h = HELM["comb_h"] * (1.0 - 0.42 * f)          # tallest at the front
        # keep the row over the DOME'S OWN narrow crown.  Spread from 0.16 to
        # 0.78 of the shell's y span, the fore and aft blades hung off the ends
        # of the taper and floated clear of the cap with daylight under them.
        y = HELM["y0"] + (0.30 + f * 0.44) * (HELM["y1"] - HELM["y0"])
        # and SEAT them: a blade whose base sits exactly on the crown line is
        # tangent to a curved surface and detaches everywhere except one point.
        base_z = HELM["crown_z"] - 0.026
        rake = math.radians(HELM["comb_rake"])
        for v in o.data.vertices:
            g = Vector(((v.co.x - ctr.x) / (ext.x or 1),
                        (v.co.y - ctr.y) / (ext.y or 1),
                        (v.co.z - ctr.z) / (ext.z or 1)))
            zz = (g.z + 0.5) * h
            # blade section.  At 0.0125 x 0.0110 the five blades rendered as
            # BRISTLES -- hairs on the crown, not the jagged plate comb the covers
            # show.  A blade needs a section you can see edge-on at 44 px.
            # WIDENED AGAIN 2026-08-24.  At 0.0265 of fore-aft section the five
            # blades still rendered as NEEDLES in the head-only profile shot --
            # the donor tusk tapers to a point, so a narrow section is a hair no
            # matter how tall it is, and the jagged top edge is this race's whole
            # 44 px identity (brief 5.2 / separation table row 4).  0.0430 gives
            # a squat triangular blade whose taper still reads.
            v.co = Vector((g.x * 0.0340,
                           (y + g.y * 0.0430 + zz * math.tan(rake)) / BODY_YS,
                           base_z + zz))
        o.data.update()
        o.data.materials.clear()
        o.data.materials.append(mat)
        if out is None:
            out = o
        else:
            join_into(out, o)
    return out


#: CHEEK CRESCENT stations, WORLD metres on the unscaled body.  Root at the
#: helm's lower edge beside the eye, tip level with the cheekbone.  The head is
#: only 24 mm proud at its widest (x +-0.0774, y -0.0235), so the lobe must come
#: INWARD as it comes forward or it hangs in mid-air.
#: THE FIRST TWO VERSIONS BOTH RENDERED AS A SPIKE off the jaw -- a long thin
#: blade, because two rim quads stretched between a near and a far station give a
#: sliver.  A cheek lobe is SHORT: it hugs the side of the face, reaches about
#: 40 mm forward, and stops.  At 44 px it is a value break beside the face, not a
#: silhouette event, so length buys nothing and costs the read.
CRESCENT = dict(x0=0.0760, y0=-0.0290, z0=1.6820,
                x1=0.0700, y1=-0.0700, z1=1.6690)


def make_crescents(shell, mat):
    """CHEEK CRESCENTS -- a pair of curved lobes sweeping FORWARD from the helm's
    lower edge along the cheek, tips level with the cheekbone, framing the face
    like parentheses.

    Four tris each, and the second most distinctive element on the whole race
    (`crop_mow_head.png` reads them most clearly).  Built by duplicating the
    shell's own lowest-rim polygons, so it is a duplicate-and-edit of the piece
    it grows out of."""
    lo, hi = bbox(shell)
    # the two RIGHT-HAND polygons nearest the rim and furthest outboard -- the
    # lobe grows out of the piece it hangs from.  Ranked, not thresholded: a
    # fixed z window returned ONE polygon on the domed shell and the pair came
    # out with 4 tris instead of 8.
    cand = [(sum(shell.data.vertices[v].co.z for v in p.vertices) / len(p.vertices),
             sum(shell.data.vertices[v].co.x for v in p.vertices) / len(p.vertices),
             p.index) for p in shell.data.polygons]
    cand = [c for c in cand if c[1] > 0.02]
    assert len(cand) >= 2, "no right-hand rim polygons found on the helm shell"
    rim = [c[2] for c in sorted(cand)[:2]]
    me = bpy.data.meshes.new("tg_crescent_mesh")
    vmap, verts, faces = {}, [], []
    for pi in rim:
        f = []
        for vi in shell.data.polygons[pi].vertices:
            if vi not in vmap:
                vmap[vi] = len(verts)
                verts.append(shell.data.vertices[vi].co.copy())
            f.append(vmap[vi])
        faces.append(f)
    me.from_pydata([tuple(v) for v in verts], [], faces)
    me.uv_layers.new(name="UVMap")
    me.update()
    o = bpy.data.objects.new("tg_crescents", me)
    bpy.context.scene.collection.objects.link(o)
    o.data.materials.append(mat)
    # Sweep the lobe forward and slightly down ALONG THE CHEEK, from the helm's
    # lower edge to a tip level with the cheekbone.
    #
    # THE FIRST VERSION FLEW IT.  It swept the tip to y -0.188 -- as proud as the
    # muzzle itself -- while holding x at 0.077.  The skull at that half-width
    # only reaches y -0.024, so the lobe stood 70 mm off the face in mid-air, and
    # its lowest point landed 3.8 mm above the painted mouth line.  A cheek lobe
    # follows the cheek: forward AND inward, stopping at the cheekbone.
    lo2, hi2 = bbox(o)
    dy = (hi2.y - lo2.y) or 1.0
    for v in o.data.vertices:
        f = (hi2.y - v.co.y) / dy                      # 1 at the forward end
        v.co.x = CRESCENT["x0"] + f * (CRESCENT["x1"] - CRESCENT["x0"])
        v.co.y = (CRESCENT["y0"] + f * (CRESCENT["y1"] - CRESCENT["y0"])) / BODY_YS
        v.co.z = CRESCENT["z0"] + f * (CRESCENT["z1"] - CRESCENT["z0"])
    o.data.update()
    mirror_x(o)
    return o


def edit_yoke(o):
    """The shoulder YOKE: the trapezius wedge and the deltoid cap, in 21 tris,
    on an ADDITIVE mesh -- so the 263/262/958/34 body invariant never bends.

    Read off `crop_ffi_guard.png`: on a Frazetta figure the trapezius rises so
    high that the head-to-shoulder transition has NO NOTCH -- the neck reads as a
    wedge, not a cylinder.  That is the single most legible "ripped" signal at
    44 px, because it is a silhouette event between two elements the eye is
    already tracking.  The yoke's upper edge sits on the trap line and its outer
    edge overhangs the deltoid ball.

    The T-POSE is why this cannot simply be draped: the upper arms run
    horizontally out of the shoulder, so anything falling DOWN over the shoulder
    line lands inside solid deltoid.  The previous mantle put 41 of 59 verts
    inside the body, worst 77.9 mm.  The yoke therefore buys its bulk OUTWARD and
    UPWARD and stops above the arm; the fit is measured, not assumed.

    THE FIRST VERSION READ AS A BAT-WING COLLAR.  At x*1.36 it spanned +-431 mm
    on a figure whose shoulders are +-300, so the outboard corners stood 130 mm
    clear of the body as hard angular points -- exactly the PAULDRON read that
    research 4.3 bans this race from having, and exactly the failure the previous
    mantle's own comment describes ("at full size it looked like fur; at RTS
    distance the silhouette is all there is, and a straight outboard edge is a
    plate").  It is now sized to the shoulder it caps and its corners are rounded
    DOWN AND IN, so the outline is a soft cap rather than a wing.
    """
    lo, hi = bbox(o)
    z0, dz = lo.z, (hi.z - lo.z) or 1.0
    hx0 = max(abs(lo.x), abs(hi.x)) or 1.0
    for v in o.data.vertices:
        f = (v.co.z - z0) / dz
        # FLATTEN THE DONOR'S OWN JAGGED HEM.  `t3_coif` is a collar whose lower
        # edge zigzags over a 90 mm z span; a linear remap carries that zigzag
        # straight through and the yoke renders as a three-pointed DRACULA COLLAR
        # -- which is what three successive renders showed, and what a "front cap"
        # pass failed to fix because the tall verts are not all in front.
        # Compressing f about its midpoint keeps the vertex ORDER (so no face goes
        # degenerate) while taking 66 % of the jag out.  The yoke's hem is then
        # nearly a straight line, which is the "hard banded box" the race wants.
        f = 0.5 + (f - 0.5) * 0.34
        v.co.x *= 1.06
        v.co.y *= 1.10
        # the TRAP WEDGE: the inboard half climbs the neck, so head-to-shoulder
        # has no notch; the outboard half stays low and caps the deltoid.
        #
        # THE LIFT IS REAR-ONLY, and that is anatomy rather than tuning.  Applied
        # all the way round it drove four verts 14.4 mm INTO the body at world
        # (+0.010, -0.152, 2.197) -- the front centre, i.e. under the chin, which
        # is the throat and not the trapezius.  The trapezius is behind and beside
        # the neck; the front of a yoke sits low on the collarbone.
        inb = 1.0 - min(1.0, abs(v.co.x) / (1.06 * hx0))
        rear = min(1.0, max(0.0, (v.co.y + 0.020) / 0.080))
        v.co.z = -0.050 + f * 0.190 + inb * rear * 0.076
        # the rear collar rides the nape, which the lift then pushes INTO -- 1.9 mm
        # at world (-0.001, +0.095, 2.244).  Give it back in y, where a collar has
        # somewhere to go, rather than by dropping the trap wedge that is the
        # whole point of the piece.
        if v.co.y > 0.040:
            v.co.y *= 1.17
    # ROUND THE OUTBOARD CORNERS.  Anything past 70 % of the half-span comes down
    # and in, so the yoke's edge curves away instead of ending in a point.
    lo3, hi3 = bbox(o)
    hx3 = max(abs(lo3.x), abs(hi3.x)) or 1.0
    ncorner = 0
    for v in o.data.vertices:
        r = abs(v.co.x) / hx3
        if r > 0.70:
            k = (r - 0.70) / 0.30
            # y and z only.  Pulling the corner IN in x drove it 17.9 mm into the
            # deltoid at world (+0.283, +0.031, 1.993) -- in a T-pose the arm is
            # exactly where "in and down" goes, so the rounding is bought in depth
            # and a shallow drop instead.
            v.co.z -= 0.004 * k
            v.co.y *= 1.0 - 0.26 * k
            ncorner += 1
    # THE RAGGED FUR FRINGE IS NOW PAINT, NOT GEOMETRY, AND THAT IS THE THIRD TIME
    # THIS HEM HAS BEEN WRONG.  The donor's lowest ring has five vertices; drop
    # them by alternating amounts and you do not get fur, you get a row of hard
    # triangular TEETH -- a Dracula collar.  It is visible in every render as a
    # spike hanging off the front of the neck, and it is the same defect the old
    # mantle's own comment describes ("scattering x as well turned the hem into
    # long sharp triangles that read as spikes").  Shallower did not fix it: at
    # this vertex count the fringe is a sawtooth at any depth.
    # The YOKE cell is cut from a shaggy dire-wolf pelt whose painted lower edge
    # is genuinely ragged, so the fringe is delivered where it costs nothing and
    # cannot make a silhouette defect.
    #
    # AND CAP THE FRONT.  The `t3_coif` donor is a COLLAR: its tall geometry is
    # around the throat, and remapping z uniformly stood that collar up under the
    # chin.  A yoke's front sits low on the collarbone.
    lo, hi = bbox(o)
    cap = lo.z + 0.55 * (hi.z - lo.z)
    n = 0
    for v in o.data.vertices:
        if v.co.y < 0.0 and v.co.z > cap:
            v.co.z = cap
            n += 1
    o.data.update()
    return n, ncorner


#: CLOAK stations, in the piece's own Spine2-anchored space (metres on the
#: UNSCALED body; the bone head sits at world z 1.848 on the shipped figure, so
#: local z 0 is the upper chest).  Multiply by 1.3547 and add the bone head for
#: shipped world metres.
#:   top  = gathered at the LEFT shoulder, narrow, wrapping from just in front of
#:          the shoulder round to behind it
#:   hem  = wide, well outboard, and behind the flank -- below the knee
#: y is measured with the SIGN CONVENTION forward = negative.  The first table
#: put the whole cloak at y +0.066..+0.209 -- entirely behind the man, so from
#: the front (the view the roster is judged in) it was invisible and the "falls
#: from one shoulder" claim could not be seen at all.  It now starts just in
#: front of the shoulder and sweeps round behind the flank.
CLOAK = dict(top_x=-0.175, top_w=0.092, top_y=-0.150, top_z=+0.150,
             hem_x=-0.252, hem_w=0.170, hem_y=+0.035, hem_z=-0.860,
             depth=0.085)


def edit_cloak(o):
    """The DEEP OXBLOOD CLOAK, falling from ONE SHOULDER only, over the flank, to
    below the knee.

    *This is the single element that carries a near-black figure.*  On
    `crop_tss_riders_R.png` three near-black riders are legible at field scale
    for exactly two reasons: one deep red cloth falling from the shoulder, and a
    hard helm outline.  `crop_dd.png` is the control -- at thumbnail size all
    that survives of the Death Dealer is the helm silhouette, the weapon and two
    red points.

    One shoulder, not two: a symmetric cape reads as a rectangle and the orc has
    nothing like an asymmetric soft mass on one side."""
    lo, hi = bbox(o)
    z0, dz = lo.z, (hi.z - lo.z) or 1.0
    keep = []
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bm.faces.ensure_lookup_table()
    # ONE SHOULDER: drop the faces whose centroid sits on the wearer's right
    drop = [f for f in bm.faces
            if sum(v.co.x for v in f.verts) / len(f.verts) > 0.055]
    bmesh.ops.delete(bm, geom=drop, context='FACES')
    bm.to_mesh(o.data)
    bm.free()
    o.data.update()
    lo, hi = bbox(o)
    z0, dz = lo.z, (hi.z - lo.z) or 1.0
    hx0 = max(abs(lo.x), abs(hi.x)) or 1.0
    hy0 = max(abs(lo.y), abs(hi.y)) or 1.0
    # Anchored to Spine2 (bone head at world z 1.848 on the shipped figure), so
    # local z 0 IS the upper chest and everything below is negative.
    #
    # THE FIRST VERSION READ AS A FLAG.  It kept the donor's own plan shape and
    # only remapped z, which produced a flat 656 mm rectangle hanging off the hip
    # with its top hidden behind the body -- so from the front the cloak was a red
    # panel at knee height and the "falls from one shoulder" claim was invisible.
    # Both ends are now placed explicitly: a narrow gathering AT the shoulder and
    # a wide flare at the hem, wrapping from the front of the shoulder round to
    # behind the flank.
    for v in o.data.vertices:
        f = (v.co.z - z0) / dz                       # 0 = hem, 1 = shoulder
        nx, ny = v.co.x / hx0, v.co.y / hy0
        v.co.x = (CLOAK["hem_x"] + f * (CLOAK["top_x"] - CLOAK["hem_x"])
                  + nx * (CLOAK["hem_w"] + f * (CLOAK["top_w"] - CLOAK["hem_w"])))
        # NO /BODY_YS HERE.  This piece is BONE-parented through `attach_scaled`,
        # whose world matrix is a translation and a uniform 1.3547 -- it never
        # sees the body object's 1.13 y scale.  Dividing by it (copied from the
        # head parts, which ARE in body space) shrank every y station by 11 % and
        # left the cloak behind the man when it had been aimed at his flank.
        v.co.y = (CLOAK["hem_y"] + f * (CLOAK["top_y"] - CLOAK["hem_y"])
                  + ny * CLOAK["depth"])
        v.co.z = CLOAK["hem_z"] + f * (CLOAK["top_z"] - CLOAK["hem_z"])
    o.data.update()
    return len(drop)


def edit_apron(o):
    """A wrapped hide APRON, straight-hemmed, bone-white.  NOT a fur kilt.

    THE FIRST VERSION READ AS A BOX.  At x*1.20 and 434 mm tall it spanned
    +-337 mm on +-240 mm hips and ran from mid-thigh to above the waist -- a pale
    rectangular slab with hard corners, the brightest thing on the figure and the
    wrong shape.  An apron is a NARROW panel that hangs at the front and stops
    above the knee."""
    lo, hi = bbox(o)
    z0, dz = lo.z, (hi.z - lo.z) or 1.0
    hx0 = max(abs(lo.x), abs(hi.x)) or 1.0
    for v in o.data.vertices:
        f = (v.co.z - z0) / dz
        # narrow it, and narrow it MORE at the hem so the outline is a tapering
        # panel rather than a slab
        # the TOP must stay wider than the hip it hangs from: tapering it to
        # 0.84 put 8 verts 11.2 mm inside the body at the waist.
        v.co.x *= 0.96 * (0.82 + 0.18 * f)
        v.co.y *= 1.02
        v.co.z = -0.268 + f * 0.226
    o.data.update()


def edit_belt(o):
    """The broad tribute belt, sitting OVER the apron rather than inside it.

    THE FIRST VERSION WAS 243 mm TALL on the shipped figure -- a grey box round
    the hips, not a belt.  A belt is a band; this one is 105 mm shipped, which is
    a hand's width on an eight-foot man."""
    lo, hi = bbox(o)
    cz = (lo.z + hi.z) * 0.5
    for v in o.data.vertices:
        v.co.x *= 1.10
        v.co.y *= 1.10
        v.co.z = (v.co.z - cz) * 0.48 - 0.016
    o.data.update()


# -------------------------------------------------------------------- main ---

def main(apply):
    atlas = json.load(open(ATLAS))
    print(f"=== BUILD {U}  (t2 Umen Rider)  BLACK BEAST-MAN REWORK  "
          f"armature_scale {SCALE}")

    bpy.ops.wm.open_mainfile(filepath=HUMAN)
    src_body = bpy.data.objects["he_spearman_body"]
    src_arm = bpy.data.objects["PSXRig_spearman"]
    fp0, v0, uv0 = L.fingerprint(src_body), L.vhash(src_body), L.uvhash(src_body)
    print(f"  donor he_spearman_body  fingerprint {fp0}  vhash {v0}  uvhash {uv0}")
    assert fp0 == L.FINGERPRINT

    for n in [U + "_body", RIG] + [U + p for p in PARTS] + [U + "_mantle",
                                                            U + "_lamellar"]:
        purge(n)

    body, arm = L.duplicate_unit(src_body, src_arm, U + "_body", RIG, x_offset=0.0)
    arm.scale = (SCALE, SCALE, SCALE)
    bpy.context.view_layer.update()

    # ---- the rest pose must be VIRGIN: this is the gate on grip rung 1 -------
    dmax = 0.0
    for b1, b2 in zip(arm.data.bones, src_arm.data.bones):
        assert b1.name == b2.name
        for r in range(4):
            for c in range(4):
                dmax = max(dmax, abs(b1.matrix_local[r][c] - b2.matrix_local[r][c]))
    print(f"  REST BONES vs the human: {len(arm.data.bones)} names match, "
          f"max matrix delta {dmax:.9f}  -> grip rung 1 "
          f"{'AVAILABLE' if dmax == 0 else 'LOST'}")
    assert dmax == 0.0, "rest bit-identity lost -- that is the horde's 73 mm choppa"

    lo, hi = bbox(body, world=True)
    print(f"  stature {hi.z:.4f} m   (human 1.7999 x {SCALE} = {1.7999*SCALE:.4f}; "
          f"8 ft = {TEGNAR_H})")
    assert abs(hi.z - TEGNAR_H) < 0.004, f"stature {hi.z:.4f} != {TEGNAR_H}"

    # ---- the head, re-measured.  Every station in this file is quoted against
    # these numbers, so if the donor ever moves the build stops rather than
    # silently flying the brow shelf somewhere plausible.
    # BODY-LOCAL, with y taken back through the body's own 1.13 scale.  NOT
    # `matrix_world`: that carries the rig's 1.3547, and every additive head part
    # below is rigid-skinned in BODY space, so a station quoted in world metres
    # would be 1.3547x wrong and would still look plausible.
    hpolys = L.select_polys(body, groups=["Head"])
    hv = {vi for pi in hpolys for vi in body.data.polygons[pi].vertices}
    hco = [Vector((v.co.x, v.co.y * BODY_YS, v.co.z))
           for v in (body.data.vertices[i] for i in hv)]
    hz0, hz1 = min(c.z for c in hco), max(c.z for c in hco)
    hhx = max(abs(c.x) for c in hco)
    hyf = min(c.y for c in hco)
    hyb = max(c.y for c in hco)
    print(f"  HEAD measured: z {hz0:.4f}..{hz1:.4f} ({(hz1-hz0)*1000:.1f} mm), "
          f"half-width {hhx:.4f}, face plane y {hyf:.4f}, occiput y {hyb:.4f}, "
          f"depth {(hyb-hyf)*1000:.1f} mm")
    for got, want, nm in ((hz0, HEAD_Z0, "HEAD_Z0"), (hz1, HEAD_Z1, "HEAD_Z1"),
                          (hhx, HEAD_HX, "HEAD_HX"), (hyf, HEAD_YF, "HEAD_YF")):
        assert abs(got - want) < 5e-4, f"{nm}: measured {got:.4f} vs table {want:.4f}"

    # ---- material + UV wrap onto the Tegnar atlas ---------------------------
    mat, img = L.make_material(MAT, SHEET)
    body.data.materials.clear()
    body.data.materials.append(mat)
    size = tuple(img.size)
    print(f"  material {mat.name} on {img.name} {size}")

    # THE FACE CELL'S ASPECT MUST MATCH THE HEAD ISLAND'S OWN, measured here.
    # A square face painting dropped into a wide cell is squeezed on the model
    # and reads as a mask -- the defect that got a face rejected on 8/18.
    fp_polys = L.select_polys(body, groups=["Head"], facing=["y-"])
    fx = [body.data.vertices[v].co.x for pi in fp_polys
          for v in body.data.polygons[pi].vertices]
    fz = [body.data.vertices[v].co.z for pi in fp_polys
          for v in body.data.polygons[pi].vertices]
    isl = (max(fx) - min(fx)) / (max(fz) - min(fz))
    fc = atlas["cells"]["FACE"]
    cell_asp = (fc[2] - fc[0]) / (fc[3] - fc[1])
    print(f"  FACE island aspect {isl:.4f} (du {max(fx)-min(fx):.4f} / dv "
          f"{max(fz)-min(fz):.4f})  vs FACE cell {fc[2]-fc[0]}x{fc[3]-fc[1]} = "
          f"{cell_asp:.4f}   squeeze {cell_asp/isl:.3f}x")
    assert abs(cell_asp - isl) < 0.04, (
        f"the FACE cell would squeeze the painting by {cell_asp/isl:.2f}x -- "
        f"re-cut the cell in build_tegnar_sheet.py, do not ship a mask")

    # THE PAINTED EYE AND MOUTH ROWS, DERIVED FROM WHERE THE PAINT LANDED.
    # `build_tegnar_sheet.py` records the rows it pasted the face into; both
    # numbers are read from that record and not from a literal, because they gate
    # the brow shelf, the helm rim, the cheek crescents and the tusks -- and on
    # 8/24 all four were quoted against a 0.16/0.62 pair copied by hand into a
    # second file.
    _fc = atlas["cells"]["FACE"]
    _fh = _fc[3] - _fc[1]
    _pt, _pb = atlas["face_paint_rows"]
    EYE_Z = min(fz) + (1.0 - (_pt + 0.41 * (_pb - _pt)) / _fh) * (max(fz) - min(fz))
    MOUTH_Z = min(fz) + (1.0 - (_pt + 0.78 * (_pb - _pt)) / _fh) * (max(fz) - min(fz))
    print(f"  PAINTED LANDMARKS from the sheet's recorded paste (rows {_pt}..{_pb} "
          f"of {_fh}): eye row -> z {EYE_Z:.4f}, mouth row -> z {MOUTH_Z:.4f}")

    ISLANDS = [
        {"name": "torso", "groups": ["Spine", "Spine1", "Spine2"], "cell": "HIDE",
         "symmetric_u": True},
        {"name": "hips", "groups": ["Hips"], "cell": "HIDE_BACK", "symmetric_u": True},
        {"name": "neck", "groups": ["Neck"], "cell": "HIDE_DK"},
        # THE HEAD IS TWO ISLANDS NOW, AND THAT FIXES A REGISTER BUG AS WELL AS
        # A LOOK.  The 8/24 spec sent the WHOLE head into the FACE cell, so
        # `uv_project_by_facing` normalised over the head's own bbox -- x +-0.0811
        # -- while `face_subrect` computed the beast mask's sub-rect against the
        # FRONT FACET's +-0.0614.  The painting on the head and the painting on
        # the mask were therefore out of register by 24 % of the cell width, and
        # the back of the skull wore a smeared copy of a face.  Split by POLYGON
        # NORMAL into two DISJOINT sets (the poly-claim assert below is what makes
        # "disjoint" a fact rather than an intention) and both go away.
        {"name": "head_front", "groups": ["Head"], "facing": ["y-"], "cell": "FACE",
         "symmetric_u": True},
        {"name": "cranium", "groups": ["Head"],
         "facing": ["y+", "x+", "x-", "z+", "z-"], "cell": "SKULL",
         "symmetric_u": True},
        {"name": "uparm_r", "groups": ["RightArm"], "cell": "HIDE_ARM",
         "axes": ["z", "x"], "flip_v": True},
        {"name": "uparm_l", "groups": ["LeftArm"], "cell": "HIDE_ARM", "axes": ["z", "x"]},
        {"name": "forearm_r", "groups": ["RightForeArm"], "cell": "HIDE_ARM",
         "axes": ["z", "x"], "flip_v": True},
        {"name": "forearm_l", "groups": ["LeftForeArm"], "cell": "HIDE_ARM",
         "axes": ["z", "x"]},
        {"name": "hands", "groups": ["LeftHand*", "RightHand*"], "cell": "HAND"},
        {"name": "thigh_r", "groups": ["RightUpLeg"], "cell": "HIDE_LEG"},
        {"name": "thigh_l", "groups": ["LeftUpLeg"], "cell": "HIDE_LEG"},
        {"name": "shin_r", "groups": ["RightLeg"], "cell": "HIDE_LEG"},
        {"name": "shin_l", "groups": ["LeftLeg"], "cell": "HIDE_LEG"},
        {"name": "feet", "groups": ["LeftFoot", "RightFoot", "LeftToeBase",
                                    "RightToeBase"], "cell": "HAND"},
    ]
    claimed = L.retexture(body, atlas, ISLANDS, size)
    assert claimed == len(body.data.polygons), (
        f"the retexture spec claimed {claimed} of {len(body.data.polygons)} polys -- "
        f"an unclaimed poly is still wearing the human's coat")
    print(f"  UV: {claimed}/{len(body.data.polygons)} polys claimed, 0 unclaimed  "
          f"uvhash {uv0} -> {L.uvhash(body)}")
    assert L.degenerate_uv_polys(body) == 0

    fp1, v1 = L.fingerprint(body), L.vhash(body)
    assert (fp1, v1) == (fp0, v0), (
        f"the race treatment MOVED A VERTEX: {fp0}/{v0} -> {fp1}/{v1}.  The decree "
        f"says no rest surgery and the body is the human's, unchanged.")
    print(f"  body fingerprint {fp1}  vhash {v1}  (bit-identical to the human)")

    # ---- race geometry ------------------------------------------------------
    print("--- race geometry (duplicate-and-edit, no procedural generation)")

    # THE BEAST FACE, out of the body's own mid-face band -- which IS the orc's
    # head, measured: `or_bruiser_body` is `he_spearman_body` verbatim.
    # the head's front group is six quads in three bands: forehead (normal.z
    # +0.62), MID-FACE (+-0.01) and chin (-0.29).  The mid-face pair is the one
    # that spans nose level to forehead, so it is the pair the brow shelf, the
    # eye slot and the muzzle are all cut from.  Selected by NORMAL, never by
    # index -- an index is not a fact about the mesh.
    band = [pi for pi in L.select_polys(body, groups=["Head"], facing=["y-"])
            if abs(body.data.polygons[pi].normal.z) < 0.10]
    assert len(band) == 2, f"the mid-face band is {len(band)} polys, not 2 -- donor changed"
    muz, _ = dup_polys(body, band, U + "_muzzle", mat)
    drive_rows(muz, BROW_ROWS, hyf)
    solidify(muz, 0.0110)
    nbrow, npug = tris(muz), 0

    # ---- THE DOG-FACE FIX, DELIVERED AND MEASURED --------------------------
    was, k, now = pin_projection(muz, hyf, MASK_PROUD_MM)

    # THE MASK MUST STAY INSIDE THE HEAD'S FRONT FACET, and `solidify` does not
    # respect that on its own: with the pug taken out to the facet's own 0.0612
    # the shell came back at 0.0645 -- 3.3 mm proud of the facet on each side --
    # and `face_subrect` convicted it, because a mask wider than the painted face
    # cannot be put in register with the painting.  (That register assert is the
    # 8/24 letterbox-visor fence and it earned its keep again here.)  Clamp, and
    # print the amount, rather than shrinking the table until the assert stops
    # firing: the table states the design and the clamp states the fabrication.
    facet_hx = min(abs(min(fx)), abs(max(fx)))
    spill = max(abs(v.co.x) for v in muz.data.vertices) - facet_hx
    nclamp = 0
    for v in muz.data.vertices:
        if abs(v.co.x) > facet_hx:
            v.co.x = math.copysign(facet_hx, v.co.x)
            nclamp += 1
    muz.data.update()
    print(f"      solidify spilled {spill*1000:.1f} mm past the head's front facet "
          f"(+-{facet_hx:.4f}); {nclamp} verts clamped back onto it so the FACE "
          f"painting projects in register")

    skin_to_bone(muz, arm, body, "mixamorig:Head")

    head_h_mm = (hz1 - hz0) * 1000.0
    head_d_mm = (hyb - hyf) * 1000.0
    depth_ratio = (head_d_mm + now) / head_h_mm
    brow_w_mm = BROW_ROWS[0]["hx"] * 2000.0
    broad_ratio = brow_w_mm / max(1e-6, now)
    covered = (BROW_ROWS[0]["z"] - BROW_ROWS[1]["z"]) / (max(fz) - min(fz))
    lip_over_eye_mm = (BROW_ROWS[1]["z"] - EYE_Z) * 1000.0
    print(f"    {muz.name:22s} {tris(muz):3d}t  = the BROW SHELF alone.  The pug "
          f"muzzle is retired: measured, it cost 22 % of the face's own horizontal "
          f"structure at 44 px (sd 25.84 -> 23.63, |grad|x 10.03 -> 7.79).")
    print(f"      PROJECTION pinned: measured {was:.1f} mm proud of the face plane, "
          f"scaled x{k:.4f} about it, delivered {now:.1f} mm "
          f"({now*SCALE:.1f} mm shipped).  The 8/24 blend measured 103.5 mm.")
    print(f"      head DEPTH with the shelf {head_d_mm+now:.1f} mm against a head "
          f"HEIGHT of {head_h_mm:.1f} mm = ratio {depth_ratio:.3f} "
          f"(gate <= {MASK_DEPTH_RATIO_MAX}; the covers measure 1.00; the 8/24 "
          f"blend was 1.334 -- a skull a third deeper than it is tall)")
    print(f"      SHORT-AND-BROAD: the shelf is {brow_w_mm:.1f} mm wide over "
          f"{now:.1f} mm of projection = {broad_ratio:.2f} (gate >= 1.60.  The "
          f"8/24 muzzle was 109 mm over 103.5 = 1.05, which is a snout by "
          f"definition; the covers' own nose is about 2.3)")
    print(f"      it covers {covered*100:.0f} % of the head's front island "
          f"(8/24 covered 70 %, which buried the painted face and read as a "
          f"letterbox visor) and its undercut lip sits {lip_over_eye_mm:.1f} mm "
          f"ABOVE the painted eye row z {EYE_Z:.4f}, so the eyes are in its shadow")
    # The 8/24 build asserted `lead_mm > 25.0` -- *"the muzzle does not lead the
    # brow, that is a plate."*  His eye refuted it: at 25 mm of lead on a 232 mm
    # head the thing reads canine.  The rule that replaces it is general, so it
    # binds any forward form a future pass adds to this face:
    #   NO FORWARD FORM MAY PROJECT MORE THAN ITS OWN WIDTH / 1.6.
    # That IS "short and broad", and it convicts the 8/24 muzzle (1.05) while
    # passing the covers' own nose (2.3).
    assert broad_ratio >= 1.60, (
        f"a forward face form {brow_w_mm:.0f} mm wide is standing {now:.0f} mm "
        f"proud = {broad_ratio:.2f} -- under 1.6 it is a snout, and that is the "
        f"dog face Caleb named twice")
    assert depth_ratio <= MASK_DEPTH_RATIO_MAX, "the head is deeper than it is tall"
    # AND THE PAINTED FACE MUST STAY VISIBLE.  This is the assert the 8/24 build
    # did not have and the reason it could ship a visor with every number green.
    assert covered <= 0.15, (
        f"face geometry covers {covered*100:.0f} % of the head's front island -- "
        f"over 15 % and it buries the painting it is supposed to sit on, which is "
        f"measurably WORSE than no geometry at all")
    assert lip_over_eye_mm > 0.0, (
        "the brow shelf's lip has dropped below the painted eye row -- it would "
        "cover the eyes instead of shading them")

    # THE FRONT OF THE MASK CARRIES THE PAINTED FACE, IN REGISTER.
    #
    # The first pass gave the mask's front three flat cells -- HIDE_DK for the
    # brow and eye slot, MUZZLE for the muzzle -- and the head came out with NO
    # EYES AT ALL: the mask covers the middle of the skull, so the painted eyes
    # that live on the head's own front polygons were simply buried.  The render
    # read as a helmeted knight with a letterbox visor.
    #
    # `face_subrect` gives the exact band of the FACE cell that the mask occupies,
    # so the same painting projects onto the relief: brow on the brow shelf, eyes
    # in the eye slot, mouth on the muzzle, at the painting's own scale.
    # ONE form now, so ONE sub-rect -- the per-form split existed only because
    # there were two forms.  The shelf's front polys take exactly the band of the
    # painting that sits behind them, so the paint runs CONTINUOUSLY across the
    # head and over the ridge with no seam and no second face.
    fmin_x, fmax_x = min(fx), max(fx)
    fmin_z, fmax_z = min(fz), max(fz)
    front = [p.index for p in muz.data.polygons if p.normal.y < -0.35]
    assert front, "the brow shelf has no front-facing polygon"
    subs = []
    for tag, sel in (("brow", front),):
        zs2 = [muz.data.vertices[v].co.z for pi in sel
               for v in muz.data.polygons[pi].vertices]
        xs2 = [muz.data.vertices[v].co.x for pi in sel
               for v in muz.data.polygons[pi].vertices]
        sub = face_subrect(atlas["cells"]["FACE"], (fmin_x, fmax_x), (fmin_z, fmax_z),
                           (min(xs2), max(xs2)), (min(zs2), max(zs2)))
        L.uv_project_by_facing(muz, sel, sub, size, symmetric_u=True)
        subs.append((tag, len(sel), [round(c, 1) for c in sub],
                     round(min(zs2), 4), round(max(zs2), 4)))

    # everything that is NOT the front: the shelf's lit top plane, the shadowed
    # underside of the brow and the muzzle, the sides, and the buried inner shell.
    cz = {p.index: sum(muz.data.vertices[v].co.z for v in p.vertices) / len(p.vertices)
          for p in muz.data.polygons}
    rest = [i for i in cz if i not in front]
    # THE BROW'S TOP PLANE IS LIT.  Frazetta's trick on a black figure is that each
    # mass has its own lit plane and the separations between them are near-black
    # slots (`crop_ffi_guard.png`).  A shelf that is as dark on top as underneath
    # is a bar, not a shelf.
    # THE THRESHOLD IS RELATIVE, NOT ABSOLUTE.  It was `normal.z > 0.35`, and
    # RIM_TUCK tilted every non-front polygon: the shelf's top plane came out at
    # normal.z 0.2x, `lit` emptied, and the build stopped with "the muzzle band
    # split collapsed".  A fixed normal threshold is a claim about a shape that
    # the very next edit is allowed to change.  Rank the rest and take the ones
    # that face UP relative to this mask's own spread, and print the numbers so a
    # future collapse says WHY.
    nz = sorted((round(muz.data.polygons[i].normal.z, 3), i) for i in rest)
    zmax = nz[-1][0]
    lit = [i for (v, i) in nz if v >= max(0.12, 0.55 * zmax)]
    dark = [i for i in rest if i not in lit]
    print(f"      mask facing split: {len(rest)} non-front polys, normal.z "
          f"{nz[0][0]:+.2f}..{zmax:+.2f}; {len(lit)} above "
          f"{max(0.12, 0.55*zmax):+.2f} are the LIT top planes")
    assert front and lit and dark, "the muzzle band split collapsed"
    # *** "IT LOOKS LIKE THEY HAVE ABS ON THEIR FACE" -- Caleb, 2026-08-24. ***
    # This is the line that did it.  These two groups used to be sent to HIDE and
    # HIDE_DK, and both of those cells are crops of `all skin sheets.png`'s TORSO
    # FRONT: painted rectus blocks, intercostals, a pec split.  The brow shelf's
    # lit top plane was wearing an abdomen, and so was every side and underside of
    # the mask.  They now sample FACE_LIT and FACE_DK, which `build_tegnar_sheet`
    # cuts from the FACE painting's own brow band and eye-socket band -- facial
    # anatomy by construction, on the same four-step values -- and that build
    # gates both cells for horizontal banding against the torso cells it measured
    # in the same run.
    L.uv_project_by_facing(muz, dark, atlas["cells"]["FACE_DK"], size)
    L.uv_project_by_facing(muz, lit, atlas["cells"]["FACE_LIT"], size)
    for tag, n, r, z0, z1 in subs:
        print(f"      UV {tag:4s}: {n} front polys -> FACE sub-rect {r}  "
              f"(form z {z0}..{z1} of island {fmin_z:.4f}..{fmax_z:.4f}) -- the "
              f"painting lands ON the relief, in register")
    print(f"      UV rest: {len(lit)} -> FACE_LIT (the shelf's lit top planes), "
          f"{len(dark)} -> FACE_DK (undersides, sides and the buried inner "
          f"shells).  These two used to be HIDE and HIDE_DK -- TORSO crops -- "
          f"which is exactly the abs Caleb saw on the face.")

    # THE ORC'S OWN TUSKS AND THE EARS BUILT FROM THEM
    tusk_donor = append_object(HORDE, "or_bruiser_tusks", "tg_tusk_donor")
    bake_world(tusk_donor)
    dxt = centre_x(tusk_donor)
    print(f"    orc tusk donor: {tris(tusk_donor)}t {len(tusk_donor.data.vertices)}v, "
          f"roster X offset {dxt:+.4f} m removed")

    ear = tusk_donor.copy(); ear.data = tusk_donor.data.copy()
    ear.name = U + "_ears"; ear.data.name = ear.name + "_mesh"
    bpy.context.scene.collection.objects.link(ear)
    edit_ears(ear)
    ear.data.materials.clear(); ear.data.materials.append(mat)
    skin_to_bone(ear, arm, body, "mixamorig:Head")
    # an EAR is head skin, not torso skin -- HIDE_DK is a torso crop and put a
    # slice of intercostal on each ear.  Same defect as the mask, same fix.
    L.uv_project_by_facing(ear, [p.index for p in ear.data.polygons],
                           atlas["cells"]["FACE_DK"], size)
    elo, ehi = bbox(ear)
    print(f"    {ear.name:22s} {tris(ear):3d}t  pointed and swept: x +-{ehi.x:.4f} "
          f"(skull {hhx:.4f}, so it BREAKS the outline by "
          f"{(ehi.x-hhx)*1000:.1f} mm), z {elo.z:.4f}..{ehi.z:.4f}")
    assert ehi.x > hhx, "the ears do not break the head outline"

    tsk = tusk_donor
    tsk.name = U + "_tusks"; tsk.data.name = tsk.name + "_mesh"
    # SEAT THE TUSKS OFF THE MASK THAT IS ACTUALLY THERE.  Measured: the mask's
    # most-proud surface inside the tusks' own z band, and the facet the mask was
    # clamped to.  4 mm proud in y so the hooks read as emerging from the lip;
    # 4 mm outboard in x so they clear the mask's silhouette instead of hiding
    # behind it -- Caleb's 8/18 note, *"the tusks don't look like they are coming
    # out of the mouth."*
    # SEATED OFF THE HEAD'S OWN FACE, NOT OFF A LITERAL AND NOT OFF THE MASK.
    # They were literals, and the face fix moved everything they were quoted
    # against while every existing tusk assert (which tests them against the
    # MOUTH LINE and the HELM) stayed green.  Then the pug was retired and a
    # version that read the MASK's surface in the mouth band found no geometry
    # there at all.  So: measure the BODY's own front-facing head polygons inside
    # the tusk's z band -- that surface exists on every version of this face.
    tzb = [v.co.y * BODY_YS for pi in fp_polys
           for v in (body.data.vertices[i] for i in body.data.polygons[pi].vertices)
           if 1.600 <= v.co.z <= 1.690]
    assert tzb, "no head geometry in the tusk band -- the donor moved"
    tusk_y = min(tzb) - 0.0020           # block centre; the block is +-13 mm deep
    tusk_x = facet_hx + 0.0040
    print(f"    tusk seat DERIVED off the head's own face: surface in the tusk "
          f"band y {min(tzb):.4f}, so the pair sits at y {tusk_y:.4f} (tip "
          f"{(min(tzb)-tusk_y+0.013)*1000:.1f} mm proud of it) and x "
          f"+-{tusk_x:.4f} (4.0 mm outboard of the painted face's own facet)")
    T = edit_tusks(tsk, tusk_x, tusk_y)
    tsk.data.materials.clear(); tsk.data.materials.append(mat)
    skin_to_bone(tsk, arm, body, "mixamorig:Head")
    L.uv_project_by_facing(tsk, [p.index for p in tsk.data.polygons],
                           atlas["cells"]["LINEN"], size)
    tlo, thi = bbox(tsk)
    print(f"    {tsk.name:22s} {tris(tsk):3d}t  (the ORC's signed register, "
          f"re-seated) z {tlo.z:.4f}..{thi.z:.4f}")

    # THE HELM.  Shell duplicated from the head's OWN crown polygons -- see
    # `edit_helm_shell` for why `or_bruiser_crude_cap` cannot be the donor.
    crown = [p.index for p in body.data.polygons
             if p.index in hpolys
             and sum(body.data.vertices[v].co.z for v in p.vertices) / len(p.vertices)
             > HELM["rim_z"] - 0.030]
    assert len(crown) >= 6, f"only {len(crown)} crown polys above the rim"
    shell, _ = dup_polys(body, crown, U + "_helm", mat)
    head_ctr = (0.0, sum(c.y for c in hco) / len(hco) / BODY_YS)
    nboss = edit_helm_shell(shell, head_ctr)
    solidify(shell, 0.0055)
    print(f"    helm shell from the HEAD'S OWN {len(crown)} crown polys "
          f"(z > {HELM['rim_z']-0.030:.4f}): {tris(shell)}t, stands "
          f"{HELM['stand_off']*1000:.1f} mm off the cranium "
          f"({HELM['stand_off']*SCALE*1000:.1f} mm shipped), ear boss on {nboss} "
          f"verts (0 extra tris)")
    comb = make_comb(tsk, mat)
    cres = make_crescents(shell, mat)
    ncomb, ncres = tris(comb), tris(cres)
    join_into(shell, comb)
    join_into(shell, cres)
    shell.data.materials.clear(); shell.data.materials.append(mat)
    skin_to_bone(shell, arm, body, "mixamorig:Head")
    L.uv_project_by_facing(shell, [p.index for p in shell.data.polygons],
                           atlas["cells"]["HELM"], size)
    hlo, hhi = bbox(shell)
    print(f"    {shell.name:22s} {tris(shell):3d}t  = shell {tris(shell)-ncomb-ncres}"
          f" + comb {ncomb} + crescents {ncres}")
    print(f"      rim at z {HELM['rim_z']:.4f} = "
          f"{(HELM['rim_z']-hz0)/(hz1-hz0)*100:.0f} % up the head (Caleb's kettle-hat "
          f"ratio, AT the brow -- never below it); SHELL crown z "
          f"{HELM['crown_z']:.4f} = {(HELM['crown_z']-hz1)*1000:+.1f} mm clear of "
          f"the skull ({(HELM['crown_z']-hz1)*SCALE*1000:+.1f} mm shipped); "
          f"COMB tip z {hhi.z:.4f}")

    # ---- worn cloth ---------------------------------------------------------
    yok = import_armour("t3_coif", U + "_yoke")
    nfr, ncorner = edit_yoke(yok)
    yok.data.materials.clear(); yok.data.materials.append(mat)
    attach_scaled(yok, arm, "mixamorig:Neck", SCALE)
    L.uv_project_by_facing(yok, [p.index for p in yok.data.polygons],
                           atlas["cells"]["YOKE"], size)
    print(f"    {yok.name:22s} {tris(yok):3d}t  front collar capped on {nfr} verts "
          f"(the t3_coif donor is a THROAT collar; a yoke sits low in front), "
          f"{ncorner} outboard corners rounded (no pauldron read).  The ragged fur "
          f"edge is PAINT -- five hem verts cannot make a fringe, only a sawtooth.")

    clk = import_armour("t5_cloak", U + "_cloak")
    ndrop = edit_cloak(clk)
    clk.data.materials.clear(); clk.data.materials.append(mat)
    attach_scaled(clk, arm, "mixamorig:Spine2", SCALE)
    L.uv_project_by_facing(clk, [p.index for p in clk.data.polygons],
                           atlas["cells"]["CLOAK"], size)
    print(f"    {clk.name:22s} {tris(clk):3d}t  ONE shoulder ({ndrop} faces dropped "
          f"from the right)")

    apr = import_armour("t1_loinwrap", U + "_apron")
    edit_apron(apr)
    apr.data.materials.clear(); apr.data.materials.append(mat)
    attach_scaled(apr, arm, "mixamorig:Hips", SCALE)
    L.uv_project_by_facing(apr, [p.index for p in apr.data.polygons],
                           atlas["cells"]["LINEN"], size)
    print(f"    {apr.name:22s} {tris(apr):3d}t")

    blt = import_armour("t1_belt", U + "_belt")
    edit_belt(blt)
    blt.data.materials.clear(); blt.data.materials.append(mat)
    attach_scaled(blt, arm, "mixamorig:Spine", SCALE)
    L.uv_project_by_facing(blt, [p.index for p in blt.data.polygons],
                           atlas["cells"]["HIDE_DK"], size)
    print(f"    {blt.name:22s} {tris(blt):3d}t")

    # ---- measured fit, proximity filtered ----------------------------------
    print("--- worn-piece fit against the EVALUATED body (proximity filtered at "
          f"{L.ARMOUR_PROXIMITY_M*1000:.0f} mm)")
    worn_ok = True
    for o in (yok, clk, apr, blt):
        f = L.armour_fit(o, body)
        print(f"    {o.name:22s} inside {f['inside']:3d}/{f['near']:3d} near of "
              f"{f['verts']:3d}   worst in {f['worst_in_mm']:6.1f} mm   "
              f"worst out {f['worst_out_mm']:6.1f} mm   "
              f"{worst_inside_band(o, body)}")
        worn_ok &= f["inside"] == 0
    print(f"    worn pieces clear of the body: {'YES' if worn_ok else 'NO'}")

    # ---- THE HELM MUST NOT SWALLOW THE FACE --------------------------------
    # Caleb, 8/18: "goblin t4/t5 helms swallow the head" and "the tusks don't
    # look like they are coming out of the mouth".  Both are measurable against
    # the PAINTED mouth line, so both are measured -- the mouth's z is derived
    # from the FACE cell's own geometry and the head island's projection, not
    # guessed.
    fcell = atlas["cells"]["FACE"]
    fh = fcell[3] - fcell[1]
    # READ WHERE THE PAINT ACTUALLY LANDED.  These were `0.16` and `0.62`
    # literals, duplicated out of `build_tegnar_sheet.py`; that file now solves
    # the paste from the painting's own aspect and RECORDS the rows, so this one
    # reads them.  Two files carrying the same magic pair is two files that drift,
    # and the mouth line gates the helm rim, the cheek crescents and the tusks.
    paint_top, paint_bot = atlas["face_paint_rows"]
    paint_h = paint_bot - paint_top
    mouth_row = paint_top + 0.78 * paint_h
    mouth_frac = 1.0 - mouth_row / fh                     # from the cell BOTTOM
    fz0, fz1 = min(fz), max(fz)
    mouth_z = fz0 + mouth_frac * (fz1 - fz0)
    print(f"--- painted mouth line derived at z {mouth_z:.4f} "
          f"(FACE cell rows {paint_top}..{paint_bot} of {fh}, mouth row "
          f"{mouth_row:.1f}, island z {fz0:.4f}..{fz1:.4f}; the sheet build "
          f"recorded the paste at stretch {atlas['face_paint_stretch']}x)")
    print(f"    helm SHELL rim z {HELM['rim_z']:.4f} -> clears the mouth by "
          f"{(HELM['rim_z']-mouth_z)*1000:.1f} mm "
          f"({(HELM['rim_z']-mouth_z)*SCALE*1000:.1f} mm shipped).  "
          f"The orc's accepted cap clears its own by 50.1 mm.")
    print(f"    cheek-crescent TIP z {CRESCENT['z1']:.4f} -> clears the mouth by "
          f"{(CRESCENT['z1']-mouth_z)*1000:.1f} mm "
          f"({(CRESCENT['z1']-mouth_z)*SCALE*1000:.1f} mm shipped); the whole helm "
          f"object spans z {hlo.z:.4f}..{hhi.z:.4f}")
    # TWO separate claims, because the lowest point of the helm OBJECT is the
    # crescent tip and not the rim -- testing the object bbox tests the wrong
    # thing and would either convict a correct helm or excuse a rim that had
    # crept down over the mouth.
    assert HELM["rim_z"] > mouth_z + 0.020, "the helm rim is over the mouth"
    assert CRESCENT["z1"] > mouth_z + 0.012, "the cheek crescents reach the mouth"
    assert abs(hlo.z - CRESCENT["z1"]) < 1e-3, (
        f"the lowest helm vertex is at {hlo.z:.4f}, not the crescent tip "
        f"{CRESCENT['z1']:.4f} -- something else has crept below the rim")
    print(f"    tusk emergence z {tlo.z:.4f}..{thi.z:.4f}: bottom sits "
          f"{(mouth_z-tlo.z)*1000:.1f} mm BELOW the mouth line and the tip "
          f"{(thi.z-mouth_z)*1000:+.1f} mm relative to it -- they come out of the "
          f"mouth and stay clear of the helm by {(hlo.z-thi.z)*1000:.1f} mm")
    # A Z-ONLY TEST IS THE WRONG TEST.  The tusks stand at x +-0.0575 and the
    # helm's lowest point is a cheek crescent at x +-0.070 -- different places on
    # the head -- so comparing their z extents convicts a pair that is nowhere
    # near the helm and would equally excuse one that ran straight into the rim
    # at matching height.  Measure the real 3-D separation.
    from mathutils.bvhtree import BVHTree
    tb = BVHTree.FromPolygons([tuple(v.co) for v in tsk.data.vertices],
                              [tuple(p.vertices) for p in tsk.data.polygons])
    gap = min((tb.find_nearest(v.co)[3] for v in shell.data.vertices
               if tb.find_nearest(v.co)[0] is not None), default=9.9)
    print(f"    tusk-to-helm MINIMUM 3-D separation {gap*1000:.1f} mm "
          f"({gap*SCALE*1000:.1f} mm shipped) -- measured surface to surface, not "
          f"z-extent to z-extent")
    assert gap > 0.006, "the tusks run into the helm"

    # ---- the 44 px silhouette instrument ------------------------------------
    # The comb is the race's cheapest identity and it is a SILHOUETTE claim, so
    # measure it as one: how many separate blade tips break the smooth crown line,
    # and by how much, at the shipped scale.
    crown = HELM["crown_z"] * SCALE
    tips = sorted({round((body.matrix_world @ Vector((0, 0, 0))).z, 4)} |
                  {round(v.co.z * SCALE, 4) for v in shell.data.vertices
                   if v.co.z * SCALE > crown + 0.004})
    print(f"--- COMB at the shipped scale: crown line z {crown:.4f}, "
          f"{len([t for t in tips if t > crown])} vertices above it, tallest "
          f"{(max(tips)-crown)*1000:.1f} mm proud "
          f"({(max(tips)-crown)/((hz1-hz0)*SCALE)*100:.0f} % of head height; the "
          f"brief asks for about 30 %)")

    # ---- strip the donor roster --------------------------------------------
    keep = {U + "_body", RIG} | {U + p for p in PARTS}
    dropped = 0
    for o in list(bpy.data.objects):
        if o.name not in keep:
            bpy.data.objects.remove(o, do_unlink=True)
            dropped += 1
    # THE CLIP LIBRARY IS A HITCHHIKER AND IT IS 5.8 MB OF ONE.  Deriving from
    # `human_empire_units.blend` drags its `HE_*` actions across and every one
    # carries `use_fake_user`, so an ordinary orphan purge keeps them all.  The
    # clips are NOT dropped from the unit -- an action binds by BONE NAME and the
    # config names them; they live in the human blend, and the clean-room proof
    # appends them from there, which is stronger than reading a copy.
    nact = len(bpy.data.actions)
    for a in list(bpy.data.actions):
        a.use_fake_user = False
    for coll in (bpy.data.meshes, bpy.data.armatures, bpy.data.materials,
                 bpy.data.images, bpy.data.actions):
        for _ in range(4):
            for d in list(coll):
                if d.users == 0 and not d.use_fake_user:
                    coll.remove(d)
    print(f"--- dropped {nact - len(bpy.data.actions)} hitchhiking clip datablocks, "
          f"stripped {dropped} donor objects")
    for i in sorted(bpy.data.images, key=lambda x: x.name):
        if i.name == 'Render Result':
            continue
        pk = i.packed_file.size if i.packed_file else 0
        print(f"    image {i.name:20s} {tuple(i.size)} packed {pk:,} B  "
              f"{'OVER 1 MB' if pk > 1_000_000 else 'ok'}")
        assert pk <= 1_000_000, "texture budget law"

    # ---- where every part actually LANDS on the shipped figure -------------
    # World metres at the rig's 1.3547.  A part authored in body space can be
    # perfectly correct in its own numbers and still sit at the wrong height on
    # the man; this is the table that says which.  Printed AFTER the donor strip
    # -- run before it, it dumps the whole 190-part human roster and the nine
    # lines that matter are unreadable.
    print(f"--- SHIPPED WORLD BOUNDS (rig scale {SCALE}; figure is 0.000.."
          f"{TEGNAR_H:.3f} m)")
    for o in sorted([oo for oo in bpy.data.objects if oo.type == 'MESH'],
                    key=lambda x: x.name):
        a, b = bbox(o, world=True)
        print(f"    {o.name:24s} x {a.x:+.3f}..{b.x:+.3f}  y {a.y:+.3f}..{b.y:+.3f}  "
              f"z {a.z:.3f}..{b.z:.3f}")

    # ---- the gate the whole sheet design exists to satisfy ------------------
    lum = L.sheet_luminance(body)
    print(f"--- BODY TEXELS as the mesh samples them (head excluded, area "
          f"weighted, sRGB bytes):")
    print(f"    mean {lum['mean']:.1f}  (gate >= 74.1)   "
          f"frac<L40 {lum['frac_below_40']:.3f} (gate <= 0.202)   "
          f"spread {lum['spread']:.1f} (gate >= 60)   "
          f"p5 {lum['p5']:.1f}  p50 {lum['p50']:.1f}  p95 {lum['p95']:.1f}   "
          f"contrast {lum['contrast']:.2f}:1")

    total = sum(tris(o) for o in bpy.data.objects if o.type == 'MESH')
    print("--- TRI BUDGET: " + " + ".join(
        f"{o.name.replace(U+'_','')} {tris(o)}"
        for o in sorted(bpy.data.objects, key=lambda x: x.name) if o.type == 'MESH')
        + f" = {total} tris (roster register 434-903, + the 84 t sabre from "
          f"arm_tegnar.py)")
    assert total + 84 <= 903, f"{total}+84 over the roster register"

    for o in bpy.data.objects:
        o.select_set(False)
    bpy.context.view_layer.objects.active = None

    if apply:
        os.makedirs(OUT_DIR, exist_ok=True)
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_mainfile(filepath=OUT, compress=True)
        for f in os.listdir(OUT_DIR):
            if f.endswith(".blend1"):
                os.remove(os.path.join(OUT_DIR, f))
        print(f"=== saved {OUT}  ({os.path.getsize(OUT):,} B)")
    else:
        print("=== DRY RUN -- nothing written.  Re-run with `-- --apply`.")
    return 0


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    sys.exit(main("--apply" in argv))
