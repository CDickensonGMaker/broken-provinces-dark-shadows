"""Every number a roster README has to state, measured off the shipped blend.

  blender -b --factory-startup --python dump_roster_facts.py -- human
"""
import os
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import unit_lib as L  # noqa: E402

ROOT = r"D:\Projects\BP_RTS_Dark_Shadows"
CFG_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "configs")
RACE = sys.argv[sys.argv.index("--") + 1]

opened = None
print(f"{'unit':16s} {'fingerprint':22s} {'vhash':9s} {'uvhash':9s} "
      f"{'body':5s} {'helm':5s} {'gear':5s} {'total':6s} x_off  garment  face")
rows = []
for f in sorted(os.listdir(CFG_DIR), key=lambda s: int(s.split("_")[0])):
    if not f.endswith(".json"):
        continue
    cfg = L.load_config(os.path.join(CFG_DIR, f), ROOT)
    if not cfg["name"].startswith(RACE):
        continue
    if opened != cfg["blend"]:
        bpy.ops.wm.open_mainfile(filepath=os.path.join(ROOT, cfg["blend"]))
        opened = cfg["blend"]
    b = bpy.data.objects[cfg["body"]]
    tri = lambda o: sum(len(p.vertices) - 2 for p in o.data.polygons)
    bt = tri(b)
    hm = bpy.data.objects.get(cfg["helm"]["name"]) if cfg.get("helm") else None
    ht = tri(hm) if hm else 0
    gears = ([bpy.data.objects[g["name"]] for g in cfg.get("gear_import", [])]
             + [bpy.data.objects[n] for n in cfg.get("extra_meshes", [])
                if n in bpy.data.objects and n != (cfg.get("helm") or {}).get("name")])
    gt = sum(tri(g) for g in gears)
    arm = bpy.data.objects[cfg["armature"]]
    print(f"{cfg['name'][len(RACE)+1:]:16s} {str(L.fingerprint(b)):22s} {L.vhash(b):9s} "
          f"{L.uvhash(b):9s} {bt:5d} {ht:5d} {gt:5d} {bt+ht+gt:6d} "
          f"{arm.location.x:5.1f}  {cfg.get('garment_cell',''):10s} "
          f"{cfg.get('skin',{}).get('face_cell','')}")
    for g in gears:
        print(f"     gear {g.name:26s} {tri(g):4d} tris  {max(g.dimensions):.4f} m  "
              f"{g.parent_bone}  mats {[m.name for m in g.data.materials]}")
    if hm:
        print(f"     helm {hm.name:26s} {ht:4d} tris  kind={cfg['helm'].get('kind')}  "
              f"basis {tuple(round(v,4) for v in hm.matrix_basis.translation)}")
    sk = cfg.get("skin", {})
    print(f"     cells face {sk.get('face_px')}  arm {sk.get('arm_px')}  "
          f"neck {sk.get('neck_px')}  garment "
          f"{cfg.get('cells', {}).get(cfg.get('garment_cell'))}")

print("\n=== blend objects")
for o in sorted(bpy.data.objects, key=lambda o: o.name):
    print(f"  {o.name:26s} {o.type:9s} {o.parent.name if o.parent else '-'}")
print("=== images")
for i in bpy.data.images:
    if i.name == "Render Result":
        continue
    p = bpy.path.abspath(i.filepath)
    print(f"  {i.name} {tuple(i.size)} packed={bool(i.packed_file)} "
          f"disk={os.path.getsize(p)/1e6:.3f} MB" if os.path.exists(p) else i.name)
print("=== materials", [m.name for m in bpy.data.materials])
