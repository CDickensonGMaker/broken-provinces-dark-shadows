"""Measure the ACTUAL state of goblin_units.blend. Read-only: never saves."""
import bpy, os, hashlib, struct

print("=== BLEND ===", bpy.data.filepath)
print("blender", bpy.app.version)

print("\n=== IMAGES ===")
for im in bpy.data.images:
    print(f"  {im.name!r:24s} size={tuple(im.size)} packed={im.packed_file is not None} "
          f"src={im.source} users={im.users} fp={im.filepath}")

print("\n=== MATERIALS ===")
for m in bpy.data.materials:
    imgs = []
    if m.use_nodes:
        for n in m.node_tree.nodes:
            if n.type == 'TEX_IMAGE':
                imgs.append((n.image.name if n.image else None,
                             tuple(n.image.size) if n.image else None, n.interpolation))
    print(f"  {m.name!r:24s} users={m.users} tex={imgs}")

print("\n=== OBJECTS ===")
for o in sorted(bpy.data.objects, key=lambda x: x.name):
    line = f"  {o.name!r:26s} {o.type:9s} scale={tuple(round(v,4) for v in o.scale)}"
    if o.type == 'MESH':
        me = o.data
        tris = sum(len(p.vertices) - 2 for p in me.polygons)
        line += (f" mesh={me.name!r} v={len(me.vertices)} tris={tris}"
                 f" mats={[m.name if m else None for m in me.materials]}"
                 f" uvlayers={[l.name for l in me.uv_layers]}")
    if o.parent:
        line += f" parent={o.parent.name}({o.parent_type}:{o.parent_bone})"
    line += f" mods={[m.type for m in o.modifiers]}"
    print(line)

def uvhash(me):
    l = me.uv_layers.active
    return hashlib.sha1(b"".join(struct.pack("<2f", *d.uv) for d in l.data)).hexdigest()

print("\n=== UV RANGES (normalised + px in BOTH candidate frames) ===")
for o in sorted(bpy.data.objects, key=lambda x: x.name):
    if o.type != 'MESH' or not o.data.uv_layers.active:
        continue
    uv = [d.uv for d in o.data.uv_layers.active.data]
    if not uv:
        continue
    u0, u1 = min(u[0] for u in uv), max(u[0] for u in uv)
    v0, v1 = min(u[1] for u in uv), max(u[1] for u in uv)
    uniq = len({(round(a, 6), round(b, 6)) for a, b in uv})
    # px in the material's actual image frame
    mat = o.data.materials[0] if o.data.materials else None
    im = None
    if mat and mat.use_nodes:
        for n in mat.node_tree.nodes:
            if n.type == 'TEX_IMAGE' and n.image:
                im = n.image
    W, H = (im.size[0], im.size[1]) if im else (0, 0)
    print(f"  {o.name:26s} u[{u0:.5f},{u1:.5f}] v[{v0:.5f},{v1:.5f}] uniq={uniq} "
          f"in01={0<=u0 and u1<=1 and 0<=v0 and v1<=1}")
    if W:
        print(f"      -> CURRENT img {W}x{H}: x[{u0*W:.1f},{u1*W:.1f}] y[{(1-v1)*H:.1f},{(1-v0)*H:.1f}]")
    print(f"      -> if 1228x819 frame: x[{u0*1228:.1f},{u1*1228:.1f}] y[{(1-v1)*819:.1f},{(1-v0)*819:.1f}]")
    print(f"      -> if 256x128 frame : x[{u0*256:.1f},{u1*256:.1f}] y[{(1-v1)*128:.1f},{(1-v0)*128:.1f}]")
    print(f"      uvhash {uvhash(o.data)}")

print("\n=== ARMATURES ===")
for o in bpy.data.objects:
    if o.type == 'ARMATURE':
        print(f"  {o.name} scale={tuple(round(v,4) for v in o.scale)} bones={len(o.data.bones)} "
              f"pose_position={o.data.pose_position}")

print("\n=== WEIGHTS ===")
for o in bpy.data.objects:
    if o.type != 'MESH':
        continue
    arm = [m for m in o.modifiers if m.type == 'ARMATURE']
    if not arm:
        continue
    unw = 0; mn = 9e9; mx = -9e9
    for v in o.data.vertices:
        gs = [g.weight for g in v.groups]
        if not gs:
            unw += 1; continue
        s = sum(gs); mn = min(mn, s); mx = max(mx, s)
    orph = [g.name for g in o.vertex_groups
            if g.name not in {b.name for b in arm[0].object.data.bones}] if arm[0].object else []
    print(f"  {o.name}: unweighted={unw} weightsum min={mn:.4f} max={mx:.4f} orphan_groups={len(orph)}")

print("\n=== HEIGHT / DIMS ===")
for o in bpy.data.objects:
    if o.type == 'MESH' and o.name.startswith("gb_"):
        zs = [(o.matrix_world @ v.co).z for v in o.data.vertices]
        print(f"  {o.name}: z[{min(zs):.4f},{max(zs):.4f}] dims={tuple(round(d,4) for d in o.dimensions)}")

print("\n=== NAME COLLISIONS ===")
bad = [d.name for coll in (bpy.data.objects, bpy.data.materials, bpy.data.images,
                           bpy.data.meshes, bpy.data.actions) for d in coll if ".00" in d.name]
print("  ", bad)

print("\n=== ACTIONS ===")
for a in bpy.data.actions:
    print("  ", a.name, "users", a.users, "fake", a.use_fake_user)
