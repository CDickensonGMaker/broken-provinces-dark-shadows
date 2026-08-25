"""EXPORT MODE -- one GLB per unit-tier-variant config, for the 3D battle
renderer.  Contract: `production/GLB_EXPORT_HANDOFF_2026-08-24.md`.

    blender -b --factory-startup --python export_glb.py -- list
    blender -b --factory-startup --python export_glb.py -- export            # DRY
    blender -b --factory-startup --python export_glb.py -- export --apply
    blender -b --factory-startup --python export_glb.py -- export knight_t4 --apply

Also reachable as `build_unit.py -- export-glb [...]`.

HOUSE LAW.  Headless, re-runnable, DRY BY DEFAULT (a dry run does the whole
job into a scratch directory and runs every gate -- it just does not write into
`assets/`), never saves a source, and every source `.blend` it opens is re-hashed
at the end.  Verification is a FRESH REIMPORT of the written GLB plus a raw parse
of the GLB's own accessors -- never the exporter's return value.

THE 5 HUMAN DELIVERIES OF THE 10-BAKE BATTLE, and where each id comes from.
The handoff names them `spearman t2, swordsman t3, sword_shield t3, archer t2,
knight t4`; those map onto the shipped configs as below.  `spearman_t2` is the
one that needed a ruling: `1_human_spearman.json` is the BLUEPRINT and wears no
armour at all, and the only human spearman wearing tier 2 is
`12_human_spearman_armoured.json` (its own config says "the comparison unit --
bit-identical to the approved spearman plus the t2 light armour set").  That is
therefore what `spearman_t2` is, and it is recorded here rather than assumed
silently.
"""
import datetime
import json
import os
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = r"D:\Projects\BP_RTS_Dark_Shadows"
sys.path.insert(0, HERE)
import unit_lib as L                                                  # noqa: E402
import export_lib as X                                                # noqa: E402
import export_targets as T                                            # noqa: E402

CONFIG_DIR = os.path.join(HERE, "configs")
EXPORT_DIR = os.path.join(ROOT, "assets", "models", "units", "export")
SIEGE_DIR = os.path.join(EXPORT_DIR, "siege")

# THE TABLE MOVED, 2026-08-25 (full-race wave).  It is 72 rows now and every one
# of them is a judgement about which regiment id wears which config at which
# tier, so it lives in `export_targets.py` next to its provenance and its cap
# gate.  The five human rows are unchanged and still first in the list.
TARGETS = T.TARGETS
RACE_DIR = T.RACE_DIR


# ---------------------------------------------------------------- build ---

def build_one(t, cfg):
    """Everything up to (not including) the glTF write.  Returns (build, arm,
    facts)."""
    extra = {}
    if t["mount"] and t.get("auto_parts"):
        # RACE cavalry: object set off the blend, seated pose CHECKED not written.
        st = X.cavalry_state_auto(t["rider_armature"], t["mount_armature"], t["key"],
                                  pose_mode=t.get("pose_mode", "check"))
        grounding = X.ground_assembly(st)
        arm = X.merged_cavalry_armature(st, "CavRig_%s" % t["key"])
        canon = X.canon_bones(arm)
        rest_sig = X.rest_signature(arm)
        arm_scale = 1.0
        extra = dict(mount_meshes=st["mount_meshes"], rider_meshes=st["rider_meshes"],
                     riding_pose=st["riding_pose"], grounding=grounding,
                     rider_armature=t["rider_armature"],
                     mount_armature=t["mount_armature"])
    elif t["mount"]:
        st = X.cavalry_state(cfg, t["mount_armature"], t["mount_meshes"])
        arm = X.merged_cavalry_armature(st, "CavRig_%s" % t["key"])
        canon = X.canon_bones(arm)
        rest_sig = None
        arm_scale = 1.0
    else:
        st = X.infantry_state(cfg)
        arm = st["arm"]
        canon = st["canon"]
        rest_sig = st["rest_sig"]
        arm_scale = float(arm.scale.x)

    b = X.ExportBuild(t["key"], canon)
    for obj, bone in st["parts"]:
        b.add_object(obj, obj.matrix_world.copy(), rigid_bone=bone)
    atlas = b.compose_atlas("%s_atlas" % t["key"])
    dropped = b.pack_color0()
    b.realise(arm, "%s_mat" % t["key"])
    bpy.context.view_layer.update()

    rest_err = X.verify_rest_bind(b)
    normal_err = X.verify_normals(b)
    xs = [v.x for v in b.verts]
    ys = [v.y for v in b.verts]
    zs = [v.z for v in b.verts]

    # ORIGIN = GROUND CENTRE, measured HERE (in Blender space) rather than off the
    # GLB, because it needs to know which verts are the figure and which are the
    # kit.  Neither naive instrument works on both body plans: the whole-bbox
    # centre is dragged 261 mm sideways by the archer's longbow and 1.6 m forward
    # by the knight's lance, and the ground-band centre is 220 mm off on a horse
    # because four hooves do not straddle the animal's own centre.  So:
    #   biped  -> the horizontal middle of the ground footprint (the feet);
    #   mount  -> the horizontal middle of the MOUNT MESH (the animal straddles
    #             the formation slot; its hooves do not have to).
    if t["mount"]:
        # THE ANIMAL, not the tack.  The undead horse comes with seven `tack_*`
        # meshes and the first one alphabetically is a saddle BLANKET; the bridle
        # reaches forward past the muzzle.  Neither is the thing that straddles
        # the formation slot.  The animal is the biggest mesh on the mount rig by
        # a factor of ten, so it is picked by vertex count and named in the report
        # rather than by a name guess.
        mount_names = set(t.get("mount_meshes") or st.get("mount_meshes") or [])
        cands = [(hi - lo, nm, lo, hi) for nm, lo, hi in b.part_ranges
                 if nm.split(".")[0] in mount_names]
        assert cands, "no mount mesh found among the merged parts"
        _n, nm, lo, hi = max(cands)
        ref = b.verts[lo:hi]
        ref_label = "mount mesh %s" % nm
    else:
        band = min(zs) + 0.05 * (max(zs) - min(zs))
        ref = [v for v in b.verts if v.z <= band]
        ref_label = "ground footprint"
    ox = (min(v.x for v in ref) + max(v.x for v in ref)) / 2
    oy = (min(v.y for v in ref) + max(v.y for v in ref)) / 2
    # THE 60 mm WAS SCALE-BLIND, and the Tegnar proved it: their ground footprint
    # sits at y -91.16 mm, which is the human blueprint's own -56.08 mm times
    # 1.6256 to five figures.  Same figure, same rest pose, same stance -- just
    # 1.63x larger.  A fixed millimetre tolerance therefore fails a race for being
    # big.  The tolerance is now the SAME FRACTION OF THE FIGURE the human's was:
    # 0.06 m at armature scale 1.0, so every human row is bit-unchanged and the
    # goblin's tolerance tightens to 42 mm exactly as its stance shrinks.
    origin_tol = 0.06 * max(arm_scale, 1e-6)
    origin_ok = abs(ox) < origin_tol and abs(oy) < origin_tol
    facts = dict(
        atlas=atlas, bones=len(canon), rest_signature=rest_sig,
        armature_scale=round(arm_scale, 6),
        verts=len(b.verts), tris=sum(len(p[1]) - 2 for p in b.polys),
        source_materials=[m.name if m else None for m in b.mats],
        rest_bind_error_mm=round(rest_err * 1000.0, 5),
        normal_error_deg=round(normal_err, 5),
        blender_bbox=dict(x=[round(min(xs), 5), round(max(xs), 5)],
                          y=[round(min(ys), 5), round(max(ys), 5)],
                          z=[round(min(zs), 5), round(max(zs), 5)]),
        feet_z_mm=round(min(zs) * 1000.0, 3),
        origin_reference=ref_label,
        origin_offset_xy_mm=[round(ox * 1000.0, 2), round(oy * 1000.0, 2)],
        origin_tolerance_mm=round(origin_tol * 1000.0, 2),
        origin_ok=origin_ok,
        dropped_weight_verts=len(dropped),
        dropped_weight_worst=(round(max(d[1] for d in dropped), 4) if dropped else 0.0),
        dropped_weight_detail=dropped[:12],
    )
    facts.update(extra)
    return b, arm, facts


def write_glb(b, arm, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.ops.object.select_all(action='DESELECT')
    for o in (arm, b.obj):
        o.hide_viewport = False
        o.hide_set(False)
        o.select_set(True)
    bpy.context.view_layer.objects.active = arm
    bpy.context.view_layer.update()
    bpy.ops.export_scene.gltf(
        filepath=path, export_format='GLB', use_selection=True, export_yup=True,
        export_apply=False, export_materials='EXPORT', export_image_format='AUTO',
        # HANDOFF 2.2: no actions in a unit GLB.  `use_selection` limits OBJECTS,
        # not actions (the horse GLB trap), so animation is switched off at the
        # source AND the written file is asserted to carry no `animations` block.
        export_animations=False, export_morph=False,
        export_skins=True, export_def_bones=False,
        export_rest_position_armature=True,
        # measured 2026-08-25: BYTE_COLOR does not survive, FLOAT_COLOR does, and
        # `export_all_vertex_colors` would add COLOR_1..n.
        export_vertex_color='ACTIVE', export_all_vertex_colors=False,
    )
    return os.path.getsize(path)


# --------------------------------------------------------------- verify ---

def verify(t, b, path, canon, facts):
    """A fresh reimport AND a raw parse of the GLB's own accessors."""
    rows = []

    def chk(n, ok, v):
        rows.append((n, bool(ok), str(v)))

    js, bin_ = X.read_glb(path)
    chk("no `animations` block in the GLB", not js.get("animations"),
        len(js.get("animations", [])))
    chk("exactly 1 mesh", len(js.get("meshes", [])) == 1, len(js.get("meshes", [])))
    chk("exactly 1 primitive (one surface, one draw call)",
        len(js["meshes"][0]["primitives"]) == 1, len(js["meshes"][0]["primitives"]))
    chk("exactly 1 material", len(js.get("materials", [])) == 1,
        len(js.get("materials", [])))
    chk("exactly 1 skin", len(js.get("skins", [])) == 1, len(js.get("skins", [])))
    chk("skin joints == canonical bone count",
        len(js["skins"][0]["joints"]) == len(canon),
        "%d vs %d" % (len(js["skins"][0]["joints"]), len(canon)))

    prim = js["meshes"][0]["primitives"][0]
    pos = X.accessor(js, bin_, prim["attributes"]["POSITION"], normalize=False)
    idx = X.accessor(js, bin_, prim["indices"], normalize=False)
    tris = len(idx) // 3
    chk("tri count == source merge", tris == sum(len(p[1]) - 2 for p in b.polys),
        "%d vs %d" % (tris, sum(len(p[1]) - 2 for p in b.polys)))
    chk("COLOR_0 present", "COLOR_0" in prim["attributes"],
        sorted(prim["attributes"]))
    col = X.accessor(js, bin_, prim["attributes"]["COLOR_0"])
    chk("COLOR_0 covers every vertex", len(col) == len(pos),
        "%d of %d" % (len(col), len(pos)))

    # COLOR_0 fidelity, matched to the intended payload BY POSITION.
    want = {}
    for i, v in enumerate(b.verts):
        want.setdefault((round(v.x, 4), round(v.z, 4), round(-v.y, 4)),
                        []).append(b.color0[i])
    worst_c, unmatched, bad_idx, worst_w = 0.0, 0, 0, 0.0
    for p, c in zip(pos, col):
        key = (round(p[0], 4), round(p[1], 4), round(p[2], 4))
        cands = want.get(key)
        if not cands:
            unmatched += 1
            continue
        worst_c = max(worst_c, min(max(abs(a - bq) for a, bq in zip(c, w))
                                   for w in cands))
        i0, i1 = int(c[0] * 255 + 0.5), int(c[2] * 255 + 0.5)
        if i0 >= len(canon) or i1 >= len(canon):
            bad_idx += 1
        worst_w = max(worst_w, abs(c[1] + c[3] - 1.0))
    chk("every GLB vertex matched a source vertex by position", unmatched == 0, unmatched)
    chk("COLOR_0 round-trip error < 1e-4", worst_c < 1e-4, "%.3e" % worst_c)
    chk("every packed bone index inside the canonical rig", bad_idx == 0, bad_idx)
    chk("w0 + w1 == 1 on every vertex", worst_w < 5e-5, "%.3e" % worst_w)

    ys = [p[1] for p in pos]
    xs = [p[0] for p in pos]
    zs = [p[2] for p in pos]
    chk("feet at glTF y = 0 (within 2 mm)", abs(min(ys)) < 0.002,
        "%.4f m" % min(ys))
    # ORIGIN = GROUND CENTRE, and the instrument matters.  The whole-bbox centre
    # is NOT it: the archer's longbow reaches 0.9 m to one side and drags the
    # bbox centre 261 mm off a figure whose feet are dead centre.  Measure the
    # horizontal centroid of what is actually ON THE GROUND -- the lowest 5 % of
    # the figure's height.
    # The origin semantics are gated in `build_one`, where the part structure is
    # still known.  What is gated HERE is that the GLB really is the Blender
    # world with the Y-up swap on it -- i.e. that the two live in one space, which
    # is the premise the VAT bake stands on.
    bx = [v.x for v in b.verts]
    by = [v.y for v in b.verts]
    bz = [v.z for v in b.verts]
    want = ((min(bx), max(bx)), (min(bz), max(bz)), (-max(by), -min(by)))
    got = ((min(xs), max(xs)), (min(ys), max(ys)), (min(zs), max(zs)))
    dev = max(abs(a - c) for wa, ga in zip(want, got) for a, c in zip(wa, ga))
    chk("GLB space == Blender world with (x, z, -y) applied", dev < 1e-4,
        "worst axis deviation %.2e m" % dev)
    chk("origin at ground centre (measured on the %s)" % facts["origin_reference"],
        facts["origin_ok"],
        "x %.1f mm  y %.1f mm  (tol %.1f mm = 60 mm x armature scale)"
        % (facts["origin_offset_xy_mm"][0], facts["origin_offset_xy_mm"][1],
           facts["origin_tolerance_mm"]))

    imgs = X.glb_images(js, bin_)
    chk("exactly 1 embedded image", len(imgs) == 1, [(i[0], i[2]) for i in imgs])
    over = [(i[0], i[2]) for i in imgs if i[2] > X.TEXTURE_BUDGET]
    chk("no embedded image over 1 MB (texture budget law)", not over,
        "%d B" % (imgs[0][2] if imgs else 0))

    # ---- and now the importer's own opinion, in a factory-fresh scene -----
    bpy.ops.wm.read_homefile(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=path)
    # The glTF IMPORTER spawns a stray `Icosphere` as a bone display shape.  It
    # is viewport furniture and is in no exported file -- a validator must name
    # it, not trip over it (global lessons ledger).  Proved here rather than
    # assumed: it must not be in the GLB's own mesh list, which is asserted to be
    # exactly 1 above.
    ghosts = [o for o in bpy.data.objects
              if o.type == 'MESH' and o.name.split(".")[0] == "Icosphere"]
    meshes = [o for o in bpy.data.objects if o.type == 'MESH' and o not in ghosts]
    arms = [o for o in bpy.data.objects if o.type == 'ARMATURE']
    chk("reimport: only the importer's known Icosphere bone-shape ghost",
        len(ghosts) <= 1, [o.name for o in ghosts])
    chk("reimport: 1 mesh object", len(meshes) == 1, [o.name for o in meshes])
    chk("reimport: 1 armature", len(arms) == 1, [o.name for o in arms])
    chk("reimport: 0 actions", len(bpy.data.actions) == 0,
        sorted(a.name for a in bpy.data.actions))
    if arms:
        chk("reimport: bone count", len(arms[0].data.bones) == len(canon),
            len(arms[0].data.bones))
    if meshes:
        me = meshes[0].data
        chk("reimport: 1 material", len(me.materials) == 1,
            [m.name for m in me.materials])
        chk("reimport: has a colour attribute",
            len(me.color_attributes) >= 1,
            [(c.name, c.data_type) for c in me.color_attributes])
        chk("reimport: has UVs", len(me.uv_layers) == 1,
            [u.name for u in me.uv_layers])

    facts = dict(glb_bytes=os.path.getsize(path), glb_tris=tris, glb_verts=len(pos),
                 embedded_image_bytes=imgs[0][2] if imgs else 0,
                 embedded_image_mime=imgs[0][1] if imgs else None,
                 color0_roundtrip_err=worst_c,
                 gltf_bbox=dict(x=[round(min(xs), 5), round(max(xs), 5)],
                                y=[round(min(ys), 5), round(max(ys), 5)],
                                z=[round(min(zs), 5), round(max(zs), 5)]))
    return all(r[1] for r in rows), rows, facts


# ----------------------------------------------------------------- main ---

def main(argv=None):
    if argv is None:
        argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    cmd = argv[0] if argv else "export"
    apply_ = "--apply" in argv
    only = [a for a in argv[1:] if not a.startswith("--")]

    if cmd == "list":
        for t in TARGETS:
            print("%-26s %-10s %-20s t%d  %s  %s" % (
                t["key"], t["race"], t["unit_id"], t["tier"],
                "MOUNT" if t["mount"] else "foot ", t["config"]))
        return 0

    if cmd == "manifest":
        # MANIFEST-ONLY RE-EMIT.  Re-runs the cap gate and rebuilds
        # manifest.json + manifest_notes.json from the EXPORT_REPORT already on
        # disk, without opening a single blend.
        #
        # THE CASE IT WAS BUILT FOR, same day it was built: three Tegnar t3 GLBs
        # shipped withheld because `tegnar_footband_regiment.tres` capped at 2;
        # the engine window raised the cap to 3 and the ONLY correct action is to
        # re-emit.  Re-exporting 75 meshes to change one boolean would be the
        # slow way to risk a byte-proven delivery for nothing.
        #
        # `withhold_from_manifest` is deliberately re-resolved from the CURRENT
        # table rather than trusted from the stored row -- the stored row records
        # what was true when the GLB was written, and the whole point here is
        # that it is no longer true.
        outdir = EXPORT_DIR if apply_ else os.path.join(
            os.environ.get("TEMP", "."), "bp_export_dry")
        rp = os.path.join(outdir, "EXPORT_REPORT.json")
        assert os.path.exists(rp), (
            "no EXPORT_REPORT.json at %s -- there is nothing to emit a manifest "
            "FROM.  Run `export --apply` first." % rp)
        with open(rp) as f:
            report = json.load(f)
        cap_rows, cap_bad, cap_unmatched = T.check_caps()
        print("MODE: %s   ->  %s" % ("APPLY" if apply_ else "DRY RUN", outdir))
        print("cap gate: %d unit ids, %d violation(s), %d unmatched id(s) %s"
              % (len(cap_rows), len(cap_bad), len(cap_unmatched), cap_unmatched))
        assert not cap_bad, "TIER-CEILING / FACTION VIOLATION: %s" % cap_bad
        table = {t["key"]: t for t in TARGETS}
        passing, refreshed = [], []
        for r in report.get("results", []):
            if r["status"] != "PASS":
                continue
            cur = table.get(r["key"])
            if cur is not None:
                was = bool(r["target"].get("withhold_from_manifest"))
                now = bool(cur.get("withhold_from_manifest"))
                if was != now:
                    refreshed.append((r["key"], was, now))
                r["target"]["withhold_from_manifest"] = now
                r["target"]["note"] = cur.get("note", r["target"].get("note", ""))
            passing.append(r)
        for k, was, now in refreshed:
            print("   %s: withheld %s -> %s" % (k, was, now))
        report["cap_gate"] = dict(
            rows=[dict(unit_id=r[0], highest_tier_emitted=r[1], balance_cap=r[2],
                       faction=r[3], verdict=r[4]) for r in cap_rows],
            violations=cap_bad, unmatched_ids=cap_unmatched)
        report["manifest_reemitted"] = datetime.datetime.now().isoformat(
            timespec="seconds")
        with open(rp, "w") as f:
            json.dump(report, f, indent=1)
        write_manifest(passing, outdir)
        inman = sum(1 for r in passing
                    if not r["target"].get("withhold_from_manifest"))
        print("re-emitted from %d passing row(s): %d in the manifest, %d withheld"
              % (len(passing), inman, len(passing) - inman))
        return 0

    # THE CAP GATE RUNS BEFORE ANY GEOMETRY.  `resolve_leader` derives a unit's
    # art cap from manifest presence, so a row above the regiment's
    # `equipment_tier_cap` promotes its leaders into an illegal tier.  Cheap,
    # deterministic, and it refuses the whole run rather than shipping one.
    cap_rows, cap_bad, cap_unmatched = T.check_caps()
    print("cap gate: %d unit ids, %d violation(s), %d unmatched id(s) %s"
          % (len(cap_rows), len(cap_bad), len(cap_unmatched), cap_unmatched))
    assert not cap_bad, "TIER-CEILING / FACTION VIOLATION: %s" % cap_bad

    targets = [t for t in TARGETS if not only or t["key"] in only]
    assert targets, "no target matched %r" % only

    outdir = EXPORT_DIR if apply_ else os.path.join(
        os.environ.get("TEMP", "."), "bp_export_dry")
    print("MODE: %s   ->  %s" % ("APPLY" if apply_ else "DRY RUN", outdir))

    blends = {}
    for t in targets:
        cfg = L.load_config(os.path.join(CONFIG_DIR, t["config"])) if t.get("config") else {}
        if t.get("objects"):
            # TEGNAR TIER SETS.  Nine object sets, one config.  The set replaces
            # the config's own object list on an IN-MEMORY copy; no config file is
            # written and the base config's rig, sheet and anim map are kept.
            cfg = dict(cfg)
            cfg["body"] = t["objects"][0]
            cfg["extra_meshes"] = list(t["objects"][1:])
            for k in ("helm", "gear_import", "gear", "weapons", "armour"):
                cfg.pop(k, None)
        t["_cfg"] = cfg
        t["_blend"] = os.path.join(ROOT, t.get("blend") or cfg["blend"])
        blends[t["_blend"]] = None
    before = {p: X.hash_file(p) for p in blends}

    results = []
    for i, t in enumerate(targets):
        print("\n=== [%d/%d] %s   (%s)"
              % (i + 1, len(targets), t["key"], os.path.basename(t["_blend"])))
        bpy.ops.wm.open_mainfile(filepath=t["_blend"])
        b, arm, facts = build_one(t, t["_cfg"])
        print("   merged %d verts / %d tris / %d bones, atlas %dx%d %.0f kB, "
              "rest-bind err %.4f mm"
              % (facts["verts"], facts["tris"], facts["bones"],
                 facts["atlas"]["width"], facts["atlas"]["height"],
                 facts["atlas"]["png_bytes"] / 1e3, facts["rest_bind_error_mm"]))
        if facts["dropped_weight_verts"]:
            print("   2-BONE DROP: %d verts lose >%.2f of their weight, worst %.3f"
                  % (facts["dropped_weight_verts"], X.DROPPED_WEIGHT_LIMIT,
                     facts["dropped_weight_worst"]))
        path = os.path.join(outdir, RACE_DIR[t["race"]], t["key"] + ".glb")
        canon = list(b.canon)
        sz = write_glb(b, arm, path)
        ok, rows, vfacts = verify(t, b, path, canon, facts)
        for n, p, v in rows:
            print("   [%s] %-52s %s" % ("PASS" if p else "FAIL", n, v))
        facts.update(vfacts)
        facts["glb"] = path
        facts["bone_order"] = canon
        results.append(dict(key=t["key"], status="PASS" if ok else "FAIL",
                            target={k: v for k, v in t.items()
                                    if not k.startswith("_")},
                            facts=facts,
                            checks=[dict(name=n, passed=p, value=v) for n, p, v in rows]))

    bpy.ops.wm.read_homefile(use_empty=True)
    bad = [p for p, h in before.items() if X.hash_file(p) != h]
    assert not bad, "SOURCE BLEND(S) MODIFIED -- refusing to report success: %s" % bad
    print("\nsource integrity: %d blend(s) byte-unchanged" % len(before))

    ok_all = all(r["status"] == "PASS" for r in results)
    report = dict(
        generated=datetime.datetime.now().isoformat(timespec="seconds"),
        mode="apply" if apply_ else "dry",
        blender=bpy.app.version_string,
        source_blends={os.path.relpath(p, ROOT).replace("\\", "/"): h
                       for p, h in before.items()},
        source_integrity="byte-unchanged",
        results=results)
    rp = os.path.join(outdir, "EXPORT_REPORT.json")
    os.makedirs(outdir, exist_ok=True)
    # MERGE by key.  A single-target re-run must not wipe the other four
    # units' rows out of the report -- it did exactly that once, and the report
    # then said the delivery was one GLB.
    if os.path.exists(rp):
        try:
            with open(rp) as f:
                prev = json.load(f)
        except ValueError:
            prev = {}
        old = {r["key"]: r for r in prev.get("results", [])}
        for r in results:
            old[r["key"]] = r
        report["results"] = [old[k] for k in sorted(old)]
        if "vat" in prev:
            report["vat"] = prev["vat"]
    report["partial_run"] = len(targets) != len(TARGETS)
    report["cap_gate"] = dict(
        rows=[dict(unit_id=r[0], highest_tier_emitted=r[1], balance_cap=r[2],
                   faction=r[3], verdict=r[4]) for r in cap_rows],
        violations=cap_bad, unmatched_ids=cap_unmatched)
    with open(rp, "w") as f:
        json.dump(report, f, indent=1)
    print("report: %s" % rp)

    # THE MANIFEST IS EMITTED FROM THE WHOLE REPORT, NOT FROM THIS RUN.
    # Previously it was written only when all 5 targets ran and all 5 passed,
    # which on a 72-row wave means one bad row silently deletes 71 good ones from
    # the game.  The roster window's ruling (2026-08-25) is the opposite: "the
    # engine window wires against honest partial manifests, never padded ones."
    # So: every PASSING row that the merged report knows about goes in, every
    # FAILING or never-run row is named in `manifest_notes.holes`, and the notes
    # say plainly how complete the delivery is.
    passing = [r for r in report["results"] if r["status"] == "PASS"]
    write_manifest(passing, outdir)
    inman = sum(1 for r in passing
                if not r["target"].get("withhold_from_manifest"))
    print("\n%d/%d exported and verified clean this run  "
          "(%d of %d table rows in the manifest, %d withheld, %d missing)"
          % (sum(1 for r in results if r["status"] == "PASS"), len(results),
             inman, len(TARGETS), len(passing) - inman,
             len(TARGETS) - len(passing)))
    return 0 if ok_all else 1


def siege_patches():
    """Every `SIEGE_EXPORT_REPORT.json` under `export/siege/*/`, folded in.

    Engine-agreed 2026-08-25: the siege pass publishes a `manifest_patch` block
    and THE EMITTER OWNS THE MERGE -- `manifest.json` is emitted, never
    hand-edited, so a siege entry that is pasted in by hand is deleted by the
    next export run.  A patch may only add `engine_glb` (and the race/mount keys
    that come with a new unit row); it may not touch a `models` table, and that
    is asserted rather than trusted."""
    out, sources = {}, []
    if not os.path.isdir(SIEGE_DIR):
        return out, sources
    for race in sorted(os.listdir(SIEGE_DIR)):
        p = os.path.join(SIEGE_DIR, race, "SIEGE_EXPORT_REPORT.json")
        if not os.path.exists(p):
            continue
        with open(p) as f:
            doc = json.load(f)
        patch = (doc.get("manifest_patch") or {}).get("units") or {}
        for uid, row in patch.items():
            assert "models" not in row, (
                "%s: a siege patch may not carry a `models` table (%s)" % (p, uid))
            assert row.get("engine_glb"), (
                "%s: siege patch row %r has no engine_glb" % (p, uid))
            out[uid] = dict(row)
        sources.append(dict(report=os.path.relpath(p, ROOT).replace("\\", "/"),
                            units=sorted(patch), verified=bool(doc.get("verified"))))
    return out, sources


def write_manifest(results, outdir):
    """`manifest.json` is PINNED to the shape documented at the top of
    `battle_system/rendering/unit_model_resolver.gd` (read-only; confirmed by
    reading it, not by taking the message's word for it).  It contains the
    `units` block and NOTHING ELSE, so a strict reader cannot trip on an extra
    key; every fact this window wants to publish goes in `manifest_notes.json`
    beside it.

    THE LEADER RULE IS A CONSTRAINT ON WHAT WE MAY EMIT.  `resolve_leader`
    derives a unit's art cap as the HIGHEST TIER PRESENT here, so emitting a tier
    above the unit's balance cap silently promotes its leaders into it.  Every
    row is gated against the regiment resource's own `equipment_tier_cap` before
    a single mesh is built (`export_targets.check_caps`), and three delivered
    Tegnar t3 GLBs are deliberately WITHHELD from this file for that reason --
    `manifest_notes.withheld` says why and what one line admits them."""
    units = {}
    for r in results:
        t, f = r["target"], r["facts"]
        if t.get("withhold_from_manifest"):
            continue
        u = units.setdefault(t["unit_id"], dict(
            race=t["race"], armature_scale=f["armature_scale"],
            mount=bool(t["mount"]), models={}))
        key = "%s_t%d%s" % (t["unit_id"], t["tier"],
                            ("_" + t["variant"]) if t["variant"] else "")
        assert key == t["key"], "runtime key %r != export key %r" % (key, t["key"])
        assert u["mount"] == bool(t["mount"]), (
            "%s mixes mounted and foot models in one manifest entry" % t["unit_id"])
        u["models"][key] = "res://assets/models/units/export/%s/%s.glb" % (
            RACE_DIR[t["race"]], t["key"])
        # `engine_glb` is siege-engine-only and is OMITTED elsewhere by contract.

    patches, patch_src = siege_patches()
    for uid, row in patches.items():
        u = units.setdefault(uid, dict(race=row.get("race", ""),
                                       armature_scale=1.0,
                                       mount=bool(row.get("mount", False)),
                                       models={}))
        u["engine_glb"] = row["engine_glb"]

    p = os.path.join(outdir, "manifest.json")
    with open(p, "w") as f:
        json.dump(dict(units=units), f, indent=1)
    print("manifest: %s  (%d units, %d models, %d siege engines)"
          % (p, len(units), sum(len(u["models"]) for u in units.values()),
             len(patches)))

    notes = dict(
        generated=datetime.datetime.now().isoformat(timespec="seconds"),
        contract="production/GLB_EXPORT_HANDOFF_2026-08-24.md",
        generator="tools/blender/units/export_glb.py -- export --apply",
        note=("Companion to manifest.json, which is pinned to the resolver's "
              "schema and carries no extra keys.  EMITTED, never hand-edited."),
        conventions=dict(
            gltf_up="+Y", gltf_forward="+Z",
            blender_up="+Z", blender_forward="-Y",
            origin="ground centre, feet at y=0 in the GLB",
            color0_layout=dict(
                r="bone index 0 / 255", g="weight 0", b="bone index 1 / 255",
                a="weight 1",
                decode="int(COLOR.r*255.0+0.5), int(COLOR.b*255.0+0.5)",
                CONFLICT=("HANDOFF section 2.4 is the layout that SHIPPED. "
                          "`war_room/analysis/d1_godot_specialist.md` section 2.2 "
                          "publishes a DIFFERENT packing (r=idx0, g=idx1, b=w0) "
                          "and its shader snippet decodes that one. The two "
                          "cannot both be right; the handoff is the contract, so "
                          "the handoff won. Read the layout from HERE, not from "
                          "that snippet.")),
            bone_index_space=("index into `bone_order` in the unit's VAT "
                              "manifest, NOT the GLB's JOINTS_0 order"),
            scale_baked_into_vertices=True,
            scale_note=("MEASURED, and it contradicts handoff rule 2.6: for a "
                        "SKINNED mesh glTF ignores the node transform, so "
                        "Blender bakes the armature object's scale AND rotation "
                        "into the exported vertex data. A consumer that takes "
                        "the bare ArrayMesh (which a MultiMesh does) must NOT "
                        "apply `armature_scale` again -- it is already in the "
                        "geometry. Humans are 1.0 so nothing bites this wave; "
                        "goblin 0.70 and Tegnar 1.6256 would."),
            surfaces=("ONE material and ONE embedded image per GLB, so one "
                      "MultiMesh is one draw call. Flat armour/mount colours and "
                      "the weapon atlas are composed into the unit's own atlas at "
                      "export time; no source sheet is touched."),
        ),
        models={r["target"]["key"]: dict(
            unit_id=r["target"]["unit_id"], tier=r["target"]["tier"],
            variant=r["target"]["variant"] or "a",
            display=r["target"]["display"], source_config=r["target"]["config"],
            vat="vat/%s_vat.json" % r["target"]["vat"],
            mount=bool(r["target"]["mount"]),
            bones=r["facts"]["bones"], tris=r["facts"]["tris"],
            verts=r["facts"]["verts"],
            glb_bytes=r["facts"]["glb_bytes"],
            embedded_image_bytes=r["facts"]["embedded_image_bytes"],
            armature_scale=r["facts"]["armature_scale"],
            rest_signature=r["facts"]["rest_signature"],
            in_manifest=not r["target"].get("withhold_from_manifest", False),
            note=r["target"].get("note", ""))
            for r in results})

    # ---- honesty block: what is NOT in the manifest, and why -----------------
    done = {r["target"]["key"] for r in results}
    notes["delivery"] = dict(
        targets_in_table=len(TARGETS),
        exported_and_passing=len(results),
        in_manifest=sum(1 for r in results
                        if not r["target"].get("withhold_from_manifest")),
        complete=len(done) == len(TARGETS))
    notes["holes"] = dict(
        note=("Rows in the target table that are NOT in manifest.json.  A hole is "
              "an invisible unit at runtime (the resolver returns \"\" and the "
              "sprite fallback no longer exists), so it is named here rather than "
              "papered over with another unit's art."),
        failed_or_not_run=sorted(
            t["key"] for t in TARGETS
            if t["key"] not in done and not t.get("withhold_from_manifest")),
        withheld=[dict(key=t["key"], unit_id=t["unit_id"], tier=t["tier"],
                       reason=t.get("note", ""))
                  for t in TARGETS if t.get("withhold_from_manifest")])
    notes["withheld_detail"] = (
        "tegnar_footband_t3[_b|_c] SHIP AS GLBs and are held out of manifest.json. "
        "`tegnar_footband_regiment.tres` carries equipment_tier_cap = 2, while "
        "war_room/synthesis.md II-d's footband row says the t1-t3 foot bodies are "
        "its art and its own header says 'cap 3 everywhere'.  The decree disagrees "
        "with itself; the .tres is what the engine balances against and "
        "resolve_leader reads the cap off THIS file, so admitting t3 would promote "
        "footband leaders into a tier the balance data forbids.  Raise the cap to "
        "3 and re-run the exporter -- the GLBs are already on disk.")
    notes["id_conflicts"] = dict(
        note=("unit_ids emitted here that have no <id>_regiment.tres.  MEASURED "
              "against battle_system/data/regiments/, not assumed."),
        ids=T.UNMATCHED_IDS)
    notes["tier_coverage"] = dict(
        note=("delivered art vs the regiment's balance cap.  Where gap > 0 a "
              "REFITTED regiment resolves to \"\" -- resolve() has no clamp to "
              "the highest delivered tier, and the sprite fallback is dead.  "
              "Published as data for the engine window; nothing is padded to "
              "hide it."),
        units=T.coverage())
    notes["siege"] = dict(
        note=("engine_glb rows folded in from each SIEGE_EXPORT_REPORT.json's "
              "manifest_patch block by the emitter (engine-agreed 2026-08-25)."),
        sources=patch_src, units=sorted(patches))
    # REBUILT FROM THE REPORT, not from module state.  These records used to come
    # only from `X.RIDING_POSE_*`, which are populated by OPENING BLENDS -- so a
    # manifest-only re-emit, which opens none, silently dropped them from the
    # notes.  Every auto-cavalry row already carries its own record in
    # `facts.riding_pose`, so the notes are rebuilt from there and the module
    # globals are merged in only for rows that predate the field (the knight).
    checked, applied = [], []
    for r in results:
        rp = r["facts"].get("riding_pose")
        if not rp:
            continue
        (applied if "APPLIED" in str(rp.get("mode", "")) else checked).append(rp)
    seen = {(d.get("rider"), d.get("mode")) for d in checked + applied}
    for d in X.RIDING_POSE_CHECKED:
        if (d.get("rider"), d.get("mode")) not in seen:
            checked.append(d)
    for d in X.RIDING_POSE_APPLIED:
        if (d.get("rider"), d.get("mode")) not in seen:
            applied.append(d)
    if checked:
        notes["riding_pose_as_opened"] = checked
    if applied:
        notes["riding_pose_applied"] = applied
    notes["riding_pose_note"] = (
        "`as_opened` = the pose was MEASURED in the blend and not written (the "
        "five race cavalry blends, worst |dq| 0.000000).  `applied` = the blend "
        "predates the riding-pose wiring and the locked master was put back ON "
        "THE COPY.  MEASURED 2026-08-25: all five human cavalry blends are in the "
        "second state, reading rein elbow 179.0845 deg against his 125.2854 with "
        "worst |dq| 0.828276 on mixamorig:LeftForeArm -- identical on all five, "
        "because all five were saved the day before he placed it.")
    with open(os.path.join(outdir, "manifest_notes.json"), "w") as f:
        json.dump(notes, f, indent=1)


if __name__ == "__main__":
    sys.exit(main())
