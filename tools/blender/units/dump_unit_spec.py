"""Dump everything a ROSTER BUILDER needs to clone a unit: hashes, counts, gear
parenting, material wiring, and the pixel rect every island samples.

  blender -b --factory-startup --python dump_unit_spec.py -- <cfg-name>
"""
import os
import sys

import numpy as np
import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import unit_lib as L                                              # noqa: E402

ROOT = r"D:\Projects\BP_RTS_Dark_Shadows"
cfg = L.load_config(os.path.join(os.path.dirname(os.path.abspath(__file__)), "configs",
                                 sys.argv[sys.argv.index("--") + 1] + ".json"))
bpy.ops.wm.open_mainfile(filepath=os.path.join(ROOT, cfg["blend"]))
body = bpy.data.objects[cfg["body"]]
arm = bpy.data.objects[cfg["armature"]]

print(f"## {cfg['name']}   {cfg['blend']}")
print(f"body            {body.name}   fingerprint {L.fingerprint(body)}")
print(f"vhash           {L.vhash(body)}")
print(f"uvhash          {L.uvhash(body)}")
print(f"tris            {sum(len(p.vertices) - 2 for p in body.data.polygons)}")
print(f"raw X span      {max(v.co.x for v in body.data.vertices) - min(v.co.x for v in body.data.vertices):.4f}")
print(f"raw Z range     {min(v.co.z for v in body.data.vertices):.4f} .. {max(v.co.z for v in body.data.vertices):.4f}")
print(f"armature        {arm.name}  bones {len(arm.data.bones)}  scale {tuple(round(s,4) for s in arm.scale)}  "
      f"pose_position {arm.data.pose_position}  loc {tuple(round(v,4) for v in arm.location)}")
w = [sum(g.weight for g in v.groups) for v in body.data.vertices]
print(f"weights         sum {min(w):.4f}..{max(w):.4f}  unweighted {sum(1 for v in body.data.vertices if not v.groups)}")
print(f"materials       {[m.name for m in body.data.materials]}")
for m in body.data.materials:
    if not m:
        continue
    for n in m.node_tree.nodes:
        if n.type == 'TEX_IMAGE' and n.image:
            print(f"  image         {n.image.name} {tuple(n.image.size)} interp={n.interpolation} "
                  f"packed={bool(n.image.packed_file)} file={n.image.filepath}")
        if n.type == 'BSDF_PRINCIPLED':
            print(f"  bsdf          spec={n.inputs['Specular IOR Level'].default_value:.2f} "
                  f"rough={n.inputs['Roughness'].default_value:.2f} metal={n.inputs['Metallic'].default_value:.2f}")
    print(f"  blend         {m.surface_render_method if hasattr(m,'surface_render_method') else '?'}")
print("objects:")
for o in bpy.data.objects:
    if o.type != 'MESH':
        continue
    tri = sum(len(p.vertices) - 2 for p in o.data.polygons)
    mods = [f"{md.type}->{getattr(md,'object',None).name if getattr(md,'object',None) else ''}" for md in o.modifiers]
    print(f"  {o.name:24s} tris {tri:4d}  parent {o.parent.name if o.parent else '-':16s} "
          f"type {o.parent_type if o.parent else '-':6s} bone {o.parent_bone or '-':24s} mods {mods}")
    if o.parent_type == 'BONE':
        print(f"      matrix_basis loc {tuple(round(v,4) for v in o.matrix_basis.translation)} "
              f"world loc {tuple(round(v,4) for v in o.matrix_world.translation)}")
