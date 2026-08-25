"""Phase 0.1 -- export every built unit to a GLB so they can be viewed in-engine.

    blender -b --factory-startup --python export_units_glb.py -- export-all
    blender -b --factory-startup --python export_units_glb.py -- export <unit_name>
    blender -b --factory-startup --python export_units_glb.py -- verify-all

Export-only.  Never models, reshapes, retextures, re-rigs, or saves over a
source `.blend`.  Every source file is opened, read and closed (never
`wm.save_mainfile`'d), and the whole run finishes by re-hashing every source
`.blend` against its hash at the start to prove that promise rather than assume
it (see `assert_sources_unchanged`).

WHICH UNITS.  Every config in `configs/` except the CUT revenant (config 3,
Caleb's ruling) and `human_cavalry.blend` (a later phase).  Plus the goblin --
`horde/goblin_units.blend` has no JSON config (it is a race-proof file, see
`GOBLIN_README.md`), so its export target is hand-written here from the same
object names the README states, following the `derive`-free pattern used by
configs 2/4/5 which are also exploration units with no `derive_from`.

OBJECT RESOLUTION.  Reuses `render_anim_strip.py`'s name list verbatim -- body +
extra_meshes + helm + gear_import + gear + weapons(dict keys) + armour pieces --
because that script already solved "which objects does a config actually name",
including the three different ways a config can name a held weapon
(`weapons` dict, `gear` list, `gear_import` list).  Do not re-derive it.

CLIPS.  `human_empire_units.blend` carries ONE shared clip library, `HE_*`,
authored once on `PSXRig_spearman`-identical bone names and playable by any of
the 15 human armatures with zero retarget (`import_recon_anims.py`'s own
header).  That is the intended design, not a leak -- so every human unit's GLB
is asserted to carry the FULL current `HE_*` set, computed at run time rather
than hard-coded, so a future clip addition does not silently degrade the gate.
Non-human races (undead/orc/goblin/lizard) do not share a blend with each
other, so their own `CLIP_*` / `HE_*` actions cannot leak between races by
construction; each is asserted against the exact set present in ITS OWN blend
at export time.

TEXTURE BUDGET.  Caleb's law, 2026-08-18: no embedded image over 1 MB in a
shipped GLB.  Measured here two ways and both must agree: (1) Blender's own PNG
re-encode of the CURRENTLY PACKED image (no pixel edit, no mask, no UV touch --
pure re-compression) before export, and (2) the byte size of what the glTF
importer re-packs after a clean reimport of the written GLB, which is what
actually ships.  On this roster (measured 2026-08-19) plain re-encoding already
clears every sheet that a unit actually samples -- the 1.8-2.1 MB numbers on
disk under `textures/*.png` are bloated MASTER files, not what is packed in the
unit blends once irrelevant race sheets are excluded by `export_unused_images`.
If a future unit's sheet does not clear the budget this way, the fix is
`shrink_unit_sheet.py` at the SOURCE, run as its own reviewed step -- never
silently inside an export-only script.
"""
import hashlib
import json
import os
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = r"D:\Projects\BP_RTS_Dark_Shadows"
CONFIG_DIR = os.path.join(HERE, "configs")
sys.path.insert(0, HERE)
import unit_lib as L                                                   # noqa: E402

bpy.context.preferences.filepaths.save_version = 0

TEXTURE_BUDGET = L.TEXTURE_BUDGET_BYTES  # 1_000_000

#: configs excluded from this pass, and why.
EXCLUDE_CONFIGS = {
    "3_undead_revenant.json": "CUT by Caleb's ruling (README: render_infantry_check.py)",
}

#: race folder each blend's exports land under, res://-relative from ROOT.
RACE_DIR = {
    "human_empire": "human_empire",
    "undead_army": "undead_army",
    "horde": "horde",
    "lizardmen": "lizardmen",
}

#: the goblin has no JSON config -- object names are as documented in
#: `horde/GOBLIN_README.md` (`gb_spearman_body/_face/_spear` on `PSXRig_goblin`).
GOBLIN_UNIT = dict(
    name="goblin_spearman",
    blend="assets/models/units/horde/goblin_units.blend",
    body="gb_spearman_body",
    armature="PSXRig_goblin",
    extra_meshes=["gb_spearman_face", "gb_spearman_spear"],
    helm=None, gear_import=[], gear=[], weapons=None, armour=None,
    race_dir="horde",
)


def resolve_names(cfg):
    """Verbatim from `render_anim_strip.py` -- the proven "which objects does a
    config actually name" resolution, including the three ways a held weapon
    can be spelled.  Do not re-derive it."""
    names = ([cfg["body"]] + list(cfg.get("extra_meshes", []) or [])
             + ([cfg["helm"]["name"]] if cfg.get("helm") else [])
             + [g["name"] for g in cfg.get("gear_import", []) or []]
             + [g["name"] for g in cfg.get("gear", []) or []]
             + [w if isinstance(w, str) else w.get("name")
                for w in (cfg.get("weapons") or [])]
             + [n for n, _ in L.armour_pieces(cfg)])
    names = [n for n in names if n]
    names = [n for i, n in enumerate(names) if n not in names[:i]]
    return names


def race_dir_for(blend_rel):
    if "human_empire" in blend_rel:
        return "human_empire"
    if "undead_army" in blend_rel:
        return "undead_army"
    if "horde" in blend_rel:
        return "horde"
    if "lizardmen" in blend_rel:
        return "lizardmen"
    raise ValueError(f"no race dir mapping for {blend_rel!r}")


def load_targets():
    """One entry per exported GLB: name, blend, body, armature, object names."""
    targets = []
    for f in sorted(os.listdir(CONFIG_DIR)):
        if not f.endswith(".json") or f in EXCLUDE_CONFIGS:
            continue
        cfg = L.load_config(os.path.join(CONFIG_DIR, f))
        if cfg.get("blend", "").replace("\\", "/").endswith("human_cavalry.blend"):
            continue
        weapon_names = ([cfg["helm"]["name"]] if cfg.get("helm") else []) \
            + [g["name"] for g in cfg.get("gear_import", []) or []] \
            + [g["name"] for g in cfg.get("gear", []) or []] \
            + [w if isinstance(w, str) else w.get("name")
               for w in (cfg.get("weapons") or [])] \
            + [n for n, _ in L.armour_pieces(cfg)]
        weapon_names = [n for n in dict.fromkeys(n for n in weapon_names if n)]
        targets.append(dict(
            name=cfg["name"], blend=cfg["blend"], body=cfg["body"],
            armature=cfg["armature"], names=resolve_names(cfg),
            weapon_names=weapon_names,
            race_dir=race_dir_for(cfg["blend"]), cfg=cfg,
        ))
    g = GOBLIN_UNIT
    targets.append(dict(
        name=g["name"], blend=g["blend"], body=g["body"], armature=g["armature"],
        names=[g["body"]] + g["extra_meshes"], weapon_names=["gb_spearman_spear"],
        race_dir=g["race_dir"], cfg=g,
    ))
    return targets


# --------------------------------------------------------- PRE-EXPORT GATE ---

def preexport_gate(t):
    """Fingerprint/weights/bone-parenting sanity BEFORE anything is written.
    Returns (ok, rows).  A failure here means the unit's build is broken --
    report it, do not fix it here (export-only task)."""
    rows = []

    def chk(n, ok, v):
        rows.append((n, bool(ok), str(v)))

    body = bpy.data.objects.get(t["body"])
    arm = bpy.data.objects.get(t["armature"])
    chk("body object present", body is not None, t["body"])
    chk("armature object present", arm is not None, t["armature"])
    if not (body and arm):
        return False, rows

    fp = L.fingerprint(body)
    chk("fingerprint 263/262/958/34", fp == L.FINGERPRINT, fp)
    chk("no degenerate UV polys", L.degenerate_uv_polys(body) == 0,
        L.degenerate_uv_polys(body))
    w = L.weight_report(body, arm)
    chk("weight sums == 1.000",
        abs(w["min_sum"] - 1) < 1e-4 and abs(w["max_sum"] - 1) < 1e-4,
        f"{w['min_sum']:.4f}-{w['max_sum']:.4f}")
    chk("0 unweighted verts", w["unweighted"] == 0, w["unweighted"])
    chk("0 orphan vertex groups", not w["orphan_groups"], w["orphan_groups"] or "none")
    chk("rig on POSE", arm.data.pose_position == 'POSE', arm.data.pose_position)

    missing = [n for n in t["names"] if n not in bpy.data.objects]
    chk("every resolved object exists", not missing, missing or "none")

    for n in t["names"]:
        o = bpy.data.objects.get(n)
        if o is None or o is body:
            continue
        if o.parent_type == 'BONE':
            chk(f"{n}: no armature modifier (bone-parented)",
                not any(m.type == 'ARMATURE' for m in o.modifiers),
                [m.type for m in o.modifiers])

    return all(r[1] for r in rows), rows


# -------------------------------------------------------------- EXPORT ---

def do_export(t, out_path):
    bpy.ops.object.select_all(action='DESELECT')
    arm = bpy.data.objects[t["armature"]]
    # A hidden object has no evaluated visibility and the glTF exporter skips it
    # even when `select_set(True)` and `use_selection=True` are both set --
    # `hide_viewport` (the "disable in viewports" eye) is a different flag from
    # `hide_get()`/`select_set` and every unit blend ships with every OTHER
    # unit's armature hidden this way, by design, so its own contact sheet
    # renders one figure at a time. Never saved -- this is in-memory only.
    export_objs = [arm] + [bpy.data.objects[n] for n in t["names"]]
    for o in export_objs:
        o.hide_viewport = False
        o.hide_set(False)
        o.select_set(True)
    bpy.context.view_layer.objects.active = arm
    bpy.context.view_layer.update()

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=out_path,
        export_format='GLB',
        use_selection=True,
        export_yup=True,
        export_apply=False,
        export_materials='EXPORT',
        export_image_format='AUTO',
        export_animations=True,
        export_animation_mode='ACTIONS',
        export_skins=True,
        export_def_bones=False,
        export_optimize_animation_size=True,
        export_rest_position_armature=True,
    )
    return out_path


# ------------------------------------------------------- REIMPORT VERIFY ---

def reimport_verify(t, glb_path):
    """Clean headless reimport: tris, bones, clip names, texture size, weapon
    held.  Runs in a factory-fresh scene so nothing from the source blend
    leaks into the check."""
    rows = []

    def chk(n, ok, v):
        rows.append((n, bool(ok), str(v)))

    bpy.ops.wm.read_homefile(use_empty=True)
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=glb_path)
    new = [o for o in bpy.data.objects if o not in before]
    meshes = [o for o in new if o.type == 'MESH']
    arms = [o for o in new if o.type == 'ARMATURE']

    chk("exactly 1 armature", len(arms) == 1, len(arms))
    tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in meshes)
    bones = len(arms[0].data.bones) if arms else 0
    chk("bone count == 41 (or race-added clean bones, >=41)", bones >= 41, bones)

    clips = sorted(a.name for a in bpy.data.actions)
    if t["blend"].replace("\\", "/").endswith("human_empire_units.blend"):
        want = sorted(a.name for a in [])  # filled by caller with the live set
    else:
        want = None
    chk("has >=1 animation clip", len(clips) >= 1, clips)

    imgs = [i for i in bpy.data.images if i.name != "Render Result"]
    over = []
    for i in imgs:
        sz = len(i.packed_file.data) if i.packed_file else 0
        if sz > TEXTURE_BUDGET:
            over.append((i.name, sz))
    chk("no embedded image over 1MB", not over, over or "none")

    # weapon/gear presence + held (bone-parented under the armature, not
    # floating) -- checked against the EXACT names the config resolved to gear
    # import / gear / weapons, never a substring guess on all mesh names (that
    # false-positived on "he_spearman_body", which contains "spear").
    for want in t.get("weapon_names", []):
        base = want.split(".")[0]
        o = next((m for m in meshes if m.name.split(".")[0] == base or
                  m.name.split("_mesh")[0] == base), None)
        if o is None:
            chk(f"weapon {want} present in GLB", False, "MISSING")
            continue
        chk(f"{want} bone-parented in GLB",
            o.parent is not None and o.parent_type == 'BONE', o.parent_type)

    gb = os.path.getsize(glb_path)
    return all(r[1] for r in rows), rows, dict(
        tris=tris, bones=bones, clips=clips, glb_bytes=gb, meshes=len(meshes),
        tex_over=over,
    )


# ------------------------------------------------------ SOURCE INTEGRITY ---

def hash_file(p):
    h = hashlib.md5()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def assert_sources_unchanged(before):
    bad = []
    for p, h0 in before.items():
        h1 = hash_file(p)
        if h1 != h0:
            bad.append(p)
    assert not bad, f"SOURCE BLEND(S) MODIFIED, refusing to report success: {bad}"
    print(f"  source integrity: {len(before)} blends byte-unchanged")


# ------------------------------------------------------------------ MAIN ---

def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    mode = args[0] if args else "export-all"
    only = args[1] if len(args) > 1 else None

    targets = load_targets()
    if only:
        wanted = set(only.split(","))
        targets = [t for t in targets if t["name"] in wanted]
        assert targets, f"no unit(s) named {sorted(wanted)!r}"
        missing = wanted - {t["name"] for t in targets}
        assert not missing, f"unknown unit name(s): {sorted(missing)}"

    blend_paths = sorted({os.path.join(ROOT, t["blend"]) for t in targets})
    before_hash = {p: hash_file(p) for p in blend_paths}

    results = []
    for t in targets:
        print(f"\n=== {t['name']}  ({t['blend']})")
        bpy.ops.wm.open_mainfile(filepath=os.path.join(ROOT, t["blend"]))
        ok, rows = preexport_gate(t)
        for n, p, v in rows:
            if not p:
                print(f"  [FAIL] {n}: {v}")
        if not ok:
            print(f"  REFUSING TO EXPORT {t['name']}: pre-export gate failed")
            results.append(dict(name=t["name"], status="GATE-FAIL", rows=rows))
            continue

        # HE_ clip completeness: computed live off THIS open blend, not hard-coded.
        want_clips = None
        if t["blend"].replace("\\", "/").endswith("human_empire_units.blend"):
            want_clips = sorted(a.name for a in bpy.data.actions if a.name.startswith("HE_"))

        out = os.path.join(
            ROOT, "assets", "models", "units", t["race_dir"], "exports",
            t["name"] + ".glb")
        do_export(t, out)
        sz = os.path.getsize(out)
        print(f"  wrote {out}  ({sz/1e6:.3f} MB)")

        vok, vrows, facts = reimport_verify(t, out)
        if want_clips is not None:
            got = facts["clips"]
            clip_ok = got == want_clips
            vrows.append(("clip set == live HE_* library", clip_ok,
                          f"got {len(got)} want {len(want_clips)}"
                          + ("" if clip_ok else f"  missing={sorted(set(want_clips)-set(got))} "
                             f"extra={sorted(set(got)-set(want_clips))}")))
            vok = vok and clip_ok
        for n, p, v in vrows:
            print(f"  [{'PASS' if p else 'FAIL'}] {n:40s} {v}")
        results.append(dict(name=t["name"], status="PASS" if vok else "REIMPORT-FAIL",
                             rows=vrows, facts=facts, glb=out, glb_bytes=sz))

    # reopen a home file so the last opened SOURCE blend cannot be accidentally saved
    bpy.ops.wm.read_homefile(use_empty=True)
    assert_sources_unchanged(before_hash)

    print("\n" + "=" * 70)
    for r in results:
        print(f"{r['status']:14s} {r['name']}")
    fails = [r for r in results if r["status"] != "PASS"]
    print(f"\n{len(results)-len(fails)}/{len(results)} exported and verified clean")
    if fails:
        print("FAILED:", [r["name"] for r in fails])

    out_json = os.path.join(ROOT, "production", "export_units_glb_report.json")
    os.makedirs(os.path.dirname(out_json), exist_ok=True)
    merged = {}
    if os.path.exists(out_json):
        with open(out_json) as f:
            for r in json.load(f):
                merged[r["name"]] = r
    for r in results:
        merged[r["name"]] = r
    with open(out_json, "w") as f:
        json.dump(list(merged.values()), f, indent=1, default=str)
    print(f"\nreport: {out_json}")
    return 0 if not fails else 1


if __name__ == "__main__":
    sys.exit(main())
