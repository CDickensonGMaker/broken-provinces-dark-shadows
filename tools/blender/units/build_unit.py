"""Parameterised, re-runnable headless builder for Broken Provinces PSX units.

Units 1-5 were exploration.  Units 6 through ~70 must not be.

    blender -b --factory-startup --python build_unit.py -- verify  <config.json>
    blender -b --factory-startup --python build_unit.py -- build   <config.json>
    blender -b --factory-startup --python build_unit.py -- gates-all
    blender -b --factory-startup --python build_unit.py -- render  <config.json> <outdir>

`verify` opens the unit's shipped blend and runs every gate against it.  It is
the mode you run on the whole roster after ANY change, and it is what makes a
divergence between two copies of the same body loud instead of silent.

`build` derives a NEW unit from an approved sibling.  That is deliberate and it
follows UNIT_BUILD_RECIPE section 4 step 1 -- "duplicate a finished unit, never
rebuild".  Rebuilding a race from the raw donor throws away the interactive UV
and tone work that has already been paid for; deriving keeps it and applies only
the parameters in the config.

Everything the config can express is a MEASURED law, and every law that can be
checked is checked before the file is written.  See unit_lib.py for the
constants and their sources.
"""
import json
import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import unit_lib as L                                          # noqa: E402
import grip_law as GL                                         # noqa: E402

ROOT = r"D:\Projects\BP_RTS_Dark_Shadows"
ARMORY = r"D:\Projects\Asset COllector\armory\exports"
CONFIG_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "configs")

#: Opt-in escape hatch for a genuinely NEW weapon class -- see grip_law.place.
#: Absent this flag a build that cannot find or inherit a master grip FAILS.
BOOTSTRAP = "--bootstrap-new-weapon-class" in sys.argv


# ------------------------------------------------------------------------- #

def _borrow_clips(cfg):
    """Append the config's named actions from the blend they actually live in.

    THE TORSO-PITCH AND FOOT-SLIDE ROWS WERE PASSING BY DEFAULT, WHICH IS NOT
    PASSING.  A race blend that correctly does NOT carry a copy of the 51 `HE_*`
    clips (the Tegnar deliberately does not -- they are 5.8 MB of hitchhiker and
    an action binds by BONE NAME, so a copy buys nothing) has no action for those
    two gates to evaluate, and both printed "no idle clip in this file - not
    measured" and counted as a PASS.  Two of the three rows added on 8/24 were
    therefore inert on exactly the unit they were added for.

    So borrow them, read-only, from `derive_from.blend`.  Returns the number
    appended; a unit whose clips are already local appends nothing.

    OPT-IN, AND THAT IS NOT TIMIDITY -- IT IS A MEASURED FINDING.  Run
    unconditionally this **crashes Blender** on `36_undead_barrowward`:
    `EXCEPTION_ACCESS_VIOLATION` inside `wm.append`, every time, against a blend
    that verifies 84/84 the moment the borrow is skipped.  That blend is the one
    carrying the 8/18 `he_spearman_*` copy and 2.05 MB of another race's sheet
    (its own config records the defect), so appending a human action into it
    lands on top of a duplicate namespace.  Until that blend is cleaned, a config
    has to ASK for this by setting `verify_borrows_clips`, so the two rows go
    live only where it has been proven to work."""
    if not cfg.get("verify_borrows_clips"):
        return 0
    src = cfg.get("derive_from", {}).get("blend")
    anim = cfg.get("anim") or {}
    if not src or not anim:
        return 0
    want = sorted({v for k, v in anim.items() if isinstance(v, str)} |
                  {v for v in anim.get("attack_variants", [])})
    want = [n for n in want if n not in bpy.data.actions]
    if not want:
        return 0
    d = os.path.join(ROOT, src) + os.sep + "Action" + os.sep
    got = 0
    for n in want:
        try:
            bpy.ops.wm.append(directory=d, files=[{"name": n}], link=False)
            got += 1 if n in bpy.data.actions else 0
        except RuntimeError:
            pass
    return got


def cmd_verify(cfg_path):
    cfg = L.load_config(cfg_path)
    bpy.ops.wm.open_mainfile(filepath=os.path.join(ROOT, cfg["blend"]))
    print(f"=== VERIFY {cfg['name']}  ({cfg['blend']})")
    nborrow = _borrow_clips(cfg)
    if nborrow:
        print(f"  [note] borrowed {nborrow} action datablocks from "
              f"{cfg['derive_from']['blend']} so the torso-pitch and foot-slide "
              f"rows measure something instead of skipping")
    ok, rows = L.run_gates(cfg)

    # THE GRIP GATE.  Every weapon THIS config names must still sit exactly on
    # its manifest master.  Run per-unit rather than blend-wide so a variant is
    # gated on the same objects its base is -- the delta is 0 by identity, which
    # is the point: one datablock cannot disagree with itself about where the
    # sword sits, and if it ever does, both units fail together and loudly.
    mine = {g["name"] for g in list(cfg.get("gear_import", [])) + list(cfg.get("gear", []))}
    if mine:
        gok, grows = GL.verify_objects(mine)
        rows += grows
        ok &= gok
        for label, good, note in grows:
            print(f"  [{'ok ' if good else 'FAIL'}] {label:34s} {note}")

    print(f"=== {cfg['name']}: {'PASS' if ok else 'FAIL'} "
          f"({sum(1 for r in rows if r[1])}/{len(rows)} checks)")
    return ok


def cmd_gates_all():
    ok = True
    names = sorted(f for f in os.listdir(CONFIG_DIR) if f.endswith(".json"))
    for f in names:
        ok &= cmd_verify(os.path.join(CONFIG_DIR, f))
        print()
    print("ROSTER GATE:", "PASS" if ok else "FAIL", f"({len(names)} units)")
    return ok


def cmd_build(cfg_path):
    """Derive a new unit from its parent, apply the race treatment, gate, save."""
    cfg = L.load_config(cfg_path)
    # THE VARIANT GUARD.  An equipment-tier variant names the SAME body, rig, helm
    # and weapon as the unit it belongs to -- and `build`'s first act below is to
    # DELETE every object its config names, which on a variant is a figure Caleb
    # has signed off, with his hand-placed grip on it.  Tier sets are built by
    # `build_tier_armour.py`, which only ever touches `he_<unit>_t<N>_*`.
    assert not cfg.get("variant_of"), (
        "%s is an equipment-tier VARIANT of %s -- `build` would delete that unit's "
        "signed body, rig, helm and hand-placed weapon.  Use build_tier_armour.py."
        % (cfg["name"], cfg["variant_of"]))
    src = cfg["derive_from"]
    bpy.ops.wm.open_mainfile(filepath=os.path.join(ROOT, src["blend"]))
    print(f"=== BUILD {cfg['name']} from {src['body']} in {src['blend']}")

    # A build must be re-runnable against the FAMILY FILE it writes into, so any
    # previous attempt at this unit is removed first.  Without it Blender renames
    # the second `he_swordsman_body` to `he_swordsman_body.001`, the `.00x` gate
    # fires, and the half-built corpse of the failed attempt stays in the blend
    # and in the roster render.
    stale = ([cfg["body"], cfg["armature"]]
             + ([cfg["helm"]["name"]] if cfg.get("helm") else [])
             + [g["name"] for g in cfg.get("gear_import", [])]
             + [g["name"] for g in cfg.get("gear", [])]
             + [n for n, _ in L.armour_pieces(cfg)])
    gone = [n for n in stale if n in bpy.data.objects]
    for n in gone:
        o = bpy.data.objects[n]
        d = o.data
        bpy.data.objects.remove(o, do_unlink=True)
        if d is not None and d.users == 0:
            (bpy.data.meshes if isinstance(d, bpy.types.Mesh)
             else bpy.data.armatures).remove(d)
    if gone:
        print(f"  replaced prior build: removed {gone}")

    parent_body = bpy.data.objects[src["body"]]
    parent_arm = bpy.data.objects[src["armature"]]
    fp = L.fingerprint(parent_body)
    assert fp == L.FINGERPRINT, f"parent fingerprint {fp} != {L.FINGERPRINT}"
    print(f"  parent fingerprint {fp}, vhash {L.vhash(parent_body)}, "
          f"uvhash {L.uvhash(parent_body)}")

    body, arm = L.duplicate_unit(parent_body, parent_arm, cfg["body"], cfg["armature"],
                                 x_offset=cfg.get("x_offset", 0.0))
    uv_before = L.uvhash(body)

    if cfg.get("armature_scale", 1.0) != 1.0:
        s = cfg["armature_scale"]
        arm.scale = (s, s, s)
        print(f"  armature scale {s}")

    if cfg.get("region_scale"):
        v0 = L.vhash(body)
        moved = L.scale_region(body, arm, cfg["region_scale"])
        assert L.vhash(body) != v0, "region_scale changed nothing -- check the group names"
        print(f"  region scale: {moved}  (vhash {v0} -> {L.vhash(body)})")

    targets = {}
    if cfg.get("skeletal_torso"):
        targets.update({int(k): v for k, v in L.SKELETAL_TORSO_TARGETS.items()})
    for k, v in cfg.get("vertex_targets", {}).items():
        targets[int(k)] = v
    if targets:
        mx = L.apply_vertex_targets(body, targets)
        print(f"  {len(targets)} absolute vertex targets, max move {mx*1000:.1f} mm")

    if cfg.get("posture"):
        pose = {b: (tuple(a), ang) for b, (a, ang) in cfg["posture"].items()}
        L.bake_posture(body, arm, pose)
        print(f"  posture baked on {list(pose)} (pose -> bake -> Apply Pose as Rest)")

    if cfg.get("sheet"):
        mat, img = L.make_material(cfg["material"], os.path.join(ROOT, cfg["sheet"]))
        body.data.materials.clear()
        body.data.materials.append(mat)
        print(f"  material {mat.name} on {img.name} {tuple(img.size)}")

    for grp in cfg.get("uv_islands", []):
        counts = L.uv_project_by_facing(body, grp["polys"], grp["cell_px"],
                                        tuple(bpy.data.images[grp["image"]].size))
        print(f"  uv island {grp['name']}: {counts}")

    for rp in cfg.get("uv_repoint", []):
        L.repoint_polys(body, rp["polys"], rp["uv_px"],
                        tuple(bpy.data.images[rp["image"]].size))
        print(f"  repointed {len(rp['polys'])} polys to {rp['uv_px']} (tone-match law)")

    # ---- roster variant: retarget whole islands onto other sheet cells ------
    # A variant is the same man in different clothes wearing a different face, so
    # every island moves as a PURE PIXEL TRANSLATION of the approved wrap.  The
    # face is never re-unwrapped (RECIPE trap 3) and neither is anything else:
    # re-projecting would throw away the interactive registration that is the
    # whole reason `build` derives instead of rebuilding.
    if cfg.get("uv_retarget"):
        size = tuple(bpy.data.images[os.path.splitext(os.path.basename(cfg["sheet"]))[0]].size)
        for r in cfg["uv_retarget"]:
            moved, already = L.retarget_uv_rect(body, r["from_px"], r["to_px"], size)
            print(f"  retarget {r['name']:9s} {moved:3d} polys "
                  f"{r.get('from_cell', r['from_px'])} -> {r.get('to_cell', r['to_px'])}"
                  + (f"  ({already} already there)" if already else ""))

    uv_after = L.uvhash(body)
    if not cfg.get("uv_islands") and not cfg.get("uv_repoint") and not cfg.get("uv_retarget"):
        assert uv_after == uv_before, (
            "UVs changed without a UV stage: loop-scaling moves VERTS, not UVs "
            "(fingerprint law).  Hash %s -> %s" % (uv_before, uv_after))
        print(f"  uv hash {uv_after} unchanged across the race treatment (as required)")

    for wcfg in cfg.get("gear", []):
        o = bpy.data.objects.get(wcfg["from_object"])
        assert o, f"gear donor {wcfg['from_object']} not in {src['blend']}"
        g = o.copy()
        g.data = o.data.copy()
        g.name = wcfg["name"]
        g.data.name = wcfg["name"] + "_mesh"
        bpy.context.scene.collection.objects.link(g)
        # `o.copy()` carries the DONOR's bone parenting across, so `g.matrix_world`
        # is the donor's world position -- on the parent unit's armature, which
        # stands at the parent's x.  Re-parenting to this unit's armature without
        # shifting that world point leaves the weapon standing where the DONOR is,
        # a metre or more from its owner's hand.  Same class as the helm's dx, and
        # the same fix: a config's placement is figure-local, the roster offset is
        # added here.  (`gear_import` already does this; this path had never run.)
        world = g.matrix_world.copy()
        world.translation.x += cfg.get("x_offset", 0.0)
        L.bone_parent_by_matrix(g, arm, wcfg["bone"], world)
        if wcfg.get("length"):
            was, now, f = L.set_weapon_length(g, wcfg["length"])
            print(f"  gear {g.name}: {was:.3f} -> {now:.3f} m (x{f:.4f}) on {wcfg['bone']}")

    # ---- helm: duplicate-and-edit the kettle-hat donor (RECIPE 4c) ---------
    dx = cfg.get("x_offset", 0.0)
    if cfg.get("helm"):
        h = cfg["helm"]
        donor = bpy.data.objects[h["from_object"]]
        hm = donor.copy()
        hm.data = donor.data.copy()
        hm.name = h["name"]
        hm.data.name = h["name"] + "_mesh"
        bpy.context.scene.collection.objects.link(hm)
        if h.get("ops"):
            L.edit_helm(hm, h["ops"])
        # THE FIT.  `bone_parent_by_matrix` overwrites `matrix_basis`, so a world
        # matrix built from a bare Translation SILENTLY DISCARDS the donor's own
        # scale -- which is why every derived helm shipped 5-10 % smaller than the
        # kettle hat Caleb approved on the spearman.  Carry the donor's scale by
        # default; a `fit` block overrides it and may also re-seat the helm.
        fit = h.get("fit", {})
        scale = fit.get("scale") or list(donor.matrix_basis.to_scale())
        delta = fit.get("world_delta", [0.0, 0.0, 0.0])
        if fit.get("hold_front_rim") and delta[2] < 0.0:
            n = L.hold_front_rim(hm, -delta[2] / scale[2])
            print(f"    helm fit  front rim held  {n:3d} verts, "
                  f"+{-delta[2] * 1000:.0f} mm at the face")
        base = h.get("world", [0.0, -0.02, 1.678])
        world = (Matrix.Translation((base[0] + dx + delta[0],
                                     base[1] + delta[1],
                                     base[2] + delta[2]))
                 @ Matrix.Diagonal(Vector(scale).to_4d()))
        L.bone_parent_by_matrix(hm, arm, h.get("bone", "mixamorig:Head"), world)
        t = sum(len(p.vertices) - 2 for p in hm.data.polygons)
        print(f"  helm {hm.name}: {t} tris on {h.get('bone', 'mixamorig:Head')}, "
              f"basis {tuple(round(v, 4) for v in hm.matrix_basis.translation)}")

    # ---- gear from the shared armory --------------------------------------
    # Weapon LOCATIONS in a config are figure-local; the roster's x_offset is
    # added here so a config reads the same whether the man stands at x=0 or x=13.
    # THE GRIP LAW (Caleb, 2026-08-24).  This loop used to call `L.place_gear`
    # unconditionally, which re-solved a placement from the config's crude
    # `location`/`rotation_deg` on EVERY build -- including for weapons he had
    # already placed by hand.  `grip_law.place` refuses to solve a grip that can
    # be inherited and applies the manifest master verbatim instead.
    for g in cfg.get("gear_import", []):
        o = L.import_gear(os.path.join(ARMORY, g["glb"]), g["name"])
        GL.place(g["name"], cfg, g, arm, bootstrap=BOOTSTRAP)
        print(f"  gear {o.name}: {max(o.dimensions):.4f} m on {o.parent_bone} "
              f"basis {tuple(round(v,4) for v in o.matrix_basis.translation)}")

    # ---- worn armour from the shared library ------------------------------
    # 163 pieces existed and not one of them was on a unit (Caleb, 2026-08-19:
    # "no one really has on armor either").  Each piece is the body's own surface
    # pushed out along its normals, so attaching one is an import and a single
    # translation to the bone head -- the fit is a property of how it was built,
    # and `run_gates` re-measures it on THIS posed figure anyway.  Armour is
    # always SEPARATE OBJECTS: merging it into the body would break the
    # 263/262/958/34 fingerprint, which is the law the whole roster hangs on.
    for name, rec in L.armour_pieces(cfg):
        o = L.import_gear(os.path.join(L.ARMOUR_ROOT, rec["glb"].replace("/", os.sep)),
                          name)
        head = L.place_armour(o, arm, rec["bone"])
        fit = L.armour_fit(o, body)
        print(f"  armour {name:26s} t{rec['tier']} {rec['tris']:3d} tris "
              f"{rec['bone'].split(':')[-1]:12s} head "
              f"({head.x:+.3f},{head.y:+.3f},{head.z:.3f})  "
              f"inside {fit['inside']}/{fit['near']}  standoff "
              f"{fit['worst_out_mm']:.1f} mm{'  [oversized]' if rec['oversized'] else ''}")

    fp2 = L.fingerprint(body)
    assert fp2 == L.FINGERPRINT, f"fingerprint drifted {fp} -> {fp2}"

    print("--- gates")
    ok, rows = L.run_gates(cfg)
    assert ok, "gates FAILED -- refusing to save. " + \
        "; ".join(f"{n}={v}" for n, p, v in rows if not p)

    # SHIPPING STATE.  Selection is saved in the .blend and the roster render goes
    # to Caleb's phone; belt and braces against anything that selects as it works.
    for o in bpy.data.objects:
        o.select_set(False)
    bpy.context.view_layer.objects.active = None

    out = os.path.join(ROOT, cfg["blend"])
    bpy.context.preferences.filepaths.save_version = 0     # no .blend1 (project rule)
    bpy.ops.wm.save_mainfile(filepath=out, compress=True)
    print(f"=== saved {out}")
    return True


def cmd_retexture(cfg_path):
    """Re-map an EXISTING, APPROVED unit onto a new atlas, in its own blend.

    `build` cannot do this job.  `build` derives a unit from its parent, and the
    undead skeleton's config says in as many words: do NOT rebuild this figure from
    the human donor, 205 of its 263 verts carry approved limb work.  Caleb has since
    approved the figure outright ("skeleton lord guy looks good"), so a retexture must
    touch UVs and materials and NOTHING ELSE.  This command therefore asserts the
    vertex hash is unchanged end to end: if a retexture moved a vertex, that is a bug,
    not a feature.
    """
    cfg = L.load_config(cfg_path)
    rt = cfg["retexture"]
    bpy.ops.wm.open_mainfile(filepath=os.path.join(ROOT, cfg["blend"]))
    print(f"=== RETEXTURE {cfg['name']}  ({cfg['blend']})")
    body = bpy.data.objects[cfg["body"]]
    v_before, uv_before = L.vhash(body), L.uvhash(body)
    print(f"  before: fp {L.fingerprint(body)}  vhash {v_before}  uvhash {uv_before}")

    # Park the OLD sheet on its own image datablock before loading the new one.  The
    # image datablock keeps the PACKED pixels, and `bpy.data.images.load` with
    # check_existing=True would hand back the stale 1228x819 packed data under the
    # same name -- the file on disk having changed shape underneath it.
    for legacy in rt.get("park_legacy", []):
        img = bpy.data.images.get(legacy["image"])
        if img is None:
            continue
        img.name = legacy["rename_to"]
        # The datablock still points at the path whose FILE has just been replaced by
        # a 256x256 atlas, and the packed pixels are stale the moment anything touches
        # it.  Re-point at the preserved copy, force a reload and re-pack, then ASSERT
        # the shape -- a cut unit silently re-textured onto the new atlas is the exact
        # divergence class this pipeline exists to make loud.
        img.filepath = bpy.path.relpath(os.path.join(ROOT, legacy["filepath"]))
        img.reload()
        img.pack()
        assert tuple(img.size) == tuple(legacy["expect_size"]), (
            f"{img.name} reloaded at {tuple(img.size)}, expected "
            f"{tuple(legacy['expect_size'])} from {legacy['filepath']}")
        print(f"  parked old image -> {img.name} {tuple(img.size)} {legacy['filepath']}")

    with open(os.path.join(ROOT, cfg["atlas"])) as f:
        atlas = json.load(f)
    size = tuple(atlas["size"])
    mat, img = L.make_material(cfg["material"], os.path.join(ROOT, cfg["sheet"]))
    assert tuple(img.size) == size, f"{img.name} is {tuple(img.size)}, atlas says {size}"
    body.data.materials.clear()
    body.data.materials.append(mat)
    print(f"  material {mat.name} on {img.name} {tuple(img.size)}")

    claimed = 0
    for t in rt.get("translate_islands", []):
        polys = L.select_polys(body, groups=t.get("groups"))
        cell = atlas["cells"][t["cell"]]
        claimed += len(polys)
        # IDEMPOTENCE.  A translate is a RELATIVE operation, and this pipeline's own
        # law is that a treatment must be ABSOLUTE or a second run compounds it.  This
        # one did exactly that: re-running the retexture translated the head island a
        # second time, the face left the FACE cell entirely, and the skeleton rendered
        # with a blank dark head.  Invisible in every gate -- caught by looking.
        # So: measure where the island IS before deciding to move it.
        lay = body.data.uv_layers[0].data
        us = [lay[li].uv for p in polys for li in body.data.polygons[p].loop_indices]
        bb = (min(u.x for u in us) * size[0], (1 - max(u.y for u in us)) * size[1],
              max(u.x for u in us) * size[0], (1 - min(u.y for u in us)) * size[1])
        if (cell[0] - 0.5 <= bb[0] and cell[1] - 0.5 <= bb[1]
                and bb[2] <= cell[2] + 0.5 and bb[3] <= cell[3] + 0.5):
            print(f"    {t['name']:18s} {len(polys):3d} polys already inside "
                  f"{t['cell']} {cell} -- left alone (idempotent)")
            continue
        L.translate_uv_island(body, polys, t["src_px"], t["from_size"],
                              (cell[0], cell[1]), size)
        print(f"    {t['name']:18s} {len(polys):3d} polys -> {t['cell']:14s} "
              f"{cell}  (translate only: the approved face is never re-unwrapped)")
    claimed += L.retexture(body, atlas, rt["islands"], size)

    assert claimed == len(body.data.polygons), (
        f"retexture claimed {claimed} of {len(body.data.polygons)} polys -- the "
        f"unclaimed ones silently keep UVs pointing into the OLD atlas layout, which "
        f"on a re-composited sheet is how legend text lands on a chest")
    assert L.vhash(body) == v_before, "a retexture moved a vertex"
    print(f"  after:  vhash {L.vhash(body)} (unchanged)  uvhash {uv_before} -> "
          f"{L.uvhash(body)}")

    for reb in rt.get("rebind", []):
        o = bpy.data.objects[reb["object"]]
        m = bpy.data.materials.get(reb["material"])
        if m:
            o.data.materials.clear()
            o.data.materials.append(m)
            print(f"  {o.name} left on {m.name} (cut from the roster, not deleted)")

    print("--- gates")
    ok, rows = L.run_gates(cfg)
    assert ok, "gates FAILED -- refusing to save. " + \
        "; ".join(f"{n}={v}" for n, p, v in rows if not p)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_mainfile(filepath=os.path.join(ROOT, cfg["blend"]), compress=True)
    print(f"=== saved {os.path.join(ROOT, cfg['blend'])}")
    return True


def cmd_render(cfg_path, outdir):
    """Front / three-quarter / side / back, flat, Standard view transform.

    AgX (Blender 5's default) crushes flat PSX textures by roughly a stop and
    makes every figure look like the dark blob you are trying to diagnose.
    Never judge a value pass through it."""
    import math
    from mathutils import Vector
    cfg = L.load_config(cfg_path)
    bpy.ops.wm.open_mainfile(filepath=os.path.join(ROOT, cfg["blend"]))
    keep = ({cfg["body"]} | {g["name"] for g in cfg.get("gear", [])}
            | {g["name"] for g in cfg.get("gear_import", [])}
            | ({cfg["helm"]["name"]} if cfg.get("helm") else set())
            | {n for n, _ in L.armour_pieces(cfg)}
            | set(cfg.get("extra_meshes", [])))
    for o in bpy.data.objects:
        if o.type == 'MESH':
            o.hide_render = o.name not in keep
    for o in list(bpy.data.objects):
        if o.type in ('CAMERA', 'LIGHT'):
            bpy.data.objects.remove(o, do_unlink=True)
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_WORKBENCH'
    sc.display.shading.light = 'STUDIO'
    sc.display.shading.color_type = 'TEXTURE'
    sc.render.resolution_x, sc.render.resolution_y = 700, 1000
    sc.view_settings.view_transform = L.RENDER_VIEW_TRANSFORM
    if sc.world:
        sc.world.color = (0.35, 0.35, 0.38)
    dg = bpy.context.evaluated_depsgraph_get()
    pts = [bpy.data.objects[n].evaluated_get(dg).matrix_world @ Vector(c)
           for n in keep if n in bpy.data.objects
           for c in bpy.data.objects[n].bound_box]
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    ctr, span = (lo + hi) / 2, max(hi.z - lo.z, 0.6)
    os.makedirs(outdir, exist_ok=True)
    for label, az, el in (("front", 0, 0), ("q34", 40, 8), ("side", 90, 0), ("back", 180, 0)):
        cd = bpy.data.cameras.new("C")
        cd.type = 'ORTHO'
        cd.ortho_scale = span * 1.15
        cam = bpy.data.objects.new("C", cd)
        sc.collection.objects.link(cam)
        a, e = math.radians(az), math.radians(el)
        cam.location = ctr + Vector((math.sin(a) * math.cos(e),
                                     -math.cos(a) * math.cos(e), math.sin(e))) * 6.0
        cam.rotation_euler = (ctr - cam.location).normalized().to_track_quat('-Z', 'Y').to_euler()
        sc.camera = cam
        sc.render.filepath = os.path.join(outdir, f"{cfg['name']}_{label}.png")
        bpy.ops.render.render(write_still=True)
        bpy.data.objects.remove(cam, do_unlink=True)
    print(f"=== rendered {cfg['name']} to {outdir}")


# ------------------------------------------------------------------------- #

def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if not argv:
        print(__doc__)
        return
    cmd = argv[0]
    if cmd == "gates-all":
        sys.exit(0 if cmd_gates_all() else 1)
    if cmd == "verify":
        sys.exit(0 if cmd_verify(_cfg(argv[1])) else 1)
    if cmd == "build":
        sys.exit(0 if cmd_build(_cfg(argv[1])) else 1)
    if cmd == "retexture":
        sys.exit(0 if cmd_retexture(_cfg(argv[1])) else 1)
    if cmd == "render":
        cmd_render(_cfg(argv[1]), argv[2])
        return
    if cmd == "export-glb":
        # EXPORT MODE for the 3D battle renderer (d1 decree section IV names the
        # command here).  The implementation lives in `export_glb.py`: this is a
        # front door, not a second copy, so the build pipeline and the export
        # pipeline can never drift apart.
        import export_glb                                            # noqa: E402
        sys.exit(export_glb.main(argv[1:]))
    raise SystemExit(f"unknown command {cmd!r}")


def _cfg(a):
    return a if os.path.isabs(a) else os.path.join(CONFIG_DIR, a if a.endswith(".json") else a + ".json")


if __name__ == "__main__":
    main()
