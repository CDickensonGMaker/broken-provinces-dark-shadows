## Building Collision Helper
## Replaces complex GLB model collisions with simple axis-aligned box collisions.
## This makes pathfinding around buildings more predictable and easier to navigate.
class_name BuildingCollisionHelper
extends RefCounted


const COLLISION_LAYER_TERRAIN: int = 1
const PADDING: float = 0.5  # Extra margin around AABB for easier navigation


## Replace all collision shapes in a building with a single axis-aligned box collision.
## The box is calculated from the combined AABB of all mesh instances.
static func replace_with_box_collision(building: Node3D) -> void:
	# Calculate combined AABB of all meshes
	var aabb := _get_combined_aabb(building)
	if aabb.size.length_squared() < 0.01:
		push_warning("BuildingCollisionHelper: No valid AABB found for building %s" % building.name)
		return

	# Remove existing collision shapes
	_remove_existing_collisions(building)

	# Create new StaticBody3D with simple BoxShape3D
	var static_body := StaticBody3D.new()
	static_body.name = "NavigationCollision"
	static_body.collision_layer = COLLISION_LAYER_TERRAIN
	static_body.collision_mask = 0  # Don't actively collide, just exist as obstacle
	static_body.add_to_group("navigation_geometry")

	var collision_shape := CollisionShape3D.new()
	collision_shape.name = "BoxCollision"
	var box_shape := BoxShape3D.new()

	# Size with padding on X and Z axes only (keep Y as-is for height)
	box_shape.size = Vector3(
		aabb.size.x + PADDING * 2,
		aabb.size.y,
		aabb.size.z + PADDING * 2
	)

	collision_shape.shape = box_shape
	# Position at center of AABB
	collision_shape.position = aabb.position + aabb.size / 2.0

	static_body.add_child(collision_shape)
	building.add_child(static_body)


## Calculate the combined axis-aligned bounding box of all mesh instances in a node tree.
static func _get_combined_aabb(node: Node) -> AABB:
	var aabbs: Array[AABB] = []
	_collect_mesh_aabbs_recursive(node, aabbs)

	if aabbs.is_empty():
		return AABB()

	var combined := aabbs[0]
	for i in range(1, aabbs.size()):
		combined = combined.merge(aabbs[i])

	return combined


## Recursively collect AABBs from all MeshInstance3D nodes into an array.
static func _collect_mesh_aabbs_recursive(node: Node, aabbs: Array[AABB]) -> void:
	for child in node.get_children():
		if child is MeshInstance3D:
			var mesh_inst := child as MeshInstance3D
			if mesh_inst.mesh:
				var child_aabb := mesh_inst.mesh.get_aabb()
				# Transform AABB to parent space (account for child's local transform)
				var child_transform := mesh_inst.transform
				child_aabb = child_transform * child_aabb
				aabbs.append(child_aabb)

		# Recurse into children
		_collect_mesh_aabbs_recursive(child, aabbs)


## Remove all existing collision shapes from a node tree.
## This clears out complex GLB-embedded collisions before adding our simple box.
static func _remove_existing_collisions(node: Node) -> void:
	var nodes_to_remove: Array[Node] = []

	_collect_collision_nodes(node, nodes_to_remove)

	for collision_node in nodes_to_remove:
		if is_instance_valid(collision_node):
			collision_node.queue_free()


## Recursively collect all StaticBody3D, CollisionShape3D, and physics body nodes.
static func _collect_collision_nodes(node: Node, to_remove: Array[Node]) -> void:
	for child in node.get_children():
		# Mark StaticBody3D and its children for removal
		if child is StaticBody3D or child is RigidBody3D or child is CharacterBody3D:
			to_remove.append(child)
		# Also remove standalone CollisionShape3D nodes
		elif child is CollisionShape3D:
			to_remove.append(child)
		else:
			# Recurse into non-physics children
			_collect_collision_nodes(child, to_remove)


## Get the calculated AABB for a building (for debug visualization).
## Returns the AABB with padding applied.
static func get_collision_aabb(building: Node3D) -> AABB:
	var aabb := _get_combined_aabb(building)
	if aabb.size.length_squared() < 0.01:
		return AABB()

	# Apply padding
	aabb.position -= Vector3(PADDING, 0, PADDING)
	aabb.size += Vector3(PADDING * 2, 0, PADDING * 2)

	return aabb
