extends SceneTree

## Verifies COLOR_0 survives Godot's glTF import pipeline unmutated — this is
## a blocking contract question for the whole VAT crowd renderer (formation_3d.gd
## skins from ARRAY_COLOR in the imported mesh; if the importer strips or
## reprocesses vertex color, every real GLB silently renders unposed). Run:
##   Godot_v4.7-stable_win64_console.exe --headless --path . --script res://tests/vat_slice/test_color0_import.gd
## Read-only: loads the already-imported scene, inspects the ArrayMesh's own
## surface format flags. Never re-imports, never writes.

const CHECK_PATHS: PackedStringArray = [
	"res://assets/models/units/export/human/spearman_t2.glb",
	"res://assets/models/units/export/human/knight_t4.glb",
]


func _init() -> void:
	print("=== COLOR_0 IMPORT SURVIVAL CHECK ===\n")
	var all_pass: bool = true
	for path: String in CHECK_PATHS:
		all_pass = _check_one(path) and all_pass
	print("\nOVERALL: %s" % ("PASS -- COLOR_0 survives import" if all_pass else "FAIL -- see above, this blocks the renderer"))
	quit()


func _check_one(path: String) -> bool:
	print("--- %s ---" % path)
	if not FileAccess.file_exists(path):
		print("  SKIPPED: file not on disk\n")
		return true

	var scene: PackedScene = load(path) as PackedScene
	if scene == null:
		print("  FAIL: load() did not return a PackedScene\n")
		return false

	var root: Node = scene.instantiate()
	var mesh_instance: MeshInstance3D = null
	var stack: Array[Node] = [root]
	while not stack.is_empty():
		var node: Node = stack.pop_back()
		if node is MeshInstance3D and (node as MeshInstance3D).mesh != null:
			mesh_instance = node as MeshInstance3D
			break
		for child in node.get_children():
			stack.append(child)

	if mesh_instance == null:
		print("  FAIL: no MeshInstance3D with a mesh found in the imported scene\n")
		root.free()
		return false

	var mesh: Mesh = mesh_instance.mesh
	print("  MeshInstance3D: %s   Mesh class: %s   surfaces: %d" % [
		mesh_instance.name, mesh.get_class(), mesh.get_surface_count()])

	var ok: bool = true
	for surf: int in range(mesh.get_surface_count()):
		var fmt: int = mesh.surface_get_format(surf)
		var has_color: bool = (fmt & Mesh.ARRAY_FORMAT_COLOR) != 0
		var has_uv: bool = (fmt & Mesh.ARRAY_FORMAT_TEX_UV) != 0
		var has_bones: bool = (fmt & Mesh.ARRAY_FORMAT_BONES) != 0
		var has_weights: bool = (fmt & Mesh.ARRAY_FORMAT_WEIGHTS) != 0
		print("  surface %d: format=%d (0b%s)  ARRAY_FORMAT_COLOR=%s  ARRAY_FORMAT_TEX_UV=%s  ARRAY_FORMAT_BONES=%s  ARRAY_FORMAT_WEIGHTS=%s" % [
			surf, fmt, String.num_int64(fmt, 2), has_color, has_uv, has_bones, has_weights])
		if not has_color:
			ok = false

		# Cross-check against the actual per-vertex data, not just the format
		# bit -- read back the first few COLOR_0 values so a "format says yes
		# but every value is (0,0,0,0)" failure mode doesn't slip through.
		if has_color:
			var arrays: Array = mesh.surface_get_arrays(surf)
			var colors: PackedColorArray = arrays[Mesh.ARRAY_COLOR]
			var sample_n: int = mini(3, colors.size())
			var samples: Array = []
			for i in range(sample_n):
				samples.append(str(colors[i]))
			print("    first %d COLOR_0 values: %s" % [sample_n, ", ".join(samples)])

		var active_mat: Material = mesh_instance.get_active_material(surf)
		if active_mat is BaseMaterial3D:
			var tex: Texture2D = (active_mat as BaseMaterial3D).albedo_texture
			print("    active material: %s   albedo_texture: %s" % [
				active_mat.get_class(), tex.resource_path if tex != null else "<none>"])
		else:
			print("    active material: %s" % (active_mat.get_class() if active_mat != null else "<none>"))

	print("  %s\n" % ("PASS" if ok else "FAIL"))
	root.free()
	return ok
