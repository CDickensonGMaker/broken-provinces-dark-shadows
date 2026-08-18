# Battle Terrain - combines procedural terrain with prop/building spawning
# Uses assets from Catacombs of Gore project
class_name BattleTerrain
extends Node3D

## Emitted once the ground exists AND its props are placed and baked into navigation.
## Anything that spawns units must wait for this - a timer only guesses when the map
## is walkable, and guesses wrong on a big map or a slow machine.
signal terrain_dressed

@export var terrain_size: Vector2 = Vector2(200, 200)
@export var terrain_resolution: int = 64
@export var height_scale: float = 12.0
@export var tree_count: int = 30
@export var building_count: int = 5
@export var prop_count: int = 20
@export var rock_count: int = 15
@export var bush_count: int = 25
@export var spawn_seed: int = -1  # -1 for random
## Siege maps set this true: a rectangular wall circuit is built around the capture-point
## cluster (the defender's holding) with one gate_house on the attacker-facing side.
@export var wall_ring: bool = false
## Measured X span of buildings_joined/wall_large.glb (AABB -1.00..14.95). Segments are
## pitched at usable_length/ceil(n) so they overlap slightly rather than leave nav leaks.
@export var wall_segment_length: float = 15.95
## How far outside the capture-point bounding rect the wall circuit stands.
@export var wall_ring_margin: float = 25.0
## Width of the collider-free opening in the gate wall; gate_house (6.6 m wide) sits in it.
@export var wall_gate_gap: float = 14.0
## Key into BiomeProfiles.PROFILES: drives terrain shape, ground palette and how much of
## each dressing class this map gets. Per-map counts below are the map's own budget; the
## biome multiplier scales them so a desert does not sprout a forest's worth of trees.
@export var biome: String = BiomeProfiles.DEFAULT_BIOME

var terrain: BiomeTerrain
var spawned_objects: Array[Node3D] = []
var cover_objects: Array[Node3D] = []  # Tracked for cover system

## Landmark anchors stamped at CapturePoints; scatter passes keep clear of these.
var _landmark_positions: Array[Vector3] = []
var _landmark_clearances: Array[float] = []
## XZ rect of the wall circuit (position/size in world XZ), zero when no ring built.
var _wall_rect: Rect2 = Rect2()

## Buildings stay out of the deployment strips. Derived from terrain_size rather than
## fixed points, which drifted: two hardcoded coordinates 15 m from the centre guarded
## nothing on a 320 m siege map and blocked the middle of a 160 m village.
const UNIT_EXCLUSION_X_FRACTION: float = 0.30
const UNIT_EXCLUSION_RADIUS: float = 20.0

# Asset paths (local to project)
const ASSETS_PATH = "res://assets/models/"

const TREE_MODELS = [
	"props/kenney_tree_large.glb",
	"props/kenney_tree_shrub.glb",
]

## Civilian scatter palette from the draw-call-optimized kit (one mesh per GLB).
## Weighted by repetition: small dwellings common, manors and big civic pieces rare.
## Walls / keep / towers / temples are deliberately absent - those are landmark and
## siege pieces placed by _spawn_landmarks() / _spawn_wall_ring().
const BUILDING_MODELS = [
	"buildings_joined/hovel.glb",
	"buildings_joined/hovel.glb",
	"buildings_joined/hovel.glb",
	"buildings_joined/cottage.glb",
	"buildings_joined/cottage.glb",
	"buildings_joined/cottage.glb",
	"buildings_joined/house_small.glb",
	"buildings_joined/house_small.glb",
	"buildings_joined/house_small.glb",
	"buildings_joined/house_medium.glb",
	"buildings_joined/house_medium.glb",
	"buildings_joined/house_large.glb",
	"buildings_joined/manor.glb",
	"buildings_joined/house_small_cluster.glb",
	"buildings_joined/house_medium_cluster.glb",
	"buildings_joined/shop.glb",
	"buildings_joined/shop.glb",
	"buildings_joined/blacksmith.glb",
	"buildings_joined/market_stall.glb",
	"buildings_joined/weapons_merchant_stall.glb",
	"buildings_joined/warehouse.glb",
	"buildings_joined/farm.glb",
	"buildings_joined/farm.glb",
	"buildings_joined/windmill.glb",
]

## Landmark model per CapturePoint, keyed on a substring of point_name (first match
## wins - "guild" must sit above "hall" so "Guild Hall" doesn't fall to town_hall).
const LANDMARK_MODELS = {
	"palace": "buildings_joined/castle_keep.glb",
	"keep": "buildings_joined/castle_keep.glb",
	"citadel": "buildings_joined/castle_keep.glb",
	"cathedral": "buildings_joined/temple_harvest.glb",
	"temple": "buildings_joined/temple_harvest.glb",
	"guild": "buildings_joined/guild_adventure.glb",
	"barracks": "buildings_joined/warehouse.glb",
	"treasury": "buildings_joined/bank.glb",
	"gate": "buildings_joined/gate_house.glb",
	"square": "buildings_joined/market_stall_threeinarow.glb",
	"market": "buildings_joined/market_stall_threeinarow.glb",
	"chapel": "buildings_joined/chapel.glb",
	"inn": "buildings_joined/house_large.glb",
}
const LANDMARK_FALLBACK = "buildings_joined/town_hall.glb"

## Uniform scale for landmark models whose authored size dwarfs a battle map.
## castle_keep is 62 x 75 m at scale 1 (measured GLB AABB) - it would swallow a map.
const LANDMARK_SCALE = {
	"castle_keep.glb": 0.35,
}

## Metres (at scale 1) a model's mesh extends below its ground plane - measured from
## the GLB AABBs. The AABB bottom-snap in _spawn_model() would otherwise hoist these
## onto a floating plinth (windmill blade sweep, keep basement).
const MODEL_SINK = {
	"windmill.glb": 5.29,
	"castle_keep.glb": 15.0,
}

const WALL_SEGMENT_MODEL = "buildings_joined/wall_large.glb"        # 15.95 x 2.6 x 2.0 m
const WALL_CORNER_MODEL = "buildings_joined/wall_large_tower_L.glb"  # L-corner, ~9.9 x 10.1 m arms
const WALL_GATE_MODEL = "buildings_joined/gate_house.glb"            # 6.6 x 2.6 x 2.4 m

const PROP_MODELS = [
	"props/kenney_detail_barrel.glb",
	"props/kenney_detail_crate.glb",
	"props/kenney_fence.glb",
	"props/kenney_fence_wood.glb",
	"props/barrel.glb",
	"props/crate.glb",
]


func _ready():
	if spawn_seed >= 0:
		seed(spawn_seed)
	else:
		randomize()

	_create_terrain()
	_create_boundary_walls()

	# Configure AI map bounds based on terrain size
	if AIAutoload:
		AIAutoload.set_map_bounds(terrain_size, 10.0)  # 10 unit margin from edge

	if not terrain.is_terrain_ready():
		await terrain.terrain_ready
	if not is_instance_valid(self):
		return
	_spawn_objects()
	terrain_dressed.emit()


func _create_terrain():
	var terrain_node := BiomeTerrain.new()
	terrain_node.name = "BiomeTerrain"
	terrain_node.terrain_size = terrain_size
	terrain_node.terrain_resolution = terrain_resolution
	terrain_node.height_scale = height_scale
	terrain_node.biome = biome
	terrain_node.terrain_seed = spawn_seed
	add_child(terrain_node)
	terrain = terrain_node


func _create_boundary_walls():
	## Create invisible collision walls around the map perimeter to prevent units from leaving
	var map_half_x = terrain_size.x / 2.0
	var map_half_z = terrain_size.y / 2.0
	var wall_height = 50.0
	var wall_thickness = 2.0

	# Wall definitions: position and size for each wall
	# North wall (negative Z edge)
	# South wall (positive Z edge)
	# West wall (negative X edge)
	# East wall (positive X edge)
	var walls = [
		{"pos": Vector3(0, wall_height / 2.0, -map_half_z - wall_thickness / 2.0),
		 "size": Vector3(terrain_size.x + wall_thickness * 2, wall_height, wall_thickness)},  # North
		{"pos": Vector3(0, wall_height / 2.0, map_half_z + wall_thickness / 2.0),
		 "size": Vector3(terrain_size.x + wall_thickness * 2, wall_height, wall_thickness)},  # South
		{"pos": Vector3(-map_half_x - wall_thickness / 2.0, wall_height / 2.0, 0),
		 "size": Vector3(wall_thickness, wall_height, terrain_size.y + wall_thickness * 2)},  # West
		{"pos": Vector3(map_half_x + wall_thickness / 2.0, wall_height / 2.0, 0),
		 "size": Vector3(wall_thickness, wall_height, terrain_size.y + wall_thickness * 2)},  # East
	]

	for wall_data in walls:
		var wall = StaticBody3D.new()
		wall.name = "BoundaryWall"
		var collision = CollisionShape3D.new()
		var shape = BoxShape3D.new()
		shape.size = wall_data.size
		collision.shape = shape
		wall.add_child(collision)
		wall.position = wall_data.pos
		wall.collision_layer = 1  # Terrain layer
		wall.collision_mask = 0   # Walls don't need to detect anything
		add_child(wall)


func _spawn_objects():
	# Landmarks and walls go down FIRST: the scatter passes read _landmark_positions /
	# _wall_rect to keep clear, and everything here must exist before the nav rebake below.
	_spawn_landmarks()
	if wall_ring:
		_spawn_wall_ring()
	_spawn_trees()
	_spawn_buildings()
	_spawn_props()
	_spawn_rocks()
	_spawn_bushes()

	# Rebake navigation mesh to include spawned buildings as obstacles
	# Buildings are added to "navigation_geometry" group for NavMesh parsing
	if terrain and terrain.has_method("rebake_navigation"):
		# Wait a frame for collision shapes to be ready
		await get_tree().process_frame
		terrain.rebake_navigation()


## How many of a dressing class this map actually gets: the stub's authored count scaled
## by the biome's multiplier, so a desert stub with 20 trees ends up with three cacti.
func _biome_count(base_count: int, multiplier_key: String) -> int:
	var profile: Dictionary = BiomeProfiles.get_profile(biome)
	return int(round(float(base_count) * float(profile.get(multiplier_key, 1.0))))


## A random position that prefers ground the biome says should carry this dressing class.
## Falls back to any position rather than spawning nothing when the zone is scarce.
func _get_zoned_terrain_position(preferred_zones: Array[int], tries: int = 8) -> Vector3:
	var fallback := _get_random_terrain_position()
	if not terrain:
		return fallback
	for i in range(tries):
		var pos := _get_random_terrain_position()
		if terrain.get_zone_at(pos) in preferred_zones:
			return pos
	return fallback


func _spawn_trees():
	var paths: Array[String] = BiomeProfiles.tree_paths(biome)
	for i in range(_biome_count(tree_count, "tree_mult")):
		var model_path: String = paths[randi() % paths.size()]
		var pos := _get_zoned_terrain_position([TerrainZoning.WOODS, TerrainZoning.SCRUB])
		if _in_landmark_clearance(pos) or _near_wall_ring(pos):
			continue
		var tree = _spawn_model(model_path, pos, randf_range(0.8, 1.5))
		if tree:
			# Add cover component to tree
			_add_cover_to_object(tree, CoverObject.CoverType.MEDIUM, 4.0, true)


func _spawn_buildings():
	var building_positions: Array[Vector3] = []
	var min_building_distance = 20.0
	var cluster_radius = 40.0  # Buildings within a cluster spawn within this radius
	var min_cluster_distance = 120.0  # Minimum distance between cluster centers

	var wanted_buildings := _biome_count(building_count, "building_mult")
	if wanted_buildings <= 0:
		return

	# Calculate number of clusters (3-6 buildings per cluster)
	var buildings_per_cluster = randi_range(3, 6)
	var num_clusters = max(1, wanted_buildings / buildings_per_cluster)
	var cluster_centers: Array[Vector3] = []

	# A village surrounds its square: when a "square" CapturePoint exists - or the map
	# has a single objective (the village archetype) - the first cluster centres on it
	# instead of scattering 120 m away from the objective.
	var cps := _get_capture_points()
	for cp in cps:
		if cps.size() == 1 or cp.point_name.to_lower().contains("square"):
			var sq := Vector3(cp.global_position.x, 0.0, cp.global_position.z)
			if terrain:
				sq.y = terrain.get_height_at(sq)
			cluster_centers.append(sq)
			break

	# First, find valid cluster center positions
	for c in range(num_clusters - cluster_centers.size()):
		var attempts = 0
		var center_pos = Vector3.ZERO
		var valid = false

		while not valid and attempts < 50:
			center_pos = _get_zoned_terrain_position([TerrainZoning.LOWLAND, TerrainZoning.OPEN])
			valid = true

			# Check distance from other cluster centers
			for other_center in cluster_centers:
				if center_pos.distance_to(other_center) < min_cluster_distance:
					valid = false
					break

			# Avoid the deployment strips at each end of the X axis
			if valid and absf(center_pos.x) > _deployment_edge() - cluster_radius:
				valid = false

			# Avoid steep slopes
			if valid and terrain:
				var slope = _get_terrain_slope(center_pos)
				if slope > 0.25:
					valid = false

			attempts += 1

		if valid:
			cluster_centers.append(center_pos)

	# Now spawn buildings around each cluster center
	var buildings_spawned = 0
	for cluster_idx in range(cluster_centers.size()):
		var center = cluster_centers[cluster_idx]
		var cluster_building_count = buildings_per_cluster

		# Last cluster gets remaining buildings
		if cluster_idx == cluster_centers.size() - 1:
			cluster_building_count = wanted_buildings - buildings_spawned

		for i in range(cluster_building_count):
			var attempts = 0
			var pos = Vector3.ZERO
			var valid = false

			while not valid and attempts < 30:
				# Spawn within cluster radius of center
				var offset_angle = randf() * TAU
				var offset_dist = randf_range(8.0, cluster_radius)
				var offset_x = cos(offset_angle) * offset_dist
				var offset_z = sin(offset_angle) * offset_dist

				pos = Vector3(center.x + offset_x, 0, center.z + offset_z)
				if terrain:
					pos.y = terrain.get_height_at(pos)

				valid = true

				# Check distance from other buildings
				for other_pos in building_positions:
					if pos.distance_to(other_pos) < min_building_distance:
						valid = false
						break

				# Landmarks anchor the map - random scatter stays out of their clearance,
				# and out of the curtain wall's band on siege maps.
				if valid and (_in_landmark_clearance(pos) or _near_wall_ring(pos)):
					valid = false

				# Avoid steep slopes
				if valid and terrain:
					var slope = _get_terrain_slope(pos)
					if slope > 0.3:
						valid = false

				attempts += 1

			if valid:
				building_positions.append(pos)
				var model_path = ASSETS_PATH + BUILDING_MODELS[randi() % BUILDING_MODELS.size()]
				var building := _spawn_model(model_path, pos, randf_range(0.8, 1.2), true)
				if building:
					# Face the nearest anchor (landmark or map centre) with jitter
					# instead of a pure random spin, so doors point at something.
					building.rotation.y = _face_yaw(pos)
				buildings_spawned += 1


## CapturePoints are siblings under the battle scene. Scanning the parent's children by
## class avoids a _ready ordering race: siblings may not have run add_to_group yet when
## terrain finishes on a fast machine. Group lookup is the fallback for odd scene shapes.
func _get_capture_points() -> Array[CapturePoint]:
	var found: Array[CapturePoint] = []
	var parent := get_parent()
	if parent:
		for child in parent.get_children():
			if child is CapturePoint:
				found.append(child as CapturePoint)
	if found.is_empty() and is_inside_tree():
		for node in get_tree().get_nodes_in_group("capture_points"):
			if node is CapturePoint:
				found.append(node as CapturePoint)
	return found


func _landmark_model_for(point_name: String) -> String:
	var lower := point_name.to_lower()
	for key in LANDMARK_MODELS:
		if lower.contains(key):
			return LANDMARK_MODELS[key]
	return LANDMARK_FALLBACK


func _model_sink(path: String) -> float:
	return float(MODEL_SINK.get(path.get_file(), 0.0))


## Stamp a landmark building AT each CapturePoint so objectives are real places, not
## capture radii over empty grass. Runs before every scatter pass and the nav rebake.
func _spawn_landmarks() -> void:
	for cp in _get_capture_points():
		# On wall-ring maps the circuit builds the real gate; stamping a second
		# gate_house (with a nav-carving box collider) at the gate CP would both
		# duplicate it and block the capture area.
		if wall_ring and cp.point_name.to_lower().contains("gate"):
			continue
		var model_rel: String = _landmark_model_for(cp.point_name)
		var scale_f: float = float(LANDMARK_SCALE.get(model_rel.get_file(), 1.0))
		var pos := Vector3(cp.global_position.x, 0.0, cp.global_position.z)
		if terrain:
			pos.y = terrain.get_height_at(pos)
		# Face the map centre; landmark at dead centre keeps its authored facing.
		var to_center := Vector3.ZERO - pos
		var yaw := 0.0
		if Vector2(to_center.x, to_center.z).length() > 1.0:
			yaw = atan2(to_center.x, to_center.z)
		var building := _spawn_anchored(ASSETS_PATH + model_rel, pos, yaw, scale_f)
		if building:
			var aabb := _get_combined_aabb(building)
			var clearance := maxf(aabb.size.x, aabb.size.z) * 0.5 * scale_f + 6.0
			_landmark_positions.append(pos)
			_landmark_clearances.append(clearance)


## Spawn a model, then re-centre its AABB footprint on pos (kit origins are not centred:
## castle_keep's origin sits 30 m off its middle) and re-snap to terrain height there.
func _spawn_anchored(path: String, pos: Vector3, yaw: float, scale_f: float = 1.0) -> Node3D:
	var scene := _spawn_model(path, pos, scale_f, true)
	if not scene:
		return null
	scene.rotation.y = yaw
	var aabb := _get_combined_aabb(scene)
	var center := (aabb.position + aabb.size * 0.5) * scale_f
	scene.position -= Basis(Vector3.UP, yaw) * Vector3(center.x, 0.0, center.z)
	if terrain:
		var h := terrain.get_height_at(scene.position)
		scene.position.y = h - aabb.position.y * scale_f - _model_sink(path) * scale_f
	return scene


func _in_landmark_clearance(pos: Vector3) -> bool:
	for i in range(_landmark_positions.size()):
		var lp := _landmark_positions[i]
		if Vector2(pos.x - lp.x, pos.z - lp.z).length() < _landmark_clearances[i]:
			return true
	return false


## Within the wall band (8 m either side of the circuit line) nothing may scatter,
## or houses clip through the curtain wall.
func _near_wall_ring(pos: Vector3) -> bool:
	if _wall_rect.size == Vector2.ZERO:
		return false
	var p := Vector2(pos.x, pos.z)
	var d_edge := minf(
		minf(absf(p.x - _wall_rect.position.x), absf(p.x - _wall_rect.end.x)),
		minf(absf(p.y - _wall_rect.position.y), absf(p.y - _wall_rect.end.y)))
	# Only the band matters when the point is near the rect boundary in BOTH axes' range
	var in_x := p.x > _wall_rect.position.x - 8.0 and p.x < _wall_rect.end.x + 8.0
	var in_y := p.y > _wall_rect.position.y - 8.0 and p.y < _wall_rect.end.y + 8.0
	return in_x and in_y and d_edge < 8.0


## Yaw that faces pos toward the nearest landmark (or the map centre when none is
## closer), with +/-15 degrees of jitter so streets don't look machine-ruled.
func _face_yaw(pos: Vector3) -> float:
	var target := Vector3.ZERO
	var best_dist := Vector2(pos.x, pos.z).length()
	for lp in _landmark_positions:
		var d := Vector2(pos.x - lp.x, pos.z - lp.z).length()
		if d < best_dist:
			best_dist = d
			target = lp
	var dir := target - pos
	if Vector2(dir.x, dir.z).length() < 1.0:
		return randf() * TAU
	return atan2(dir.x, dir.z) + randf_range(-PI / 12.0, PI / 12.0)


## Rectangular curtain wall around the capture-point cluster: wall_large runs pitched to
## overlap slightly (never gap - a gap is a navmesh leak), wall_large_tower_L corners,
## and ONE collider-free opening holding the gate_house on the attacker-facing side.
func _spawn_wall_ring() -> void:
	var points := _get_capture_points()
	if points.is_empty():
		return

	# Bounding rect of the objectives, pushed out by the margin, kept inside the map.
	var rect_min := Vector2(INF, INF)
	var rect_max := Vector2(-INF, -INF)
	var gate_cp: CapturePoint = null
	for cp in points:
		var p: Vector3 = cp.global_position
		rect_min = Vector2(minf(rect_min.x, p.x), minf(rect_min.y, p.z))
		rect_max = Vector2(maxf(rect_max.x, p.x), maxf(rect_max.y, p.z))
		if gate_cp == null and cp.point_name.to_lower().contains("gate"):
			gate_cp = cp
	rect_min -= Vector2.ONE * wall_ring_margin
	rect_max += Vector2.ONE * wall_ring_margin
	var lim := Vector2(terrain_size.x, terrain_size.y) * 0.5 - Vector2.ONE * 15.0
	rect_min = rect_min.clamp(-lim, lim)
	rect_max = rect_max.clamp(-lim, lim)
	_wall_rect = Rect2(rect_min, rect_max - rect_min)

	# Corners clockwise from (min,min); yaws align wall_large_tower_L's two arms
	# (+X and -Z at yaw 0) into each corner of the circuit.
	var corners := [
		Vector2(rect_min.x, rect_min.y),
		Vector2(rect_max.x, rect_min.y),
		Vector2(rect_max.x, rect_max.y),
		Vector2(rect_min.x, rect_max.y),
	]
	var corner_yaws := [PI * 1.5, PI, PI * 0.5, 0.0]
	for i in range(4):
		var c: Vector2 = corners[i]
		_spawn_anchored(ASSETS_PATH + WALL_CORNER_MODEL, Vector3(c.x, 0.0, c.y), corner_yaws[i])

	# Gate side: the edge nearest a "gate" CapturePoint; else the +Z (south) edge,
	# which is where every current siege map stages the attacker.
	var gate_edge := 2  # edge index: 0 = north(minZ), 1 = east(maxX), 2 = south(maxZ), 3 = west(minX)
	if gate_cp:
		var gp: Vector3 = gate_cp.global_position
		var dists := [
			absf(gp.z - rect_min.y), absf(gp.x - rect_max.x),
			absf(gp.z - rect_max.y), absf(gp.x - rect_min.x),
		]
		var best := 0
		for e in range(1, 4):
			if dists[e] < dists[best]:
				best = e
		gate_edge = best

	# Edges as (start corner, end corner) pairs matching the index scheme above.
	var edge_pairs := [[0, 1], [1, 2], [3, 2], [0, 3]]
	var corner_arm := 6.0  # keep runs off the corner pieces' arms
	for e in range(4):
		var a: Vector2 = corners[edge_pairs[e][0]] as Vector2
		var b: Vector2 = corners[edge_pairs[e][1]] as Vector2
		var along := (b - a).normalized()
		var edge_len := (b - a).length()
		var start := a + along * corner_arm
		var usable := edge_len - corner_arm * 2.0
		if usable < wall_segment_length * 0.5:
			continue
		var yaw := 0.0 if absf(along.x) > absf(along.y) else PI * 0.5
		if e == gate_edge:
			# Two runs flanking a gap; the gap centres on the gate CapturePoint's
			# projection onto this edge so the objective sits on the gate axis.
			var gap_center := usable * 0.5
			if gate_cp:
				var gp2 := Vector2(gate_cp.global_position.x, gate_cp.global_position.z)
				var t := (gp2 - start).dot(along)
				gap_center = clampf(t, wall_gate_gap, usable - wall_gate_gap)
			_spawn_wall_run(start, along, gap_center - wall_gate_gap * 0.5, yaw)
			_spawn_wall_run(start + along * (gap_center + wall_gate_gap * 0.5), along,
					usable - gap_center - wall_gate_gap * 0.5, yaw)
			var gate_pos_2d := start + along * gap_center
			var gate_pos := Vector3(gate_pos_2d.x, 0.0, gate_pos_2d.y)
			if terrain:
				gate_pos.y = terrain.get_height_at(gate_pos)
			# is_building = false: the gate arch must stay walkable, so the gate_house
			# gets NO synthetic box collider and stays out of the nav bake. The wall gap
			# is the one hole in the circuit's navigation_geometry.
			var gate := _spawn_model(ASSETS_PATH + WALL_GATE_MODEL, gate_pos, 1.0, false)
			if gate:
				gate.rotation.y = yaw
		else:
			_spawn_wall_run(start, along, usable, yaw)


## A straight run of wall_large segments from start_2d along dir_2d (XZ), pitched at
## run_len / ceil(run_len / wall_segment_length) so segments overlap rather than gap.
func _spawn_wall_run(start_2d: Vector2, dir_2d: Vector2, run_len: float, yaw: float) -> void:
	if run_len < wall_segment_length * 0.35:
		return
	var count := int(ceil(run_len / wall_segment_length))
	var pitch := run_len / float(count)
	for i in range(count):
		var center_2d := start_2d + dir_2d * (pitch * (float(i) + 0.5))
		_spawn_anchored(ASSETS_PATH + WALL_SEGMENT_MODEL, Vector3(center_2d.x, 0.0, center_2d.y), yaw)


func _spawn_props():
	for i in range(prop_count):
		var model_path = ASSETS_PATH + PROP_MODELS[randi() % PROP_MODELS.size()]
		var pos = _get_zoned_terrain_position([TerrainZoning.LOWLAND, TerrainZoning.OPEN])
		_spawn_model(model_path, pos, randf_range(0.7, 1.3))


## Distance from the centre line at which the deployment strips begin.
func _deployment_edge() -> float:
	var strip_width: float = terrain_size.x * UNIT_EXCLUSION_X_FRACTION * 0.5
	return terrain_size.x * 0.5 - strip_width - UNIT_EXCLUSION_RADIUS


func _get_random_terrain_position() -> Vector3:
	var margin = 20.0
	var x = randf_range(-terrain_size.x / 2 + margin, terrain_size.x / 2 - margin)
	var z = randf_range(-terrain_size.y / 2 + margin, terrain_size.y / 2 - margin)
	var y = 0.0

	if terrain:
		y = terrain.get_height_at(Vector3(x, 0, z))

	return Vector3(x, y, z)


func _get_terrain_slope(pos: Vector3) -> float:
	if not terrain:
		return 0.0

	var sample_dist = 2.0
	var h_center = terrain.get_height_at(pos)
	var h_left = terrain.get_height_at(pos + Vector3(-sample_dist, 0, 0))
	var h_right = terrain.get_height_at(pos + Vector3(sample_dist, 0, 0))
	var h_front = terrain.get_height_at(pos + Vector3(0, 0, -sample_dist))
	var h_back = terrain.get_height_at(pos + Vector3(0, 0, sample_dist))

	var slope_x = abs(h_right - h_left) / (sample_dist * 2)
	var slope_z = abs(h_back - h_front) / (sample_dist * 2)

	return max(slope_x, slope_z)


func _spawn_model(path: String, pos: Vector3, scale_factor: float = 1.0, is_building: bool = false) -> Node3D:
	# Check if resource exists
	if not ResourceLoader.exists(path):
		push_warning("Model not found: " + path)
		return null

	# Load the GLB as a PackedScene (Godot imports .glb as scenes)
	var packed_scene = load(path) as PackedScene
	if not packed_scene:
		push_warning("Could not load model: " + path)
		return null

	var scene = packed_scene.instantiate()
	if not scene:
		push_warning("Failed to instantiate scene from: " + path)
		return null

	# Scale first
	scene.scale = Vector3.ONE * scale_factor
	scene.rotation.y = randf() * TAU  # Random rotation

	# Configure collision shapes for pathfinding
	if is_building:
		# Replace complex GLB collisions with simple axis-aligned box collision
		# This makes pathfinding around buildings predictable and smooth
		BuildingCollisionHelper.replace_with_box_collision(scene)
		# Belt-and-suspenders: the helper groups the box it creates, but bails without
		# one when it can't find an AABB - whatever StaticBody3D survives must still
		# reach the nav bake or units path straight through the building.
		_add_to_navigation_group(scene)
	else:
		# Non-buildings: configure existing shapes for terrain layer
		_hide_collision_shapes(scene)

	# Add to tree temporarily to calculate AABB
	add_child(scene)

	# Calculate model's bounding box to fix floating objects
	var aabb = _get_combined_aabb(scene)
	var bottom_offset = aabb.position.y * scale_factor  # Bottom of model relative to origin

	# Adjust position so bottom of model sits on terrain. MODEL_SINK counters models
	# whose AABB dips below their true ground plane (windmill blades, keep basement).
	scene.position = Vector3(pos.x, pos.y - bottom_offset - _model_sink(path) * scale_factor, pos.z)

	spawned_objects.append(scene)
	return scene


func _add_to_navigation_group(node: Node) -> void:
	## Add all StaticBody3D children to navigation_geometry group for NavMesh baking
	if node is StaticBody3D:
		node.add_to_group("navigation_geometry")
	for child in node.get_children():
		_add_to_navigation_group(child)


func _get_combined_aabb(node: Node) -> AABB:
	var combined_aabb = AABB()
	var first = true

	for child in node.get_children():
		if child is MeshInstance3D:
			var mesh_inst = child as MeshInstance3D
			if mesh_inst.mesh:
				var child_aabb = mesh_inst.mesh.get_aabb()
				# Transform to parent space
				child_aabb = Transform3D(Basis(), mesh_inst.position) * child_aabb
				if first:
					combined_aabb = child_aabb
					first = false
				else:
					combined_aabb = combined_aabb.merge(child_aabb)

		# Recurse into children
		var child_combined = _get_combined_aabb(child)
		if child_combined.size != Vector3.ZERO:
			if first:
				combined_aabb = child_combined
				first = false
			else:
				combined_aabb = combined_aabb.merge(child_combined)

	return combined_aabb


func _add_cover_to_object(obj: Node3D, cover_type: CoverObject.CoverType, radius: float, blocks_los: bool):
	# Create a CoverObject as a child so it tracks with the visual
	var cover = CoverObject.new()
	cover.cover_type = cover_type
	cover.cover_radius = radius
	cover.blocks_line_of_sight = blocks_los
	obj.add_child(cover)
	cover_objects.append(cover)


func _hide_collision_shapes(node: Node):
	# KEEP collision shapes for navigation/pathfinding, but configure them properly
	# Previously this removed all collisions, causing units to walk through buildings

	for child in node.get_children():
		# Configure StaticBody3D for terrain collision (layer 1)
		if child is StaticBody3D:
			var body = child as StaticBody3D
			body.collision_layer = 1  # Terrain layer - used by nav mesh
			body.collision_mask = 0   # Don't actively collide, just exist as obstacle
		elif child is RigidBody3D or child is CharacterBody3D:
			# Convert physics bodies to static for building obstacles
			var body = child as PhysicsBody3D
			body.collision_layer = 1
			body.collision_mask = 0
		# Hide meshes that are just collision visualizations
		elif child is MeshInstance3D:
			var mesh_inst = child as MeshInstance3D
			if mesh_inst.name.to_lower().contains("collision") or mesh_inst.name.to_lower().contains("col_"):
				mesh_inst.visible = false

		# Recurse into children
		if child.get_child_count() > 0:
			_hide_collision_shapes(child)


func _spawn_rocks():
	for i in range(_biome_count(rock_count, "rock_mult")):
		var pos := _get_zoned_terrain_position([TerrainZoning.ROCKY, TerrainZoning.OPEN])
		var size = randf_range(1.0, 3.0)
		var rock = CoverObject.spawn_rock(self, pos, size)
		cover_objects.append(rock)
		spawned_objects.append(rock)


func _spawn_bushes():
	for i in range(_biome_count(bush_count, "bush_mult")):
		var pos := _get_zoned_terrain_position([TerrainZoning.SCRUB, TerrainZoning.WOODS])
		var bush = CoverObject.spawn_bush(self, pos)
		cover_objects.append(bush)
		spawned_objects.append(bush)


func get_cover_objects() -> Array[Node3D]:
	return cover_objects


func regenerate():
	# Clear existing spawned objects
	for obj in spawned_objects:
		if is_instance_valid(obj):
			obj.queue_free()
	spawned_objects.clear()
	cover_objects.clear()
	_landmark_positions.clear()
	_landmark_clearances.clear()
	_wall_rect = Rect2()

	# Regenerate terrain
	if terrain:
		terrain.regenerate()
		if not terrain.is_terrain_ready():
			await terrain.terrain_ready

	_spawn_objects()
	terrain_dressed.emit()
