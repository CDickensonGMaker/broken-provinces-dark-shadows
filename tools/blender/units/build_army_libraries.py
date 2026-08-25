"""BUILD THE PER-RACE ARMY LIBRARY BLENDS.  Idempotent, dry-run by default.

    blender -b --factory-startup --python build_army_libraries.py -- [--race R] [--apply]

`--race` may be given more than once or comma-joined; the default is all five.
Without `--apply` nothing is written: the plan is printed and every object the
roster names is CHECKED FOR EXISTENCE in its source blend by listing that
blend's object table, so a missing piece is a dry-run failure and not a
half-built file.

WHAT A LIBRARY IS
-----------------
    <race>_army_library.blend
      units/     <unit_id>/ <figure key>/  rig + every mesh, tiers in rung order
      cavalry/   <unit_id>/ <figure key>/  mount rig + rider rig + every mesh
      _fossils/  figures Caleb cut, kept browsable and clearly labelled

plus the race's whole derived clip set as fake-user actions, and its materials
and sheets deduplicated to one copy each.  Figures stand on a compact grid, one
ROW per unit id, rungs left to right.

NO SOURCE BLEND IS EVER OPENED FOR WRITING.  Every source is sha256'd before the
run and re-checked after it, and the run refuses to report success if one moved.
"""
import argparse
import hashlib
import json
import os
import sys
import time

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import army_library_lib as A                                          # noqa: E402
import army_library_roster as R                                       # noqa: E402
import export_lib as E                                                # noqa: E402

ROOT = R.ROOT
PRODUCTION = os.path.join(ROOT, "production")

#: stems whose `.00N` siblings are NOT copies of one another and must keep the
#: names their source gave them.  `Material` is Blender's default name: the human
#: horse arrived from its donor with `Material.003` and `Material.006` still on
#: it (the only mount in the project that is not on `mount_mat`), and those two
#: are a body and a second surface, 0.154 apart in base colour.
KEEP_SOURCE_NAMES = {
    "Material": ("Blender's default material name -- these are the Quaternius "
                 "horse's own untouched slots, not duplicates of each other. "
                 "Every other race's mount uses `mount_mat`; the human horse "
                 "never got renamed.  Reported, not renamed here."),
}


# ------------------------------------------------------------------ helpers ---

def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def abspath(rel):
    return os.path.join(ROOT, rel.replace("/", os.sep))


def unit_sort_key(f):
    return (f["group"], 0 if f["kind"] == "foot" else 1, f["unit_id"])


def figure_sort_key(f):
    return (99 if f["tier"] is None else f["tier"], f["variant"] or "", f["key"])


def resolved_objects(fig, cfg):
    """The object names a FOOT figure needs.  Tegnar rungs carry an explicit set
    (its ladder is an object set per rung, not a config file); everything else
    goes through `export_lib.resolve_names`, which is the exporter's own rule and
    is deliberately not re-derived here."""
    if fig.get("objects"):
        return list(fig["objects"])
    return E.resolve_names(cfg)


def load_config(fig):
    with open(os.path.join(R.CONFIG_DIR, fig["config"]), encoding="utf-8") as f:
        return json.load(f)


def new_collection(name):
    """`bpy.data.collections.new` SILENTLY RENAMES on a name clash.  A library
    whose collections are addressed by name has to refuse that, loudly, at the
    moment it happens -- not three tools later when `collections.get(key)` hands
    somebody a different collection that happens to be empty."""
    c = bpy.data.collections.new(name)
    assert c.name == name, (
        "collection %r already existed; Blender renamed the new one to %r"
        % (name, c.name))
    return c


# ---------------------------------------------------------------- dry run ---

def dry_run(races):
    print("=" * 78)
    print("ARMY LIBRARIES -- DRY RUN (nothing is written)")
    print("=" * 78)
    ok = True
    for race in races:
        figs = R.figures(race)
        blends = []
        for f in figs:
            if f["blend"] not in blends:
                blends.append(f["blend"])
        want = {}
        for f in figs:
            if f["kind"] != "foot":
                continue
            cfg = load_config(f)
            want.setdefault(f["blend"], set()).update(resolved_objects(f, cfg))
            want[f["blend"]].add(f["armature"])
        for f in figs:
            if f["kind"] == "cavalry":
                want.setdefault(f["blend"], set()).update(
                    {f["rider_armature"], f["mount_armature"]})
        units = sorted({f["unit_id"] for f in figs})
        print("\n%-14s %d figures  %d units  %d source blends"
              % (race, len(figs), len(units), len(blends)))
        for b in blends:
            p = abspath(b)
            if not os.path.exists(p):
                print("   MISSING BLEND %s" % b); ok = False; continue
            with bpy.data.libraries.load(p, link=False) as (src, _dst):
                have = set(src.objects)
                acts = list(src.actions)
            miss = sorted(want.get(b, set()) - have)
            print("   %-58s %3d objs %3d actions  %s"
                  % (os.path.basename(b), len(have), len(acts),
                     "ok" if not miss else "MISSING %s" % miss[:6]))
            if miss:
                ok = False
        for u in units:
            ks = sorted([f for f in figs if f["unit_id"] == u], key=figure_sort_key)
            print("      %-28s %2d : %s" % (u, len(ks), ", ".join(k["key"] for k in ks)))
    missing, extra, unexplained = R.check_against_export_targets()
    print("\ncross-check vs export_targets.py: %d shipping rows unmatched, "
          "%d library-only figures explained, %d unexplained"
          % (len(missing), len(extra), len(unexplained)))
    if missing or unexplained:
        ok = False
        print("   missing:", missing)
        print("   unexplained:", unexplained)
    print("\nDRY RUN %s" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


# ------------------------------------------------------------------ build ---

class RaceBuild(object):
    def __init__(self, race):
        self.race = race
        self.figs = sorted(R.figures(race), key=lambda f: (unit_sort_key(f),
                                                           figure_sort_key(f)))
        self.groups = sorted({f["group"] for f in self.figs})
        self.multi_group = len(self.groups) > 1
        self.rec = {}                 # figure key -> record
        self.notes = []
        self.source_tris = {}         # figure key -> tris measured in the SOURCE
        self.pose_gate = []
        self.dedupe = {}
        self.load_diff = []
        #: (datablock kind, session_uid) -> the source blend it arrived in.
        #: Keyed on `session_uid` because every dedupe pass RENAMES things and a
        #: name-keyed provenance map goes stale the moment it is useful.
        self.prov = {}

    # -- collections ---------------------------------------------------
    def unit_collection_name(self, f):
        """`<group>__<unit_id>`, ALWAYS -- including for single-group races.

        THE COLLISION THIS EXISTS TO KILL, and it was invisible until the
        verifier opened the file: a cavalry unit id IS its blend stem, so the
        unit collection `human_cavalry` and the figure collection `human_cavalry`
        inside it are the same name.  Blender does not refuse that -- it silently
        renames the second to `human_cavalry.001`, and `bpy.data.collections
        .get("human_cavalry")` then hands a consumer the UNIT collection, which
        holds no objects at all.  The build reported success; the file was
        unusable by name.  The group prefix cannot collide with a figure key
        because no figure key starts with `<group>__`, and `setup` now ASSERTS
        that every collection kept the name it asked for."""
        return "%s__%s" % (f["group"], f["unit_id"])

    def setup(self):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        sc = bpy.context.scene.collection
        self.root = bpy.data.collections.new("%s_army_library" % self.race)
        sc.children.link(self.root)
        self.units = bpy.data.collections.new("units")
        self.cav = bpy.data.collections.new("cavalry")
        self.root.children.link(self.units)
        self.root.children.link(self.cav)
        self.fossils = None
        self.unit_colls = {}
        for f in self.figs:
            nm = self.unit_collection_name(f)
            if f["key"] in R.FOSSILS:
                if self.fossils is None:
                    self.fossils = bpy.data.collections.new("_fossils")
                    self.root.children.link(self.fossils)
                parent = self.fossils
            else:
                parent = self.units if f["kind"] == "foot" else self.cav
            if (parent.name, nm) not in self.unit_colls:
                c = new_collection(nm)
                parent.children.link(c)
                self.unit_colls[(parent.name, nm)] = c
            fc = new_collection(f["key"])
            self.unit_colls[(parent.name, nm)].children.link(fc)
            self.rec[f["key"]] = dict(figure=f, collection=fc, objects=[])

    # -- one source blend ----------------------------------------------
    def load_blend(self, rel):
        """Load a source blend's object set and action set WHOLE into a scratch
        collection.  Whole, because a subset is what drags armatures in behind
        your back: with the whole set there is nothing left to drag."""
        p = abspath(rel)
        kinds = (("images", bpy.data.images), ("materials", bpy.data.materials),
                 ("meshes", bpy.data.meshes), ("armature_data", bpy.data.armatures),
                 ("actions", bpy.data.actions))
        seen = {k: {d.session_uid for d in c} for k, c in kinds}
        before_o = set(bpy.data.objects.keys())
        before_a = set(bpy.data.actions.keys())
        with bpy.data.libraries.load(p, link=False) as (src, dst):
            dst.objects = list(src.objects)
            dst.actions = list(src.actions)
        scratch = bpy.data.collections.new("__src")
        bpy.context.scene.collection.children.link(scratch)
        new_objs = [o for o in bpy.data.objects if o.name not in before_o]
        for o in new_objs:
            scratch.objects.link(o)
            o.hide_viewport = False
            o.hide_render = False
        new_acts = [a for a in bpy.data.actions if a.name not in before_a]
        for a in new_acts:
            a.use_fake_user = True
        order = len(self.load_diff)
        for k, c in kinds:
            for d in c:
                if d.session_uid not in seen[k]:
                    # `name` is the name the datablock has ON ARRIVAL, which is
                    # NOT always the name in the source file: a colliding
                    # `Material.003` is renamed by Blender to the lowest free
                    # `Material.00N`, i.e. `Material.001`.  Recording the arrival
                    # name AND the load order is what lets the dedupe keep the
                    # FIRST copy -- the one still wearing its real name -- rather
                    # than whichever copy sorts first alphabetically.
                    self.prov[(k, d.session_uid)] = dict(blend=rel, order=order,
                                                         name=d.name)
        bpy.context.view_layer.update()
        self.load_diff.append(dict(blend=rel, objects=len(new_objs),
                                   actions=len(new_acts)))
        return scratch, {o.name.split(".")[0] if o.name not in before_o else o.name: o
                         for o in new_objs}, new_objs

    def source_lookup(self, new_objs):
        """Map SOURCE object name -> loaded object.  A name that already existed
        in the file arrives as `name.001`; that only happens when two source
        blends of one race share an object name, and the map has to answer for
        the blend currently being read, not for whatever was loaded first."""
        m = {}
        for o in new_objs:
            m.setdefault(A.dedupe_stem(o.name), o)
            m[o.name] = o
        return m

    # -- figures -------------------------------------------------------
    def build_foot(self, f, look):
        cfg = load_config(f)
        src_arm = look[f["armature"]]
        names = resolved_objects(f, cfg)
        rig = A.copy_armature(src_arm, keep_pose=False)
        rig.name = "%s__rig" % f["key"]
        rig.location = Vector((0.0, 0.0, 0.0))
        A.relink(rig, self.rec[f["key"]]["collection"])
        objs = [rig]
        tris = 0
        for n in names:
            s = look.get(n)
            assert s is not None, "%s: %s not in %s" % (f["key"], n, f["blend"])
            t = A.copy_mesh_onto(s, rig, {src_arm: rig})
            t.name = "%s__%s" % (f["key"], n)
            A.relink(t, self.rec[f["key"]]["collection"])
            objs.append(t)
            tris += A.tri_count(t.data)
        self.rec[f["key"]]["objects"] = objs
        self.rec[f["key"]]["tris"] = tris
        self.rec[f["key"]]["source_objects"] = list(names)
        self.rec[f["key"]]["root"] = rig
        return objs

    def build_cavalry(self, f, look):
        src_m = look[f["mount_armature"]]
        src_r = look[f["rider_armature"]]
        mount_meshes = [o for o in look.values()
                        if o.type == 'MESH' and o.parent is src_m]
        rider_meshes = [o for o in look.values()
                        if o.type == 'MESH' and o.parent is src_r]
        mount_meshes = sorted(set(mount_meshes), key=lambda o: o.name)
        rider_meshes = sorted(set(rider_meshes), key=lambda o: o.name)
        assert mount_meshes and rider_meshes, "%s: no meshes on a rig" % f["key"]
        orph = sorted({o.name for o in look.values()
                       if o.type == 'MESH' and o.parent not in (src_m, src_r)})
        assert not orph, ("%s: mesh(es) belong to neither rider nor mount and "
                          "would be silently dropped: %s" % (f["key"], orph))

        marm = A.copy_armature(src_m, keep_pose=False)
        marm.name = "%s__mount_rig" % f["key"]
        rarm = A.copy_armature(src_r, keep_pose=True)
        rarm.name = "%s__rider_rig" % f["key"]
        mpi = src_r.matrix_parent_inverse.copy()
        basis = src_r.matrix_basis.copy()
        rarm.parent = marm
        rarm.parent_type = src_r.parent_type
        rarm.parent_bone = src_r.parent_bone
        rarm.matrix_parent_inverse = mpi
        rarm.matrix_basis = basis
        bpy.context.view_layer.update()

        # --- the seated pose: CHECKED on the five race blends, REPAIRED on the
        #     nine human ones exactly as the shipping exporter repairs them.
        repair = f["blend"] in R.RIDING_POSE_REPAIR_BLENDS
        rec = dict(figure=f["key"], blend=f["blend"], mode="checked")
        try:
            got = E.check_riding_pose(rarm, f["key"])
            rec.update(got)
            rec["result"] = "PASS -- his seated pose is in the file"
        except AssertionError as ex:
            rec["as_opened"] = str(ex)
            if not repair:
                rec["result"] = "FAIL"
                self.pose_gate.append(rec)
                raise
            elbow_before = E.elbow_angle_deg(rarm)
            hips_before = (rarm.matrix_world
                           @ rarm.pose.bones["mixamorig:Hips"].head).copy()
            bones, want = E.apply_riding_pose(rarm)
            bpy.context.view_layer.update()
            elbow_after = E.elbow_angle_deg(rarm)
            hips_after = rarm.matrix_world @ rarm.pose.bones["mixamorig:Hips"].head
            drift = (hips_after - hips_before).length * 1000.0
            rec.update(mode="repaired", bones=bones,
                       elbow_before_deg=round(elbow_before, 4),
                       elbow_after_deg=round(elbow_after, 4),
                       elbow_signature_deg=want,
                       seat_drift_mm=round(drift, 6),
                       result=("REPAIRED -- the source lost the locked riding pose "
                               "on 2026-08-22; the same repair export_lib applies"))
            assert abs(elbow_after - want) < 0.5, (
                "%s: rein elbow %.4f after repair, signature %.4f"
                % (f["key"], elbow_after, want))
            assert drift < 0.01, (
                "%s: the repair moved the BUTT node %.4f mm" % (f["key"], drift))
        self.pose_gate.append(rec)

        armmap = {src_m: marm, src_r: rarm}
        objs = [marm, rarm]
        tris = 0
        for o in mount_meshes + rider_meshes:
            t = A.copy_mesh_onto(o, armmap[o.parent], armmap)
            t.name = "%s__%s" % (f["key"], A.dedupe_stem(o.name))
            objs.append(t)
            tris += A.tri_count(t.data)
        for o in objs:
            A.relink(o, self.rec[f["key"]]["collection"])
        bpy.context.view_layer.update()
        self.rec[f["key"]]["objects"] = objs
        self.rec[f["key"]]["tris"] = tris
        self.rec[f["key"]]["source_objects"] = [A.dedupe_stem(o.name)
                                                for o in mount_meshes + rider_meshes]
        self.rec[f["key"]]["root"] = marm
        return objs

    # -- the pass ------------------------------------------------------
    def build(self):
        self.setup()
        blends = []
        for f in self.figs:
            if f["blend"] not in blends:
                blends.append(f["blend"])
        for rel in blends:
            scratch, _m, new_objs = self.load_blend(rel)
            look = self.source_lookup(new_objs)
            for f in [x for x in self.figs if x["blend"] == rel]:
                if f["kind"] == "foot":
                    self.build_foot(f, look)
                else:
                    self.build_cavalry(f, look)
            # the source originals were only ever a source for the copies
            for o in list(scratch.objects):
                bpy.data.objects.remove(o, do_unlink=True)
            bpy.data.collections.remove(scratch)
            A.purge_orphans()
            bpy.context.view_layer.update()
        # ORDER MATTERS, and getting it wrong is how a clip ends up lying about
        # which animal it belongs to.  Mount clips are named FIRST, before any
        # generic dedupe can hand `Idle` to whichever mount happened to load
        # first and leave the other one holding `Idle__horde_cavalry_boar`.
        self.rename_mount_clips()
        self.dedupe_images()
        self.dedupe_materials()
        self.dedupe_geometry()
        self.dedupe_actions()
        A.purge_orphans()
        self.layout()
        return self.gates()

    # -- dedupe --------------------------------------------------------
    #
    # ONE RULE FOR EVERY DATABLOCK KIND: group by (dedupe stem, content), merge
    # inside a group, and give whatever SURVIVES a name that says where it came
    # from.  Grouping by the stem is what makes the merge safe -- `arm_steel` and
    # `Material.003` may hash the same and are still not the same idea -- and
    # comparing CONTENT rather than name is what stops `arm_hide` (orc, L 56) and
    # `arm_hide.002` (goblin, L 100) being welded into one leather.
    #
    # WHY THE FIRST VERSION WAS WRONG, and it is the interesting half: it
    # compared each `x.00N` against the BASE `x` only.  In the human library the
    # base `he_units_mat` points at the units blend's sheet and the nine cavalry
    # copies point at the cavalry blends' sheet, which is a DIFFERENT image -- so
    # every one of the nine failed against the base, none of them was ever
    # compared against another, and nine identical materials survived.  A dedupe
    # that only looks at the head of a group cannot dedupe the tail of it.

    def prov_of(self, label, d, field="blend"):
        return (self.prov.get((label, d.session_uid)) or {}).get(field, "?")

    def _dedupe(self, coll, sigf, label, evidence=None, protect=()):
        def rank(d):
            p = self.prov.get((label, d.session_uid)) or {}
            return (p.get("order", 999), A.is_dupe_name(d.name), d.name)

        groups = {}
        for d in sorted(coll, key=rank):
            if d.name in protect or getattr(d, "size", (1,))[0] == 0:
                continue
            groups.setdefault((A.dedupe_stem(d.name), sigf(d)), []).append(d)
        merged, survivors = [], {}
        for (stem, _sig), ds in sorted(groups.items(), key=lambda kv: kv[0][0]):
            keep = ds[0]
            survivors.setdefault(stem, []).append(keep)
            for d in ds[1:]:
                merged.append((d.name, keep.name))
                d.user_remap(keep)
        for name, _k in merged:
            d = coll.get(name)
            if d is not None and d.users == 0 and not d.use_fake_user:
                coll.remove(d)
        # -- name the survivors.  One per stem gets the stem; a stem with more
        #    than one survivor gets `<stem>__<source blend>` on the rest, because
        #    "there are two of these and they are NOT the same" is information a
        #    browsing human needs in the name, not in a report he will not open.
        kept = []
        for stem, ds in sorted(survivors.items()):
            ds = [d for d in ds if d.name in {x.name for x in coll}]
            if stem in KEEP_SOURCE_NAMES:
                # `Material.003` and `Material.006` are the Quaternius horse's
                # own untouched default names and are two DIFFERENT materials,
                # not two copies of one.  Promoting either to `Material` invents
                # a canonical that does not exist; the source names are restored.
                for d in ds:
                    want = self.prov_of(label, d, "name")
                    if want != "?" and want != d.name and want not in coll:
                        d.name = want
                if len(ds) > 1:
                    kept.append(dict(stem=stem, survivors=[d.name for d in ds],
                                     sources=[self.prov_of(label, d) for d in ds],
                                     evidence=(evidence(ds) if evidence else None),
                                     note=KEEP_SOURCE_NAMES[stem]))
                continue
            if len(ds) == 1:
                if ds[0].name != stem and stem not in coll:
                    ds[0].name = stem
                continue
            ds.sort(key=lambda d: (A.is_dupe_name(d.name), d.name))
            for i, d in enumerate(ds):
                src = self.prov_of(label, d)
                want = stem if i == 0 else "%s__%s" % (
                    stem, os.path.splitext(os.path.basename(src))[0])
                if want != d.name and want not in coll:
                    d.name = want
            rec = dict(stem=stem, survivors=[d.name for d in ds],
                       sources=[self.prov_of(label, d) for d in ds])
            if evidence is not None:
                rec["evidence"] = evidence(ds)
            kept.append(rec)
        self.dedupe["%s_merged" % label] = merged
        self.dedupe["%s_kept_distinct" % label] = kept

    @staticmethod
    def _mat_evidence(ds):
        out = []
        for d in ds[1:]:
            delta = A.colour_delta(d, ds[0])
            sa, sb = A.material_signature(ds[0]), A.material_signature(d)
            out.append(dict(
                material=d.name, against=ds[0].name,
                base_colour_delta=None if delta is None else round(delta, 6),
                image_a=sa[0], image_b=sb[0],
                verdict=("different sheet (%s vs %s)" % (sa[0], sb[0])
                         if sa[0] != sb[0] else
                         "base colour differs by %.4f > 1/255 -- a deliberate tone"
                         % delta if delta is not None and delta > A.COLOUR_EPS
                         else "Principled scalars differ")))
        return out

    @staticmethod
    def _mesh_evidence(ds):
        out = []
        first = None
        for d in ds:
            c = A.mesh_components(d)
            if first is None:
                first = c
                continue
            diff = sorted(k for k in first
                          if not k.endswith("_n") and first[k] != c[k])
            out.append(dict(mesh=d.name, against=ds[0].name,
                            components_differing=diff,
                            verts=[first["verts_n"], c["verts_n"]],
                            polys=[first["polys_n"], c["polys_n"]]))
        return out

    def _image_evidence(self, ds):
        out = []
        for d in ds[1:]:
            out.append(dict(image=d.name, against=ds[0].name,
                            **A.image_pixel_diff(ds[0], d)))
        return out

    def dedupe_images(self):
        self._dedupe(bpy.data.images, A.image_hash, "images",
                     evidence=self._image_evidence, protect=("Render Result",))

    def dedupe_materials(self):
        self._dedupe(bpy.data.materials, A.material_signature, "materials",
                     evidence=self._mat_evidence)

    def dedupe_geometry(self):
        """Mesh and armature DATA, by content.

        A race's cavalry blend carries its own copy of the rider's body, snout,
        tail, spear and every armour piece under the SAME names as the foot
        blend, so a library that loads both ends up with `lz_spearman_body`,
        `.001` and `.002` -- three copies of one mesh.  They merge only when
        geometry, UVs, custom split normals, material slots AND the whole weight
        table agree; anything that differs is a genuinely different piece, keeps
        its own name with the blend that owns it, and is reported with the LIST
        OF COMPONENTS that differ -- because "the nine horses are not the same
        mesh" and "the nine horses differ only in their weights" are different
        findings and a single hash cannot tell them apart."""
        self._dedupe(bpy.data.meshes, A.mesh_hash, "meshes",
                     evidence=self._mesh_evidence)
        self._dedupe(bpy.data.armatures, A.armature_data_hash, "armature_data")

    def dedupe_actions(self):
        self._dedupe(bpy.data.actions, lambda a: A.action_hash(a)[0], "actions")
        for a in bpy.data.actions:
            a.use_fake_user = True

    def rename_mount_clips(self):
        """`Idle` / `Walk` / `Run` / `Charge` / `Death` / `WalkSlow` are what every
        mount blend calls its clips, so two mounts in one library (the horde's
        boar AND wolf) collide by construction.  Each is prefixed with its own
        rig stem -- which is exactly what the undead source already does
        (`undead_Idle`), so this is the project's convention, not an invention.

        THE ATTRIBUTION IS BY SOURCE BLEND, not by bone names.  The first version
        matched a clip's `pose.bones["..."]` paths against each mount rig's bone
        table -- and every mount in this project is a 28-bone rig with the SAME
        bone names, so the boar and the wolf scored identically, the tie went to
        whichever was first, and both `Death` clips were attributed to the wolf.
        A discriminator that cannot discriminate returns a confident wrong
        answer; the blend a datablock arrived in is recorded at load time and
        cannot tie."""
        blend_pref = {f["blend"]: R.mount_clip_prefix(f["mount_armature"])
                      for f in self.figs if f["kind"] == "cavalry"}
        renamed, folded, split = [], [], []
        for a in sorted(bpy.data.actions, key=lambda x: x.name):
            stem = A.dedupe_stem(a.name)
            if stem not in R.GENERIC_MOUNT_CLIPS:
                continue
            src = self.prov_of("actions", a)
            pref = blend_pref.get(src)
            assert pref, ("%s: generic mount clip with no cavalry provenance "
                          "(came from %s)" % (a.name, src))
            want = "%s_%s" % (pref, stem)
            held = bpy.data.actions.get(want)
            if held is not None and held is not a:
                # nine human cavalry blends carry nine copies of one horse clip.
                if A.action_hash(held)[0] == A.action_hash(a)[0]:
                    folded.append((a.name, want, src))
                    a.user_remap(held)
                    a.use_fake_user = False
                    if a.users == 0:
                        bpy.data.actions.remove(a)
                    continue
                want = "%s__%s" % (want, os.path.splitext(os.path.basename(src))[0])
                split.append((a.name, want, src))
            renamed.append((a.name, want, src))
            a.name = want
        self.dedupe["mount_clips_renamed"] = renamed
        self.dedupe["mount_clips_folded_identical"] = folded
        self.dedupe["mount_clips_same_name_different_content"] = split

    # -- layout --------------------------------------------------------
    def layout(self):
        """One ROW per unit collection, rungs left to right, measured AABBs.

        Placement is a rigid translation of each figure's ROOT object in X and Y
        only.  Z IS NEVER TOUCHED: every figure keeps the ground relationship its
        source blend gave it, and the per-figure `min_z` goes in the manifest, so
        an animal that sits 6 mm under the floor (the undead horse, measured
        2026-08-25) shows up as a number instead of being silently corrected into
        agreement with a contract it does not meet."""
        rows = []
        for f in self.figs:
            k = (self.unit_collection_name(f), f["kind"])
            if not rows or rows[-1][0] != k:
                rows.append((k, []))
            rows[-1][1].append(f)
        y = 0.0
        for (nm, _kind), figs in rows:
            boxes = {}
            depth = 0.0
            for f in figs:
                lo, hi = A.evaluated_aabb(self.rec[f["key"]]["objects"])
                boxes[f["key"]] = (lo, hi)
                depth = max(depth, hi[1] - lo[1])
            x = 0.0
            for f in figs:
                lo, hi = boxes[f["key"]]
                w = hi[0] - lo[0]
                cx, cy = (lo[0] + hi[0]) / 2.0, (lo[1] + hi[1]) / 2.0
                root = self.rec[f["key"]]["root"]
                root.location.x += (x + w / 2.0) - cx
                root.location.y += (y + depth / 2.0) - cy
                x += w + A.GRID_GAP
            y += depth + A.GRID_GAP
            self.rec[figs[0]["key"]]["row_y"] = y
        bpy.context.view_layer.update()
        for f in self.figs:
            lo, hi = A.evaluated_aabb(self.rec[f["key"]]["objects"])
            self.rec[f["key"]]["aabb"] = [list(lo), list(hi)]

    # -- gates ---------------------------------------------------------
    def gates(self):
        res = {}
        # 1. figure count
        res["figures_expected"] = len(self.figs)
        res["figures_built"] = sum(1 for k in self.rec if self.rec[k]["objects"])
        # 2. AABB overlaps
        keys = [f["key"] for f in self.figs]
        hits = []
        for i in range(len(keys)):
            for j in range(i + 1, len(keys)):
                a = self.rec[keys[i]]["aabb"]
                b = self.rec[keys[j]]["aabb"]
                if A.boxes_overlap((a[0], a[1]), (b[0], b[1]), eps=1e-6):
                    hits.append((keys[i], keys[j]))
        res["aabb_overlaps"] = hits
        # 3. actions
        acts = sorted(bpy.data.actions, key=lambda a: a.name)
        res["actions"] = len(acts)
        res["actions_without_fake_user"] = [a.name for a in acts if not a.use_fake_user]
        res["action_names"] = [a.name for a in acts]
        # 4. dedupe minima
        res["materials"] = sorted(m.name for m in bpy.data.materials)
        res["images"] = sorted((im.name, im.size[0], im.size[1])
                               for im in bpy.data.images if im.size[0])
        dupes = [d.name for coll in (bpy.data.materials, bpy.data.images,
                                     bpy.data.actions, bpy.data.meshes,
                                     bpy.data.armatures, bpy.data.objects)
                 for d in coll if A.is_dupe_name(d.name)]
        res["duplicate_named_datablocks"] = sorted(
            n for n in dupes if A.dedupe_stem(n) not in KEEP_SOURCE_NAMES)
        res["source_named_datablocks_kept"] = sorted(
            n for n in dupes if A.dedupe_stem(n) in KEEP_SOURCE_NAMES)
        res["objects"] = len(bpy.data.objects)
        res["meshes"] = len(bpy.data.meshes)
        res["armatures"] = len(bpy.data.armatures)
        res["riding_pose"] = self.pose_gate
        res["dedupe"] = self.dedupe
        res["load_diff"] = self.load_diff
        res["figures"] = {k: dict(key=k, unit_id=v["figure"]["unit_id"],
                                  group=v["figure"]["group"],
                                  kind=v["figure"]["kind"],
                                  tier=v["figure"]["tier"],
                                  variant=v["figure"]["variant"],
                                  blend=v["figure"]["blend"],
                                  config=v["figure"]["config"],
                                  objects=len(v["objects"]),
                                  object_names=sorted(o.name for o in v["objects"]),
                                  source_objects=v["source_objects"],
                                  tris=v["tris"],
                                  collection=v["collection"].name,
                                  aabb=[[round(x, 5) for x in v["aabb"][0]],
                                        [round(x, 5) for x in v["aabb"][1]]],
                                  min_z=round(v["aabb"][0][2], 5))
                          for k, v in self.rec.items()}
        return res


# -------------------------------------------------------------------- main ---

def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--race", action="append", default=[])
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args(argv)
    races = []
    for r in args.race:
        races.extend(x.strip() for x in r.split(",") if x.strip())
    races = races or list(R.RACES)
    bad = [r for r in races if r not in R.RACES]
    assert not bad, "unknown race(s): %s (have %s)" % (bad, list(R.RACES))

    if not args.apply:
        return dry_run(races)

    all_sources = sorted({abspath(f["blend"]) for r in races for f in R.figures(r)})
    before = {p: sha256(p) for p in all_sources}

    summary = {}
    for race in races:
        t0 = time.time()
        print("\n" + "=" * 78)
        print("BUILDING %s" % race)
        print("=" * 78)
        b = RaceBuild(race)
        res = b.build()
        out = R.library_path(race)
        size = A.save_compressed(out)
        res["path"] = out
        res["bytes"] = size
        res["mb"] = round(size / 1024.0 / 1024.0, 3)
        res["seconds"] = round(time.time() - t0, 1)
        A.write_json(os.path.join(PRODUCTION,
                                  "army_library_%s_manifest.json" % race), res)
        summary[race] = res
        print("  %d figures, %d objects, %d meshes, %d materials, %d images, "
              "%d actions -> %.3f MB in %.1fs"
              % (res["figures_built"], res["objects"], res["meshes"],
                 len(res["materials"]), len(res["images"]), res["actions"],
                 res["mb"], res["seconds"]))
        print("  AABB overlaps: %d   actions missing fake_user: %d   "
              "duplicate-named datablocks: %d"
              % (len(res["aabb_overlaps"]), len(res["actions_without_fake_user"]),
                 len(res["duplicate_named_datablocks"])))

    after = {p: sha256(p) for p in all_sources}
    moved = [p for p in all_sources if before[p] != after[p]]
    assert not moved, "A SOURCE BLEND WAS MODIFIED: %s" % moved
    print("\n%d source blends sha256-unchanged." % len(all_sources))
    A.write_json(os.path.join(PRODUCTION, "army_library_build_report.json"),
                 {r: {k: v for k, v in s.items() if k != "figures"}
                  for r, s in summary.items()})
    fails = [r for r, s in summary.items()
             if s["aabb_overlaps"] or s["actions_without_fake_user"]
             or s["figures_built"] != s["figures_expected"]]
    print("BUILD %s" % ("PASS" if not fails else "FAIL %s" % fails))
    return 0 if not fails else 1


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    sys.exit(main(argv))
