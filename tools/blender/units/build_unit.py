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

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import unit_lib as L                                          # noqa: E402

ROOT = r"D:\Projects\BP_RTS_Dark_Shadows"
CONFIG_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "configs")


# ------------------------------------------------------------------------- #

def cmd_verify(cfg_path):
    cfg = L.load_config(cfg_path)
    bpy.ops.wm.open_mainfile(filepath=os.path.join(ROOT, cfg["blend"]))
    print(f"=== VERIFY {cfg['name']}  ({cfg['blend']})")
    ok, rows = L.run_gates(cfg)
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
    src = cfg["derive_from"]
    bpy.ops.wm.open_mainfile(filepath=os.path.join(ROOT, src["blend"]))
    print(f"=== BUILD {cfg['name']} from {src['body']} in {src['blend']}")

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

    uv_after = L.uvhash(body)
    if not cfg.get("uv_islands") and not cfg.get("uv_repoint"):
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
        bpy.context.scene.collection.objects.link(g)
        world = g.matrix_world.copy()
        L.bone_parent_by_matrix(g, arm, wcfg["bone"], world)
        if wcfg.get("length"):
            was, now, f = L.set_weapon_length(g, wcfg["length"])
            print(f"  gear {g.name}: {was:.3f} -> {now:.3f} m (x{f:.4f}) on {wcfg['bone']}")

    fp2 = L.fingerprint(body)
    assert fp2 == L.FINGERPRINT, f"fingerprint drifted {fp} -> {fp2}"

    print("--- gates")
    ok, rows = L.run_gates(cfg)
    assert ok, "gates FAILED -- refusing to save. " + \
        "; ".join(f"{n}={v}" for n, p, v in rows if not p)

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
        L.translate_uv_island(body, polys, t["src_px"], t["from_size"],
                              (cell[0], cell[1]), size)
        claimed += len(polys)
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
    keep = {cfg["body"]} | {g["name"] for g in cfg.get("gear", [])} | set(cfg.get("extra_meshes", []))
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
    raise SystemExit(f"unknown command {cmd!r}")


def _cfg(a):
    return a if os.path.isabs(a) else os.path.join(CONFIG_DIR, a if a.endswith(".json") else a + ".json")


if __name__ == "__main__":
    main()
