class_name TerrainZoning
extends RefCounted

## THE ground-cover classifier for generated battle terrain. Dressing (trees, rocks,
## bushes, buildings) routes its placement through here so what the player sees matches
## what the terrain is, instead of each spawner rolling its own independent noise.
##
## Pure function of (height, slope, world position, seed): same seed + same cell -> same
## zone, forever. No global RNG, no per-frame draw, no spawn order.

const OPEN := 0      # bare ground, nothing but the odd bush
const SCRUB := 1     # bushes and small rocks
const WOODS := 2     # tree cover
const ROCKY := 3     # boulder fields, no trees
const LOWLAND := 4   # valley floor - the flattest, best building ground

## Lowland is the low fraction of THIS map's own relief, not an absolute height. A map
## whose valleys sit at 12 m has no cells below an absolute gate, and produces no lowland.
const LOWLAND_RELIEF_FRACTION := 0.22

## Patch noise carves coherent thickets and clearings rather than per-cell salt and pepper.
const PATCH_FREQUENCY := 0.035
const OPEN_THRESHOLD := -0.30
const SCRUB_THRESHOLD := 0.05

## Above this slope in degrees the ground reads as rock face regardless of the patch roll.
const ROCK_SLOPE_DEG := 26.0

static var _noise: FastNoiseLite = null
static var _noise_seed: int = 0
static var _lowland_ceiling: float = INF
static var _woods_bias: float = 0.0


## Compute the per-map lowland ceiling ONCE from the heightmap, before any classify().
## `woods_bias` shifts the patch thresholds so a woodland biome reads as forest and a
## desert biome reads as bare from the same noise field.
static func configure(min_height: float, max_height: float, woods_bias: float = 0.0) -> void:
	_lowland_ceiling = min_height + LOWLAND_RELIEF_FRACTION * (max_height - min_height)
	_woods_bias = woods_bias


static func reset() -> void:
	_noise = null
	_noise_seed = 0
	_lowland_ceiling = INF
	_woods_bias = 0.0


static func classify(height: float, slope_deg: float, world_x: float, world_z: float,
		world_seed: int) -> int:
	if slope_deg > ROCK_SLOPE_DEG:
		return ROCKY
	if height < _lowland_ceiling:
		return LOWLAND
	var patch: float = _patch_noise(world_seed).get_noise_2d(world_x, world_z) + _woods_bias
	if patch < OPEN_THRESHOLD:
		return OPEN
	if patch < SCRUB_THRESHOLD:
		return SCRUB
	return WOODS


static func _patch_noise(world_seed: int) -> FastNoiseLite:
	if _noise == null or _noise_seed != world_seed:
		_noise = FastNoiseLite.new()
		_noise.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
		_noise.frequency = PATCH_FREQUENCY
		_noise.seed = world_seed
		_noise_seed = world_seed
	return _noise
