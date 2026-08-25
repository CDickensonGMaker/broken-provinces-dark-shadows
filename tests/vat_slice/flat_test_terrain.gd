extends Node3D

## Minimal terrain stand-in for tests/vat_slice/. Implements the same duck-type
## contract TerrainHelper looks for (get_height_at, get_height_texture,
## get_height_shader_params) and joins the "terrain" group so Formation3D's
## ground-snap path finds it exactly like it would find BiomeTerrain in a real
## battle scene — WITHOUT depending on or editing BiomeTerrain, a pre-existing
## file this build may not touch.
##
## Flat by design (task spec: "one 40-man regiment on flat ground") — the point
## is exercising the ground-snap CODE PATH (heightmap texture bound, uniforms
## set, shader math running), not testing relief. Height is 0.0 everywhere.

@export var terrain_size: Vector2 = Vector2(200.0, 200.0)
@export var terrain_cells: int = 33
@export var terrain_height_scale: float = 15.0

var _height_texture: ImageTexture = null


func _ready() -> void:
	add_to_group("terrain")
	_build_height_texture()
	_build_ground_mesh()


func get_height_at(_world_pos: Vector3) -> float:
	return 0.0


func get_height_texture() -> Texture2D:
	return _height_texture


func get_height_shader_params() -> Dictionary:
	return {
		"terrain_size": terrain_size,
		"terrain_cells": float(terrain_cells),
		"terrain_height_scale": terrain_height_scale,
		"terrain_base_y": 0.0,
	}


## Same decode BiomeTerrain uses (h - 0.5) * scale, so a mid-gray (0.5) texel
## decodes to world height 0.0 everywhere — flat by construction, not by
## special-casing the shader.
func _build_height_texture() -> void:
	var img := Image.create(terrain_cells, terrain_cells, false, Image.FORMAT_RF)
	img.fill(Color(0.5, 0.5, 0.5, 1.0))
	_height_texture = ImageTexture.create_from_image(img)


func _build_ground_mesh() -> void:
	var plane := PlaneMesh.new()
	plane.size = terrain_size
	var material := StandardMaterial3D.new()
	material.albedo_color = Color(0.28, 0.34, 0.22)
	var mi := MeshInstance3D.new()
	mi.mesh = plane
	mi.material_override = material
	add_child(mi)

	var body := StaticBody3D.new()
	var shape := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = Vector3(terrain_size.x, 0.1, terrain_size.y)
	shape.shape = box
	body.position = Vector3(0.0, -0.05, 0.0)
	body.add_child(shape)
	add_child(body)
