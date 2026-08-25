extends Node3D

## Registered as the CorpseField3D autoload in project.godot, so this script
## carries no class_name — an autoload and a global class cannot share one.
## Type it by preloading the script; reach the live one at /root/CorpseField3D.

## Battlefield-wide VAT corpse pool (decree §III / analysis §4.1). The live
## crowd never plays deaths: Formation3D.kill_soldiers() hands a man here with
## his death clip's index and hand-off time; the shader's non-looping clamp
## (vat_crowd.gdshader, flags bit 0) IS the corpse pose — it plays the fall
## once and holds the final frame forever. Corpses are written once and never
## touched again: zero per-frame CPU.
##
## STILL NOT a project.godot autoload as of the regiment.gd wiring wave
## (2026-08-25, d1_renderer_decree_2026-08-24.md §V.3): project.godot is locked
## while Caleb's editor has this project open, so tests/vat_slice/vat_slice.gd
## instantiates this directly, and in every real battle scene today
## Formation3D.kill_soldiers()'s get_node_or_null("/root/CorpseField3D") lookup
## resolves to null — a clean no-op (corpse hand-off silently skipped, zero
## errors; see that call site). ORCHESTRATOR ACTION (outside this build's edit
## rights): add
##   CorpseField3D="*res://battle_system/rendering/corpse_field_3d.gd"
## to project.godot's [autoload] section so the lookup resolves the way
## /root/CorpseField already does for the sprite path. This script `extends
## Node3D` (declared at the top of this file) — any Node subclass is valid as
## an autoload, so no script change is needed once that line lands.
##
## POOLING: one pool per pool_key (in practice, per resolved GLB path / race+
## tier), each pool a chunked MultiMeshInstance3D list (chunk_size instances
## per chunk) sharing ONE mesh and ONE ShaderMaterial — the SAME material the
## live regiment uses, so the corpse's clip_row[]/clip_len[]/bone_vat uniforms
## already match without re-deriving them.
##
## CAP & RING REUSE: corpse_cap is battlefield-wide. A MultiMesh can only ever
## draw one mesh, so a physical instance SLOT can only be reused by another
## corpse of the SAME pool (same mesh) — reusing race A's slot to draw race
## B's corpse is not something MultiMesh can express. When the globally-oldest
## corpse is evicted and belongs to a different pool than the new arrival, its
## slot is hidden (moved off-frustum) rather than reclaimed; the cap still
## holds because the ring's total size is unchanged. This only leaks chunk
## capacity across pools in a mixed-race battle at the cap — flagged as an
## open question for the bench (§ report item 5): whether per-pool sub-caps
## are worth the extra bookkeeping once real content exists.
##
## Ring-fade is a SIMPLIFICATION this wave: eviction is an instant hide (moved
## to a fixed off-frustum position), not a gradual sink/fade tween — that
## would need a 5th per-instance channel this INSTANCE_CUSTOM layout doesn't
## have room for. "Bodies never fade" is a toggle away per decree §IX.2 by
## simply raising corpse_cap; a true visual fade is future work.

@export var chunk_size: int = 256
@export var corpse_cap: int = 2000
@export var battlefield_half_extent: float = 150.0
@export var battlefield_vertical_margin: float = 60.0

const HIDDEN_POSITION := Vector3(0.0, -9999.0, 0.0)
const FLAG_ONE_SHOT_CLAMP := 1
const FLAG_HIDDEN := 2

var _pools: Dictionary = {}  # pool_key:String -> {mesh, material, chunks:Array[Dictionary]}
var _ring: Array = []        # insertion-ordered {pool_key, chunk_index, local_index}, oldest first


func get_total_corpse_count() -> int:
	return _ring.size()


func get_pool_count() -> int:
	return _pools.size()


func clear_all_corpses() -> void:
	for pool_key in _pools.keys():
		var pool: Dictionary = _pools[pool_key]
		for chunk in (pool["chunks"] as Array):
			var mm: MultiMesh = chunk["multimesh"]
			mm.visible_instance_count = 0
			chunk["used"] = 0
	_ring.clear()


## Hand a dead man to the corpse field. `pool_key` should uniquely identify
## the regiment's resolved mesh (its GLB path in production; the vertical
## slice uses a placeholder-mesh identity string — see vat_slice.gd). Silent
## no-op on a missing mesh/material/clip so a formation with no VAT delivered
## yet never spams errors on every kill.
func add_corpse(pool_key: String, mesh: Mesh, material: ShaderMaterial, world_xform: Transform3D,
		clip_index: int, start_time: float) -> void:
	if mesh == null or material == null or clip_index < 0:
		return

	var pool: Dictionary = _get_or_create_pool(pool_key, mesh, material)
	var slot: Dictionary

	if _ring.size() >= corpse_cap:
		var evicted: Dictionary = _ring.pop_front()
		if String(evicted["pool_key"]) == pool_key:
			slot = evicted
		else:
			_hide_slot(evicted)
			slot = _allocate_slot(pool_key, pool)
	else:
		slot = _allocate_slot(pool_key, pool)

	_ring.append(slot)
	_write_corpse(pool, slot, world_xform, clip_index, start_time)


func _get_or_create_pool(pool_key: String, mesh: Mesh, material: ShaderMaterial) -> Dictionary:
	if _pools.has(pool_key):
		return _pools[pool_key]
	var pool: Dictionary = {"mesh": mesh, "material": material, "chunks": []}
	_pools[pool_key] = pool
	return pool


func _allocate_slot(pool_key: String, pool: Dictionary) -> Dictionary:
	var chunks: Array = pool["chunks"]
	if not chunks.is_empty():
		var last: Dictionary = chunks[chunks.size() - 1]
		var used: int = int(last["used"])
		if used < chunk_size:
			last["used"] = used + 1
			var mm: MultiMesh = last["multimesh"]
			mm.visible_instance_count = maxi(mm.visible_instance_count, used + 1)
			return {"pool_key": pool_key, "chunk_index": chunks.size() - 1, "local_index": used}

	var chunk: Dictionary = _new_chunk(pool["mesh"], pool["material"])
	chunk["used"] = 1
	(chunk["multimesh"] as MultiMesh).visible_instance_count = 1
	chunks.append(chunk)
	return {"pool_key": pool_key, "chunk_index": chunks.size() - 1, "local_index": 0}


func _new_chunk(mesh: Mesh, material: ShaderMaterial) -> Dictionary:
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_custom_data = true
	mm.use_colors = false
	mm.mesh = mesh
	mm.instance_count = chunk_size
	mm.visible_instance_count = 0

	var mmi := MultiMeshInstance3D.new()
	mmi.multimesh = mm
	mmi.material_override = material
	mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
	mmi.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	# Corpses never move once written — a big static box covering the whole
	# battlefield is cheaper to author than tracking a tight per-chunk bound,
	# and correctness (not culling precision) is what a static pool needs.
	mmi.custom_aabb = AABB(
		Vector3(-battlefield_half_extent, -battlefield_vertical_margin, -battlefield_half_extent),
		Vector3(battlefield_half_extent * 2.0, battlefield_vertical_margin * 2.0, battlefield_half_extent * 2.0))
	add_child(mmi)

	for i in chunk_size:
		mm.set_instance_custom_data(i, Color(0.0, 0.0, 0.0, float(FLAG_HIDDEN)))

	return {"mmi": mmi, "multimesh": mm, "used": 0}


func _write_corpse(pool: Dictionary, slot: Dictionary, world_xform: Transform3D,
		clip_index: int, start_time: float) -> void:
	var chunks: Array = pool["chunks"]
	var chunk: Dictionary = chunks[int(slot["chunk_index"])]
	var mm: MultiMesh = chunk["multimesh"]
	var local_index: int = int(slot["local_index"])
	mm.set_instance_transform(local_index, world_xform)
	var custom := Color(float(clip_index), start_time, 0.0, float(FLAG_ONE_SHOT_CLAMP))
	mm.set_instance_custom_data(local_index, custom)


func _hide_slot(slot: Dictionary) -> void:
	var pool_key: String = String(slot["pool_key"])
	if not _pools.has(pool_key):
		return
	var pool: Dictionary = _pools[pool_key]
	var chunks: Array = pool["chunks"]
	var chunk: Dictionary = chunks[int(slot["chunk_index"])]
	var mm: MultiMesh = chunk["multimesh"]
	var local_index: int = int(slot["local_index"])
	mm.set_instance_transform(local_index, Transform3D(Basis.IDENTITY, HIDDEN_POSITION))
	mm.set_instance_custom_data(local_index, Color(0.0, 0.0, 0.0, float(FLAG_HIDDEN)))
