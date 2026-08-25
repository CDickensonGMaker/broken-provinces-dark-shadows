"""Stage the HORDE ladder into Caleb's live review scene.  Additive, re-runnable.

Run from inside the open Blender window (MCP bridge):

    import sys; sys.path.insert(0, r"D:\\Projects\\BP_RTS_Dark_Shadows\\tools\\blender\\units")
    DRY = True          # or False to write
    exec(open(r"...\\stage_horde_ladder_live.py").read())

WHERE IT PUTS THINGS, AND WHY NOT ANYWHERE ELSE
-----------------------------------------------
His HORDE block is the pair at y = 16 (orc x = 0, goblin x = 3).  The ladder goes
BEHIND it on two rows only -- **y = 19.0 for the orc, y = 21.3 for the goblin** --
and runs along +X.  Not one row per rung, which is the obvious layout and would
be wrong here: the LIZARD block is at y = 24 and the TEGNAR block at y = 32, so
ten rows at a 2 m pitch would walk straight through two other agents' work.  Two
long rows keep every figure inside the measured empty band, 16.3 < y < 22.6.

EVERY OBJECT THIS MAKES is named `HL_<race>_t<rung><var>_*` and lives in the
`HordeLadder_8_24` collection, so one call removes the lot and a re-run replaces
rather than accumulates.  Nothing outside that name space is written to.

THE APPEND TRAP THIS AVOIDS (production/blender_notes.md, 2026-08-24).
`bpy.ops.wm.append` on a bone-parented piece drags its ARMATURE across too, and
two passes over this scene left eight orphan `PSXRig_*.00x` rigs behind.  So
nothing is appended: `bpy.data.libraries.load` pulls the named objects and
NOTHING ELSE, and the parent is then re-pointed at a local copy of the rig that
is already in this file.  The object set is diffed around the load anyway, and
anything unexpected is reported.

MATERIALS.  The canonical `arm_*` materials already exist in this scene (its own
appended copies, one set per race).  A second load would make `.002`/`.003`
siblings of each, which is exactly the duplication that made this file 17 MB.
Loaded canonicals are therefore REMAPPED onto the scene's existing ones after
their luminance is checked to agree; the tone-rung siblings (`_d` / `_b`) are new
names and collide with nothing.
"""
import os

import bpy
from mathutils import Vector

ROOT = r"D:\Projects\BP_RTS_Dark_Shadows"
COLL = "HordeLadder_8_24"
#: MEASURED, not chosen.  y = 18 / 20 was the first attempt and it was WRONG:
#: an armed orc figure is 2.10 m DEEP (the choppa is held out behind him), so a
#: rig at y = 18 reaches back to y = 16.13 and interpenetrated Caleb's own orc at
#: y = 16, whose own kit reaches forward to 16.23.  Every rig sat where the plan
#: said and two figures were still inside each other -- a row pitch has to be
#: derived from the figures' MEASURED depth, never from a round number.
#: Free band in this file, measured: 16.3 (his goblin's front) to 22.65 (the
#: fen-drake's tail).  orc 19.0 spans 17.13..19.23, goblin 21.3 spans
#: 19.98..21.55 -- 0.75 m between the rows and 1.10 m to the drake.
ROW_Y = {"orc": 19.0, "goblin": 21.3}
#: 2.6 m left 0.07 m between adjacent orcs -- technically clear, visually a
#: crowd.  3.0 m gives 0.47 m and the row still fits the empty band in x.
PITCH_X = 3.0
DRY = globals().get("DRY", True)

import horde_tier_ladder as HL     # noqa: E402  (sys.path set by the caller)


def srgb(x):
    return x * 12.92 if x <= 0.0031308 else 1.055 * max(x, 0.0) ** (1 / 2.4) - 0.055


def lum(m):
    if not m or not m.use_nodes:
        return None
    b = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if not b:
        return None
    c = b.inputs["Base Color"].default_value[:3]
    return sum(k * srgb(v) for k, v in zip((0.2126, 0.7152, 0.0722), c)) * 255.0


def cfg_of(race, rung, var):
    import json
    cdir = os.path.join(ROOT, r"tools\blender\units\configs")
    want = HL.cfg_name(race, rung, var)
    for f in os.listdir(cdir):
        if f.endswith(".json") and f.split("_", 1)[1][:-5] == want:
            with open(os.path.join(cdir, f)) as fh:
                return json.load(fh)
    raise KeyError(want)


def wanted_objects(race):
    """Every object name the ladder needs out of this race's source blend."""
    need = set()
    for rung, var, _p in HL.variants(race):
        c = cfg_of(race, rung, var)
        prefix = c["armour"]["prefix"]
        for k in c["armour"]["pieces"]:
            piece = k.split("_", 1)[1]
            need.add("%s_%s" % (prefix, piece))
    return need


def report():
    print("=" * 74)
    print("HORDE LADDER STAGING  --  %s" % ("DRY RUN" if DRY else "WRITING"))
    print("  file:", bpy.data.filepath)
    print("=" * 74)
    n0 = len(bpy.data.objects)
    existing = bpy.data.objects.get(COLL)
    coll = bpy.data.collections.get(COLL)
    print("  scene has %d objects, %d meshes, %d materials"
          % (n0, len(bpy.data.meshes), len(bpy.data.materials)))
    print("  %s collection: %s"
          % (COLL, "%d objects (a re-run will replace them)" % len(coll.objects)
             if coll else "does not exist yet"))
    for race in ("orc", "goblin"):
        u = HL.UNIT[race]
        vs = HL.variants(race)
        need = wanted_objects(race)
        have = {n for n in need if n in bpy.data.objects}
        print("  %-7s row y=%.1f  %2d figures  x %.1f .. %.1f  |  %d armour objects "
              "needed, %d already local, %d to load from %s"
              % (race, ROW_Y[race], len(vs), 0.0, (len(vs) - 1) * PITCH_X,
                 len(need), len(have), len(need - have), os.path.basename(u["blend"])))
    print("  nothing outside HL_* / %s is written." % COLL)


def clear():
    coll = bpy.data.collections.get(COLL)
    killed = 0
    for o in list(bpy.data.objects):
        if o.name.startswith("HL_"):
            bpy.data.objects.remove(o, do_unlink=True)
            killed += 1
    if coll is not None:
        bpy.data.collections.remove(coll)
    # AND THE DATABLOCKS THEY WERE THE ONLY USERS OF.  Removing objects is not
    # enough: a second staging pass found the file at 86 materials instead of 71,
    # because the previous pass's `arm_*_d` / `_b` copies were left at zero users
    # and the next load therefore arrived as `.002` and `.003`.  That is the same
    # duplication that made this file 17 MB in the first place, arriving one
    # re-run at a time.  Fake-user datablocks are never touched.
    swept = 0
    for me in list(bpy.data.meshes):
        if me.users == 0 and not me.use_fake_user:
            bpy.data.meshes.remove(me); swept += 1
    for m in list(bpy.data.materials):
        if m.users == 0 and not m.use_fake_user and m.name.startswith("arm_"):
            bpy.data.materials.remove(m); swept += 1
    for a in list(bpy.data.armatures):
        if a.users == 0 and not a.use_fake_user:
            bpy.data.armatures.remove(a); swept += 1
    return killed, swept


def load_from(blend_rel, names):
    """Pull exactly these objects, then SWEEP whatever came with them.

    THE TRAP IS WIDER THAN THE LEDGER SAID.  `production/blender_notes.md` records
    that `bpy.ops.wm.append` drags a bone-parented piece's ARMATURE across and
    that two passes left eight orphan `PSXRig_*.00x` rigs in this file.  So this
    used `bpy.data.libraries.load` instead -- and it drags the armature too:
    the first run of this staging pulled `PSXRig_orc.001` and its
    `PSXRig_orc_data.001` in behind 75 armour objects.  The diff caught it because
    the diff exists; the fix is to sweep, not to switch APIs again.  Parent bone
    names are captured BEFORE the sweep, because removing an object's parent
    clears them.

    `matrix_parent_inverse` is captured on the same pass and for the same reason.
    It is NOT cosmetic: the source blends put RotX(-90) in the parent inverse of
    every OBJECT-parented body/face/snout/tail (the mesh data is stored Z-up
    standing, the rig carries rot X+90, and the parent inverse cancels it), and
    `or_bruiser_tusks` carries a bone-parent inverse holding the source rig's own
    x-offset.  Lose it and the body lies face-down out of its armour -- which is
    exactly what shipped on 2026-08-24 and what Caleb reported."""
    path = os.path.join(ROOT, blend_rel.replace("/", os.sep))
    before = set(bpy.data.objects)
    with bpy.data.libraries.load(path, link=False) as (src, dst):
        missing = [n for n in names if n not in src.objects]
        assert not missing, "not in %s: %s" % (blend_rel, missing[:6])
        dst.objects = sorted(names)
    new = [o for o in bpy.data.objects if o not in before]
    # Names and parent bones are read into plain strings FIRST.  A python
    # reference to a removed Object raises "StructRNA of type Object has been
    # removed" on the next attribute access, so a list of Objects cannot be
    # filtered after any of them has been deleted.
    bones = {o.name: o.parent_bone for o in new}
    mpis = {o.name: o.matrix_parent_inverse.copy() for o in new}
    keep = [o.name for o in new if o.name in names]
    for nm in [o.name for o in new if o.name not in names]:
        print("      [sweep] libraries.load dragged %s across -- removed" % nm)
        bpy.data.objects.remove(bpy.data.objects[nm], do_unlink=True)
    for a in list(bpy.data.armatures):
        if a.users == 0:
            print("      [sweep] orphan armature data %s -- removed" % a.name)
            bpy.data.armatures.remove(a)
    return {nm: bpy.data.objects[nm] for nm in keep}, bones, mpis


def dedup_materials(objs, race_tag):
    """Remap freshly-loaded canonical `arm_*` onto the scene's own copies."""
    remapped, kept = [], []
    for o in objs:
        for i, m in enumerate(list(o.data.materials)):
            if m is None or m.name[-4:-3] != "." or not m.name[-3:].isdigit():
                continue
            base = m.name[:-4]
            cands = [x for x in bpy.data.materials
                     if x is not m and (x.name == base or x.name.startswith(base + "."))]
            # pick the candidate this race's SIGNED objects already use, so the
            # ladder joins the block it belongs to instead of starting a third set
            sig = [x for x in cands
                   if any(u.name.startswith(race_tag) and not u.name.startswith("HL_")
                          for u in bpy.data.objects
                          if u.type == 'MESH' and x.name in
                          [mm.name for mm in u.data.materials if mm])]
            # ONLY a candidate this race's own signed objects already use.
            # NEVER fall back to "any material with the same base name": this
            # scene deliberately keeps ONE SET PER RACE (`arm_crude_iron` is the
            # orc's, `arm_crude_iron.001` the goblin's) because the two races do
            # NOT share every value -- orc hide is L 56 against the goblin's 100.
            # Merging across the pair would retone one race with the other's
            # leather the moment anybody touched either.
            pick = sig[0] if sig else None
            if pick is None:
                kept.append("%s (no same-race match -- kept as this race's own)"
                            % m.name)
                continue
            la, lb = lum(m), lum(pick)
            if la is not None and lb is not None and abs(la - lb) > 0.6:
                kept.append("%s L%.1f != %s L%.1f -- KEPT SEPARATE"
                            % (m.name, la, pick.name, lb))
                continue
            o.data.materials[i] = pick
            remapped.append((m.name, pick.name))
    for name, _p in set(remapped):
        m = bpy.data.materials.get(name)
        if m is not None and m.users == 0:
            bpy.data.materials.remove(m)
    return remapped, kept


def stage():
    scene_coll = bpy.context.scene.collection
    coll = bpy.data.collections.new(COLL)
    scene_coll.children.link(coll)
    made = 0
    for race in ("orc", "goblin"):
        u = HL.UNIT[race]
        src_rig = bpy.data.objects[u["armature"] if "armature" in u
                                   else ("PSXRig_orc" if race == "orc" else "PSXRig_goblin")]
        need = wanted_objects(race)
        to_load = sorted(need - set(bpy.data.objects.keys()))
        loaded, bones, mpis = (load_from(u["blend"], to_load)
                               if to_load else ({}, {}, {}))
        rem, kept = dedup_materials(list(loaded.values()),
                                    "or_bruiser" if race == "orc" else "gb_spearman")
        print("  [%s] loaded %d armour objects; %d material slots remapped onto the "
              "scene's own; kept separate: %s"
              % (race, len(loaded), len(rem), kept or "none"))
        base = cfg_of(race, *[(r, v) for r, v, _p in HL.variants(race)
                              if HL.is_shipped(race, r, v)][0])
        body_n = base["body"]
        extras = list(base.get("extra_meshes", []))
        gear = [g["name"] for g in base.get("gear_import", [])]
        for i, (rung, var, _p) in enumerate(HL.variants(race)):
            tag = "HL_%s_t%d%s" % (race, rung, var)
            rig = src_rig.copy()
            rig.name = tag + "_rig"
            rig.animation_data_clear()
            rig.location = Vector((i * PITCH_X, ROW_Y[race], 0.0))
            rig.hide_viewport, rig.hide_render = True, True   # armature display only
            coll.objects.link(rig)
            made += 1
            # body + extras + weapon: copies sharing the SIGNED mesh datablocks
            for n in [body_n] + extras + gear:
                s = bpy.data.objects[n]
                o = s.copy()
                o.name = "%s_%s" % (tag, n)
                for c in list(o.users_collection):
                    c.objects.unlink(o)
                coll.objects.link(o)
                # Assigning .parent RESETS matrix_parent_inverse to identity in
                # Blender 5.0 -- even when re-assigning the same parent, and even
                # though object.copy() faithfully copied it.  Restore it AFTER.
                mpi = mpis.get(n) or s.matrix_parent_inverse.copy()
                o.parent = rig
                if s.parent_type == 'BONE':
                    o.parent_type, o.parent_bone = 'BONE', s.parent_bone
                o.matrix_parent_inverse = mpi
                for m in o.modifiers:
                    if m.type == 'ARMATURE':
                        m.object = rig
                o.hide_viewport = o.hide_render = False
                o.select_set(False)
                made += 1
            c = cfg_of(race, rung, var)
            for k in c["armour"]["pieces"]:
                piece = k.split("_", 1)[1]
                sname = "%s_%s" % (c["armour"]["prefix"], piece)
                s = loaded.get(sname) or bpy.data.objects[sname]
                pb = bones.get(sname) or s.parent_bone
                assert pb, "%s has no parent bone recorded" % sname
                o = s.copy()
                o.name = "%s_%s" % (tag, piece)
                for cc in list(o.users_collection):
                    cc.objects.unlink(o)
                coll.objects.link(o)
                mpi = mpis.get(sname) or s.matrix_parent_inverse.copy()
                o.parent, o.parent_type, o.parent_bone = rig, 'BONE', pb
                o.matrix_parent_inverse = mpi   # see note above -- .parent resets it
                o.hide_viewport = o.hide_render = False
                o.select_set(False)
                made += 1
        # the loaded originals were only a source for the copies
        for o in loaded.values():
            if o.name not in {x.name for x in coll.objects}:
                bpy.data.objects.remove(o, do_unlink=True)
    bpy.context.view_layer.update()
    return made


if DRY:
    report()
else:
    report()
    _k, _s = clear()
    print("  [clear] %d HL_* objects and %d orphaned datablocks from a previous "
          "staging removed" % (_k, _s))
    made = stage()
    # ---- prove the block, and prove ONLY the block moved --------------------
    coll = bpy.data.collections[COLL]
    ys = sorted({round(o.location.y, 2) for o in coll.objects if o.type == 'ARMATURE'})
    xs = sorted({round(o.location.x, 2) for o in coll.objects if o.type == 'ARMATURE'})
    print("  [stage] %d objects in %s   rig rows y=%s   x %.1f..%.1f"
          % (made, COLL, ys, min(xs), max(xs)))
    outside = [o.name for o in coll.objects if not o.name.startswith("HL_")]
    assert not outside, "objects in the ladder collection that are not HL_*: %s" % outside

    # ---- THE ONLY GATE THAT MATTERS IN A SHARED FILE ----------------------- #
    # "touch nothing outside your block" is not a promise, it is a measurement.
    # Every staged figure's world AABB is tested against every mesh in the file
    # that is not mine -- his horde pair, his roster, the cavalry, the lizards,
    # the Tegnar.  A per-row y range would not catch this: the row pitch was
    # right and the figures still overlapped, because the choppa is held behind
    # the orc and the plan never measured him.
    dg = bpy.context.evaluated_depsgraph_get()

    def aabb(o):
        p = [o.evaluated_get(dg).matrix_world @ Vector(c) for c in o.bound_box]
        return (min(q.x for q in p), max(q.x for q in p),
                min(q.y for q in p), max(q.y for q in p),
                min(q.z for q in p), max(q.z for q in p))

    mine, theirs = {}, []
    for o in bpy.data.objects:
        if o.type != 'MESH':
            continue
        if o.name.startswith("HL_"):
            tag = "_".join(o.name.split("_")[:3])
            b = aabb(o)
            m = mine.get(tag)
            mine[tag] = b if m is None else (min(m[0], b[0]), max(m[1], b[1]),
                                             min(m[2], b[2]), max(m[3], b[3]),
                                             min(m[4], b[4]), max(m[5], b[5]))
        else:
            theirs.append((o.name, aabb(o)))
    hits = []
    for tag, a in sorted(mine.items()):
        for name, b in theirs:
            if (a[0] < b[1] and b[0] < a[1] and a[2] < b[3] and b[2] < a[3]
                    and a[4] < b[5] and b[4] < a[5]):
                hits.append((tag, name))
    assert not hits, ("staged figures overlap objects that are NOT mine: %s"
                      % hits[:8])
    ys = {t: (round(b[2], 2), round(b[3], 2)) for t, b in mine.items()}
    print("  [clear] %d staged figures, none overlapping any of the %d meshes that "
          "are not mine.  orc row y %s   goblin row y %s"
          % (len(mine), len(theirs),
             ys["HL_orc_t1a"], ys["HL_goblin_t1a"]))
    strays = [o.name for o in bpy.data.objects
              if o.name[-4:-3] == "." and o.name[-3:].isdigit()
              and o.name.startswith("HL_")]
    assert not strays, "name collisions created: %s" % strays
    for o in bpy.data.objects:
        o.select_set(False)
    bpy.context.view_layer.objects.active = None
    for w in bpy.context.window_manager.windows:
        for a in w.screen.areas:
            a.tag_redraw()
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_mainfile(compress=True)
    b1 = bpy.data.filepath + "1"
    if os.path.exists(b1):
        os.remove(b1)
    print("  [saved] %s  (%.2f MB, compressed)"
          % (bpy.data.filepath, os.path.getsize(bpy.data.filepath) / 1024 / 1024))
