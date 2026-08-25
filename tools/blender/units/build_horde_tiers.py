"""BUILD the horde equipment ladder + intra-regiment variants.  Re-runnable.

    blender -b --factory-startup --python build_horde_tiers.py -- [orc|goblin] [--apply]

Dry run by default; `--apply` is the only thing that writes a blend.

WHY THIS IS NOT `build_tier_armour.py` (the human ladder builder)
----------------------------------------------------------------
That tool owns ONE blend (it says so and refuses anything else), imports a plain
library piece for every entry, and knows nothing about a look variant, a tone
rung or a shared helm datablock.  The horde needs all three:

  * **a shared helm.**  A horde head piece is a duplicate-and-edit that Caleb
    signed; re-importing the library piece would throw his helmet away.  Every
    rung from t2 up therefore gets an OBJECT of its own with the signed mesh
    DATABLOCK LINKED, so a variant's helm cannot drift from his -- not because
    a gate watches it, but because there is only one mesh.
  * **a tone rung.**  Variant b/c swap each piece's material for a dark/bright
    sibling of the same hue.  The sibling is `canonical.copy()` so the hue and
    the node graph are the canonical one's by construction, and only the
    luminance target moves.
  * **the derived t2 orc cap**, built by the approved helm's own recipe with one
    step omitted (`build_horde_tier_helms.py`).

WHAT IT TOUCHES.  Objects whose name starts `<prefix>_t<N><v>_`, and the `arm_*`
materials.  The signed sets (`or_bruiser_*`, `gb_spearman_*` unsuffixed) are
recorded before the pass -- object by object, vertex hash AND basis -- and
asserted bit-identical after it.  The signed BODY is hashed three ways.  The
hand-placed weapon's basis and parent bone are asserted unmoved: his grips are
master data and this pass has no business near them.
"""
import json
import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import unit_lib as L                                                # noqa: E402
import arm_horde as A                                               # noqa: E402
import horde_tier_ladder as HL                                      # noqa: E402
import build_horde_tier_helms as HELM                               # noqa: E402
import redesign_race_helms as RH                                    # noqa: E402

ROOT = r"D:\Projects\BP_RTS_Dark_Shadows"
CFG_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "configs")
REPORT = os.path.join(ROOT, "production", "horde_tier_build.json")


# ------------------------------------------------------------------ helpers --
def cfg_path(name):
    for f in os.listdir(CFG_DIR):
        if f.endswith(".json") and f.split("_", 1)[1][:-5] == name:
            return os.path.join(CFG_DIR, f)
    raise KeyError("no config file for %r" % name)


def purge(name):
    o = bpy.data.objects.get(name)
    if o is not None:
        d = o.data
        bpy.data.objects.remove(o, do_unlink=True)
        if d is not None and d.users == 0:
            bpy.data.meshes.remove(d)
        return True
    return False


def tone_material(canonical, target, suffix):
    """Get or make the tone-rung sibling of `canonical`, solved to `target`.

    A COPY, never a fresh material: the copy carries the canonical's hue,
    saturation and node graph, so the only thing that differs is the value --
    which is what a tone rung is.  Absolute target, therefore idempotent."""
    if not suffix:
        return bpy.data.materials[canonical]
    name = canonical + suffix
    m = bpy.data.materials.get(name)
    if m is None:
        base = bpy.data.materials.get(canonical)
        assert base is not None, (
            "%s does not exist yet -- the tone rung is solved from the CANONICAL "
            "material's own hue and cannot be invented" % canonical)
        m = base.copy()
        m.name = name
    return m


def solve_to(mat, target):
    """One scalar on the LINEAR colour: V moves, H and S do not."""
    bsdf = next(n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    inp = bsdf.inputs["Base Color"]
    assert not inp.is_linked, "%s: Base Color is LINKED, default_value is inert" % mat.name
    rgb = list(inp.default_value[:3])
    k = A.solve_tone_scale(rgb, target)
    new = [min(1.0, c * k) for c in rgb]
    inp.default_value = (*new, 1.0)
    mat.diffuse_color = (*new, 1.0)          # Workbench TEXTURE reads this
    return A.srgb_lum(new)


def swap_slots(obj, race, var):
    """Point every material slot at this variant's tone rung.  Returns the map.

    NEVER CALL THIS ON A HELM.  Material slots live on the MESH, and a variant's
    helm shares the SIGNED helm's mesh datablock -- so a tone swap here reaches
    straight through into Caleb's own helmet and retones it, on every figure in
    the file at once, with the object still bit-identical by vertex hash and
    basis.  The first run did exactly that: the goblin's signed kettle came out
    of the pass wearing `arm_crude_iron_d`, and the "nothing signed moved" assert
    passed, because it was watching geometry.  It now watches materials too.
    The helm therefore keeps the canonical tone on every rung, which is also the
    right read: the head is dwarf munition stock straight from the crate."""
    out = {}
    for i, m in enumerate(list(obj.data.materials)):
        if m is None:
            continue
        canon = m.name.split(".")[0]
        want = HL.material_for(race, var, canon)
        if want != canon:
            obj.data.materials[i] = tone_material(canon, None, HL.TONE_SUFFIX[var])
        out[canon] = obj.data.materials[i].name
    return out


def clone_helm(src, name, arm):
    """A variant's helm OBJECT, sharing the signed helm's MESH DATABLOCK.

    `obj.copy()` shares `data`, so there is exactly one mesh and a variant helm
    cannot drift from Caleb's.  Parenting, parent bone, parent inverse and basis
    are copied with it -- the 8/19 defect class (a bone-parent call silently
    wiping a helm's scale) cannot happen because no bone-parent call is made."""
    o = src.copy()
    o.name = name
    for c in list(o.users_collection):
        c.objects.unlink(o)
    bpy.context.scene.collection.objects.link(o)
    o.select_set(False)
    assert o.data is src.data, "the helm clone did not share the signed mesh"
    assert (o.parent, o.parent_type, o.parent_bone) == \
        (src.parent, src.parent_type, src.parent_bone), "the helm clone lost its parent"
    assert o.matrix_basis == src.matrix_basis, "the helm clone moved"
    return o


# --------------------------------------------------------------------- job ---
def build_race(race, apply):
    u = HL.UNIT[race]
    base = L.load_config(os.path.join(CFG_DIR, u["base_cfg"]), ROOT)
    blend = os.path.join(ROOT, base["blend"].replace("/", os.sep))
    print("=" * 78)
    print("=== HORDE TIER LADDER: %s   (%s)   %s"
          % (race.upper(), base["blend"], "APPLY" if apply else "DRY RUN"))
    print("=" * 78)
    bpy.ops.wm.open_mainfile(filepath=blend)
    bpy.context.preferences.filepaths.save_version = 0

    body = bpy.data.objects[base["body"]]
    arm = bpy.data.objects[base["armature"]]

    # ---- 0. the "nothing signed moved" instruments, taken BEFORE ------------
    body0 = (L.fingerprint(body), L.vhash(body), L.uvhash(body))
    assert body0[0] == L.FINGERPRINT, "the shipped body is already off-fingerprint"
    signed = {}
    for name, _rec in L.armour_pieces(base):
        o = bpy.data.objects[name]
        signed[name] = (L.vhash(o), o.matrix_basis.copy(), o.parent_bone)
    for extra in list(base.get("extra_meshes", [])):
        o = bpy.data.objects.get(extra)
        if o:
            signed[extra] = (L.vhash(o), o.matrix_basis.copy(), o.parent_bone)
    weapons0 = {}
    for g in list(base.get("gear_import", [])) + list(base.get("gear", [])) \
            + list(base.get("weapons", {})):
        n = g["name"] if isinstance(g, dict) else g
        o = bpy.data.objects.get(n)
        if o is not None:
            weapons0[n] = (o.matrix_basis.copy(), o.parent_bone, L.vhash(o))
    print("[baseline] body %s | %d signed armour/extra objects | %d weapons"
          % (body0[0], len(signed), len(weapons0)))

    # ---- 1. clear anything a previous run of THIS tool made -----------------
    killed = 0
    for o in list(bpy.data.objects):
        n = o.name
        if n.startswith(u["prefix"] + "_t") and len(n) > len(u["prefix"]) + 3 \
                and n[len(u["prefix"]) + 2].isdigit() \
                and n[len(u["prefix"]) + 3] in "abc" \
                and n[len(u["prefix"]) + 4:len(u["prefix"]) + 5] == "_":
            killed += purge(n)
    print("[purge] %d objects from a previous run removed" % killed)

    # Material assignment lives on the MESH, and a variant helm shares the SIGNED
    # helm's mesh -- so "nothing signed moved" has to watch material lists as well
    # as vertices, or a tone swap retones his helmet invisibly and every geometric
    # assert still passes.  Taken AFTER the purge, not before: before it, the
    # snapshot also holds the previous run's own meshes, and the ladder is allowed
    # to delete those -- the first version fired on exactly that and reported the
    # tool's own re-runnability as a signed-asset violation.
    mesh_mats0 = {me.name: [m.name if m else None for m in me.materials]
                  for me in bpy.data.meshes}
    print("[baseline] %d pre-existing mesh material lists recorded" % len(mesh_mats0))

    # ---- 2. the derived helm, built ONCE by the approved recipe -------------
    derived_mesh, derived_mats, helm_report = None, None, {}
    if u["helm_derived"]:
        approved = bpy.data.objects[list(u["helm_share"].values())[0]]
        tusks = bpy.data.objects.get(u["prefix"] + "_tusks")
        d, mats = HELM.derive_orc_plain_cap(body, arm, tusks, approved, helm_report)
        RH.rebase_to_bone(d, arm, "mixamorig:Head")
        # give the object the same basis convention the signed helm has
        derived_mesh, derived_mats = d.data, mats
        derived_basis = d.matrix_basis.copy()
        derived_mesh.name = "%s_plain_cap_mesh" % u["prefix"]
        bpy.data.objects.remove(d, do_unlink=True)
        m = helm_report["measured"]
        print("[helm] DERIVED %s_plain_cap: %d tris (approved %d), rim %.4f "
              "(approved %.4f), crown %+.1f mm, asym %.2f mm (approved %.2f)"
              % (u["prefix"], m["tris"], m["approved_tris"], m["rim_z"],
                 m["approved_rim_z"], m["crown_mm"], helm_report["asym_mm"],
                 helm_report["approved_asym_mm"]))

    # ---- 3. build every non-shipped variant ---------------------------------
    rows, cfg_updates = [], {}
    for rung, var, pieces in HL.variants(race):
        cname = HL.cfg_name(race, rung, var)
        if HL.is_shipped(race, rung, var):
            print("[skip] %-24s SIGNED -- never rebuilt" % cname)
            continue
        cfg = L.load_config(cfg_path(cname), ROOT)
        prefix = cfg["armour"]["prefix"]
        armour_tris, helm_tris, mats_used = 0, None, {}
        print("\n[%s]  t%d%s  %s  %d pieces  tone rung %r (x%.3f)"
              % (cname, rung, var, HL.RUNG_NAME[race][rung], len(pieces), var,
                 HL.TONE_RUNG[var]))
        for name, rec in L.armour_pieces(cfg):
            piece = rec["piece"]
            purge(name)
            if piece in u["helm_share"]:
                o = clone_helm(bpy.data.objects[u["helm_share"][piece]], name, arm)
                src = "linked copy of " + u["helm_share"][piece]
            elif piece in u["helm_derived"]:
                o = bpy.data.objects.new(name, derived_mesh)
                bpy.context.scene.collection.objects.link(o)
                o.parent, o.parent_type, o.parent_bone = arm, 'BONE', "mixamorig:Head"
                o.matrix_parent_inverse = Matrix.Identity(4)
                o.matrix_basis = derived_basis.copy()
                o.data.materials.clear()
                for mm in derived_mats:
                    o.data.materials.append(mm)
                for p in o.data.polygons:
                    p.use_smooth = False
                o.select_set(False)
                src = "derived sibling of the approved cap"
            else:
                o = L.import_gear(
                    os.path.join(L.ARMOUR_ROOT, rec["glb"].replace("/", os.sep)),
                    name, verbose=False)
                L.place_armour(o, arm, rec["bone"])
                src = rec["glb"]
            if rec["bone"] == "mixamorig:Head":
                mats_used.update({(m.name if m else "-"): (m.name if m else "-")
                                  for m in o.data.materials})
            else:
                mats_used.update(swap_slots(o, race, var))
            bpy.context.view_layer.update()
            t = sum(len(p.vertices) - 2 for p in o.data.polygons)
            armour_tris += t
            if rec["bone"] == "mixamorig:Head":
                helm_tris = t
            fit = L.armour_fit(o, body)
            print("   %-34s %3d tris %-16s %-13s inside %d/%d of %d  standoff %6.1f mm%s"
                  % (name, t, o.data.materials[0].name if o.data.materials else "-",
                     rec["bone"].split(":")[-1], fit["inside"], fit["near"],
                     fit["verts"], fit["worst_out_mm"],
                     "  [oversized]" if rec["oversized"] else ""))
            if fit["inside"] or fit["near"] != fit["verts"]:
                print("      ^^ WILL FAIL run_gates: %s" % json.dumps(
                    {k: round(v, 2) if isinstance(v, float) else v
                     for k, v in fit.items()}))
        fixed = u["fixed_tris"]
        whole = fixed + armour_tris
        cap = HL.RUNG_CEILING[rung]
        print("   -> %d armour + %d fixed = %d tris   rung ceiling %d (%+d)"
              % (armour_tris, fixed, whole, cap, cap - whole))
        rows.append(dict(race=race, cfg=cname, rung=rung, var=var,
                         armour_tris=armour_tris, whole=whole, ceiling=cap,
                         helm_tris=helm_tris, pieces=list(pieces),
                         materials=mats_used))
        cfg_updates[cname] = dict(helm_tris=helm_tris, armour_tris=armour_tris,
                                  whole=whole)
        assert whole <= cap, ("%s: %d tris over its rung ceiling of %d"
                              % (cname, whole, cap))

    # ---- 4. MATERIAL DEDUP, before the tone pass ----------------------------
    # `import_gear` already remaps a `.001` back onto its canonical -- but only
    # when the canonical is reachable AND the freshly imported copy drops to zero
    # users, and on a SECOND run of this tool one of the horde's materials came
    # through as `arm_pitted_iron.001` anyway.  A duplicate is not cosmetic here:
    # it has no tone target, so it ships at the library's own L 122.8 and reads as
    # a white slab on a body of L 111.9.  Sweep it, loudly.
    for m in list(bpy.data.materials):
        if m.name[-4:-3] != "." or not m.name[-3:].isdigit():
            continue
        canon = bpy.data.materials.get(m.name[:-4])
        assert canon is not None, "duplicate material %s with no canonical" % m.name
        n_remap = 0
        for me in bpy.data.meshes:
            for i, mm in enumerate(me.materials):
                if mm is m:
                    me.materials[i] = canon
                    n_remap += 1
        print("[dedup] %s -> %s (%d slots remapped)" % (m.name, canon.name, n_remap))
        bpy.data.materials.remove(m)

    # ---- 5. THE TONE PASS, absolute and blend-wide --------------------------
    print("\n[tone] absolute sRGB-L targets (idempotent)")
    table = HL.all_tone_targets(race)
    untoned = []
    for m in sorted(bpy.data.materials, key=lambda m: m.name):
        if not m.name.startswith("arm_"):
            continue
        if m.name not in table:
            untoned.append(m.name)
            continue
        after = solve_to(m, table[m.name])
        print("   %-24s -> L %6.1f  (target %6.1f)  users %d"
              % (m.name, after, table[m.name], m.users))
        assert abs(after - table[m.name]) < 0.6, "%s landed at %.1f" % (m.name, after)
    assert not untoned, ("materials on this blend with NO tone target: %s -- an "
                         "untoned library material reads as a white slab" % untoned)
    missing = [k for k in table if k not in bpy.data.materials]
    if missing:
        print("   [note] targets with no material in this blend: %s" % missing)

    # ---- 5. nothing signed moved -------------------------------------------
    now = (L.fingerprint(body), L.vhash(body), L.uvhash(body))
    assert now == body0, "the ladder pass changed the BODY: %s -> %s" % (body0, now)
    moved = []
    for n, (vh, mb, pb) in signed.items():
        o = bpy.data.objects.get(n)
        if o is None:
            moved.append((n, "DELETED"))
            continue
        if L.vhash(o) != vh:
            moved.append((n, "vertex hash changed"))
        if (o.matrix_basis.translation - mb.translation).length * 1000 > 1e-6 \
                or o.parent_bone != pb:
            moved.append((n, "moved / re-parented"))
    assert not moved, "the ladder pass moved a SIGNED object: %s" % moved
    wmoved = []
    for n, (mb, pb, vh) in weapons0.items():
        o = bpy.data.objects.get(n)
        if o is None:
            wmoved.append((n, "DELETED"))
            continue
        d_mm = (o.matrix_basis.translation - mb.translation).length * 1000.0
        if d_mm > 1e-6 or o.parent_bone != pb or L.vhash(o) != vh:
            wmoved.append((n, "%.6f mm, bone %s -> %s" % (d_mm, pb, o.parent_bone)))
    assert not wmoved, ("the ladder pass MOVED a hand-placed weapon -- his grips are "
                        "master data: %s" % wmoved)
    retoned = []
    for name, mats in mesh_mats0.items():
        me = bpy.data.meshes.get(name)
        if me is None:
            retoned.append((name, "mesh DELETED"))
            continue
        now_m = [m.name if m else None for m in me.materials]
        if now_m != mats:
            retoned.append((name, "%s -> %s" % (mats, now_m)))
    assert not retoned, (
        "the ladder pass changed the MATERIAL LIST of a mesh that existed before it "
        "-- a variant helm shares the SIGNED helm's mesh datablock, so this is his "
        "helmet being retoned: %s" % retoned)
    print("\n[assert] body bit-identical; %d signed objects, %d grips and %d "
          "pre-existing material lists unchanged"
          % (len(signed), len(weapons0), len(mesh_mats0)))

    stray = [o.name for o in bpy.data.objects
             if o.name[-4:-3] == "." and o.name[-3:].isdigit()]
    assert not stray, "name collisions created: %s" % stray
    mstray = [m.name for m in bpy.data.materials
              if m.name[-4:-3] == "." and m.name[-3:].isdigit()]
    assert not mstray, "material name collisions created: %s" % mstray

    # ---- 6. write the MEASURED numbers back into the variant configs --------
    # `unit_lib.run_gates` reads a head piece's tri count from the config rather
    # than from the library manifest (a horde helm is a duplicate-and-edit, not a
    # library import), so the config has to carry the measurement.  It is written
    # HERE, from the object that was just built, rather than typed into the
    # generator -- the generator has no Blender and cannot know it.
    for cname, m in cfg_updates.items():
        p = cfg_path(cname)
        with open(p) as f:
            c = json.load(f)
        if c.get("helm_rebuild"):
            c["helm_rebuild"]["measured"] = {
                "tris": m["helm_tris"],
                "note": ("measured on the object build_horde_tiers.py made this run. "
                         "%d is the SIGNED helm's own count where the mesh datablock is "
                         "shared, so this number cannot drift from his without his "
                         "helm drifting too." % m["helm_tris"])}
        c["measured"] = {"armour_tris": m["armour_tris"], "whole_man_tris": m["whole"],
                         "rung_ceiling": HL.RUNG_CEILING[c["armour"]["tier"]],
                         "fixed_tris": u["fixed_tris"],
                         "note": ("whole man = body + extra meshes + weapon + armour, "
                                  "counted off the objects. The rung ceiling replaces the "
                                  "old blanket 434-903 register; see horde_tier_ladder."
                                  "RUNG_CEILING for why a range measured off line "
                                  "troopers cannot bound a five-rung ladder.")}
        if apply:
            with open(p, "w") as f:
                json.dump(c, f, indent=1)
    print("[configs] %d variant configs %s with their measured tri counts"
          % (len(cfg_updates), "updated" if apply else "WOULD be updated (dry run)"))

    # ---- 7. gates on the base unit AND every variant ------------------------
    print("\n[gates] base unit + %d variants" % len(rows))
    allok = True
    for cname in [u["unit"]] + [r["cfg"] for r in rows]:
        c = L.load_config(cfg_path(cname), ROOT)
        if cname in cfg_updates and c.get("helm_rebuild"):
            # dry run: the file on disk still has the placeholder, so gate against
            # what would have been written rather than reporting a false failure.
            c["helm_rebuild"]["measured"] = {"tris": cfg_updates[cname]["helm_tris"]}
        ok, grows = L.run_gates(c, verbose=False)
        allok &= ok
        bad = [(n, v) for n, p, v in grows if not p]
        print("   [%s] %-26s %d/%d checks%s"
              % ("PASS" if ok else "FAIL", cname, sum(1 for r in grows if r[1]),
                 len(grows), "" if ok else "   FAILING: %s" % bad[:4]))
    assert allok, "gates FAILED -- refusing to save"

    for o in bpy.data.objects:
        o.select_set(False)
    bpy.context.view_layer.objects.active = None

    if apply:
        bpy.ops.wm.save_mainfile(filepath=blend, compress=True)
        b1 = blend + "1"
        if os.path.exists(b1):
            os.remove(b1)
        print("=== saved %s  (%.2f MB)" % (blend, os.path.getsize(blend) / 1024 / 1024))
    else:
        print("=== DRY RUN -- nothing written.")
    return rows, helm_report, cfg_updates


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    apply = "--apply" in argv
    which = [a for a in argv if a in HL.UNIT] or ["orc", "goblin"]
    out = {"races": {}}
    for race in which:
        rows, helm, updates = build_race(race, apply)
        out["races"][race] = dict(variants=rows, helm=helm, cfg_updates=updates)
        print()
    if apply:
        with open(REPORT, "w") as f:
            json.dump(out, f, indent=1)
        print("wrote", REPORT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
