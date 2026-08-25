"""VERIFY THE ARMY LIBRARIES FROM DISK, the way a consumer opens them.

    blender -b --factory-startup --python verify_army_libraries.py -- [--race R]

Re-opens every `<race>_army_library.blend` that was built, re-measures it, and
checks it against `production/army_library_<race>_manifest.json`.  It shares
`army_library_lib` with the builder for the DEFINITIONS (what an AABB is, what a
mesh hash is) and shares nothing else -- in particular the tri accounting is
computed INDEPENDENTLY, by re-opening each source blend and summing the config's
own object list, so a figure that got appended twice has to disagree with a
number that was never derived from it.

WHY THE SPOT-CHECK IS THE INTERESTING GATE.  The library shares mesh datablocks
with its sources by construction, so "the figure's tri count equals the source
mesh's tri count" is true whatever happened -- a clean answer for the wrong
reason, which is the most expensive kind.  The check that can actually fail is
WHOLE-MAN: the number of OBJECTS in the figure's collection against the number
the config names, and the SUM of their tris against the sum of the config's
objects' tris measured in a separate Blender session on the source file.
"""
import argparse
import json
import os
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import army_library_lib as A                                          # noqa: E402
import army_library_roster as R                                       # noqa: E402
import build_army_libraries as B                                      # noqa: E402
import export_lib as E                                                # noqa: E402

PRODUCTION = os.path.join(R.ROOT, "production")
SPOT_CHECKS = 3


def manifest(race):
    p = os.path.join(PRODUCTION, "army_library_%s_manifest.json" % race)
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def collection_tree(coll, depth=0):
    out = {coll.name: sorted(o.name for o in coll.objects)}
    for c in sorted(coll.children, key=lambda x: x.name):
        out.update(collection_tree(c, depth + 1))
    return out


def read_library(race):
    """Open the library and take every number the manifest claims."""
    path = R.library_path(race)
    bpy.ops.wm.open_mainfile(filepath=path)
    root = bpy.data.collections.get("%s_army_library" % race)
    assert root is not None, "%s has no root collection" % path
    facts = dict(path=path, bytes=os.path.getsize(path))
    facts["collections"] = collection_tree(root)
    facts["actions"] = sorted(a.name for a in bpy.data.actions)
    facts["actions_without_fake_user"] = sorted(a.name for a in bpy.data.actions
                                                if not a.use_fake_user)
    facts["materials"] = sorted(m.name for m in bpy.data.materials)
    facts["images"] = sorted([im.name, im.size[0], im.size[1]]
                             for im in bpy.data.images if im.size[0])
    facts["objects"] = len(bpy.data.objects)
    facts["meshes"] = len(bpy.data.meshes)
    facts["armatures"] = len(bpy.data.armatures)
    dupes = [d.name for coll in (bpy.data.materials, bpy.data.images,
                                 bpy.data.actions, bpy.data.meshes,
                                 bpy.data.armatures, bpy.data.objects)
             for d in coll if A.is_dupe_name(d.name)]
    facts["duplicate_named_datablocks"] = sorted(
        n for n in dupes if A.dedupe_stem(n) not in B.KEEP_SOURCE_NAMES)

    # ---- per figure, from the collection tree ---------------------------
    figs = {}
    for fig in R.figures(race):
        c = bpy.data.collections.get(fig["key"])
        assert c is not None, "%s: no collection %r in the library" % (race, fig["key"])
        objs = list(c.objects)
        meshes = [o for o in objs if o.type == 'MESH']
        arms = [o for o in objs if o.type == 'ARMATURE']
        lo, hi = A.evaluated_aabb(objs)
        figs[fig["key"]] = dict(objects=len(objs), meshes=len(meshes),
                                armatures=len(arms),
                                object_names=sorted(o.name for o in objs),
                                tris=sum(A.tri_count(o.data) for o in meshes),
                                aabb=[[round(x, 5) for x in lo],
                                      [round(x, 5) for x in hi]],
                                min_z=round(lo[2], 5))
    facts["figures"] = figs

    # ---- AABB overlaps, recomputed --------------------------------------
    keys = sorted(figs)
    hits = []
    for i in range(len(keys)):
        for j in range(i + 1, len(keys)):
            a, b = figs[keys[i]]["aabb"], figs[keys[j]]["aabb"]
            if A.boxes_overlap((a[0], a[1]), (b[0], b[1]), eps=1e-6):
                hits.append([keys[i], keys[j]])
    facts["aabb_overlaps"] = hits

    # ---- the cavalry pose gate, re-measured from disk --------------------
    pose = []
    for fig in R.figures(race):
        if fig["kind"] != "cavalry":
            continue
        rig = bpy.data.objects["%s__rider_rig" % fig["key"]]
        rec = dict(figure=fig["key"])
        try:
            rec.update(E.check_riding_pose(rig, fig["key"]))
            rec["result"] = "PASS"
        except AssertionError as ex:
            rec["result"] = "FAIL"
            rec["detail"] = str(ex)
        pose.append(rec)
    facts["riding_pose"] = pose
    return facts


def spot_check_keys(race):
    figs = sorted(R.figures(race), key=lambda f: f["key"])
    if len(figs) <= SPOT_CHECKS:
        return [f["key"] for f in figs]
    idx = [0, len(figs) // 2, len(figs) - 1]
    return [figs[i]["key"] for i in idx]


def source_truth(race, keys):
    """Open each SOURCE blend and count what the roster says the figure is made
    of -- objects and triangles -- with no reference to the library at all."""
    want = {f["key"]: f for f in R.figures(race) if f["key"] in keys}
    by_blend = {}
    for k, f in want.items():
        by_blend.setdefault(f["blend"], []).append(f)
    out = {}
    for rel, fs in sorted(by_blend.items()):
        bpy.ops.wm.open_mainfile(filepath=os.path.join(
            R.ROOT, rel.replace("/", os.sep)))
        for f in fs:
            if f["kind"] == "foot":
                cfg = B.load_config(f)
                names = B.resolved_objects(f, cfg)
                objs = [bpy.data.objects[n] for n in names]
                out[f["key"]] = dict(
                    source_meshes=len(objs),
                    source_objects=len(objs) + 1,          # + the rig
                    source_tris=sum(A.tri_count(o.data) for o in objs
                                    if o.type == 'MESH'),
                    names=sorted(names))
            else:
                m = bpy.data.objects[f["mount_armature"]]
                r = bpy.data.objects[f["rider_armature"]]
                objs = [o for o in bpy.data.objects
                        if o.type == 'MESH' and o.parent in (m, r)]
                out[f["key"]] = dict(
                    source_meshes=len(objs),
                    source_objects=len(objs) + 2,          # + both rigs
                    source_tris=sum(A.tri_count(o.data) for o in objs),
                    names=sorted(o.name for o in objs))
    return out


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--race", action="append", default=[])
    args = ap.parse_args(argv)
    races = []
    for r in args.race:
        races.extend(x.strip() for x in r.split(",") if x.strip())
    races = races or list(R.RACES)

    disk, truth, mans = {}, {}, {}
    for race in races:
        mans[race] = manifest(race)
        disk[race] = read_library(race)
        truth[race] = source_truth(race, spot_check_keys(race))

    fails = []
    report = {}
    print("=" * 78)
    print("ARMY LIBRARY VERIFICATION -- every file re-opened from disk")
    print("=" * 78)
    for race in races:
        d, m, t = disk[race], mans[race], truth[race]
        rows = []

        def chk(name, ok, detail=""):
            rows.append((name, "PASS" if ok else "FAIL", detail))
            if not ok:
                fails.append("%s: %s -- %s" % (race, name, detail))

        expect = R.figures(race)
        chk("figure count", len(d["figures"]) == len(expect),
            "%d in file vs %d in roster" % (len(d["figures"]), len(expect)))
        chk("figure objects match the build manifest",
            all(d["figures"][k]["object_names"] == m["figures"][k]["object_names"]
                for k in d["figures"]),
            "first mismatch: %s" % next((k for k in sorted(d["figures"])
                                         if d["figures"][k]["object_names"]
                                         != m["figures"][k]["object_names"]), "-"))
        chk("actions present with fake_user",
            not d["actions_without_fake_user"] and
            sorted(d["actions"]) == sorted(m["action_names"]),
            "no-fake-user: %s   count %d vs %d"
            % (d["actions_without_fake_user"], len(d["actions"]),
               len(m["action_names"])))
        chk("0 AABB overlaps", not d["aabb_overlaps"],
            "%d pairs: %s" % (len(d["aabb_overlaps"]), d["aabb_overlaps"][:4]))
        chk("materials deduplicated", d["materials"] == sorted(m["materials"]),
            "%d vs %d" % (len(d["materials"]), len(m["materials"])))
        chk("images deduplicated",
            [list(x) for x in d["images"]] == [list(x) for x in m["images"]],
            "%d vs %d" % (len(d["images"]), len(m["images"])))
        chk("no duplicate-named datablocks", not d["duplicate_named_datablocks"],
            str(d["duplicate_named_datablocks"][:6]))
        # EVERY rider must hold the locked seated pose IN THE SAVED FILE.  The
        # five race blends held it already; the nine human ones lost it in their
        # sources on 2026-08-22 and the build applied the exporter's own repair,
        # so from disk there is no such thing as a rider that only nearly sits.
        chk("cavalry seated pose (as-opened, |dq| <= 1e-4)",
            all(p["result"] == "PASS" for p in d["riding_pose"]),
            "; ".join("%s %s" % (p["figure"], p.get("detail", p["result"]))
                      for p in d["riding_pose"] if p["result"] != "PASS")
            or "%d riders, worst |dq| %.2e" % (
                len(d["riding_pose"]),
                max([p.get("worst_quat_delta", 0.0) for p in d["riding_pose"]] or [0.0])))
        # -- the independent whole-man accounting -------------------------
        spot = []
        for k, s in sorted(t.items()):
            f = d["figures"][k]
            ok = (f["objects"] == s["source_objects"] and f["tris"] == s["source_tris"])
            spot.append("%s %d objs/%d tris vs source %d/%d %s"
                        % (k, f["objects"], f["tris"], s["source_objects"],
                           s["source_tris"], "ok" if ok else "MISMATCH"))
            if not ok:
                fails.append("%s: whole-man accounting %s" % (race, spot[-1]))
        rows.append(("whole-man spot check (%d figures)" % len(t),
                     "PASS" if all("MISMATCH" not in s for s in spot) else "FAIL",
                     " | ".join(spot)))
        # ZSTD IS NOT BYTE-DETERMINISTIC HERE.  Three consecutive builds of the
        # same five libraries produce manifests that are identical in every one
        # of their several hundred fields EXCEPT `bytes`, which moves by -10 to
        # +37.  Gating on equality would turn a compressor's freedom into a red
        # light; 4 KB is far below any real content change (one figure is ~40 KB).
        chk("file size agrees with its build manifest (+-4 KB)",
            abs(d["bytes"] - m["bytes"]) < 4096,
            "%d vs %d" % (d["bytes"], m["bytes"]))

        print("\n%-14s %.3f MB  %d figures  %d objects  %d meshes  %d materials  "
              "%d images  %d actions"
              % (race, d["bytes"] / 1024.0 / 1024.0, len(d["figures"]),
                 d["objects"], d["meshes"], len(d["materials"]),
                 len(d["images"]), len(d["actions"])))
        for name, verdict, detail in rows:
            print("   %-42s %s  %s" % (name, verdict, detail if verdict == "FAIL"
                                       or name.startswith("whole-man") else ""))
        report[race] = dict(rows=rows, disk=d, spot=t)

    A.write_json(os.path.join(PRODUCTION, "army_library_verify_report.json"),
                 {r: dict(rows=[list(x) for x in v["rows"]],
                          figures=v["disk"]["figures"],
                          spot=v["spot"],
                          riding_pose=v["disk"]["riding_pose"],
                          collections=v["disk"]["collections"])
                  for r, v in report.items()})
    print("\nVERIFY %s" % ("PASS" if not fails else "FAIL"))
    for f in fails:
        print("   %s" % f)
    return 0 if not fails else 1


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    sys.exit(main(argv))
