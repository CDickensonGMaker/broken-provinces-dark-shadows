class_name TerrainConfig
extends RefCounted
## THE vertical scale contract for the battle terrain engine.
##
## `WORLD_HEIGHT_MAX` is the largest vertical span, in meters, any battle map may occupy.
## A battle map's own `height_scale` (authored per stub in `scenes/battle_maps/*.tscn`) is
## the map's vertical budget and is clamped here; nothing else may declare a ceiling.
##
## The generator works purely in normalized [0,1] space and has no height scale of its own.
## `relief_ratio` is the fraction of a map's height budget the biome's peak-to-valley relief
## occupies, so a biome can never raise a map past what its stub authored.

const WORLD_HEIGHT_MAX: float = 40.0

## Below this the mesh is flat enough that relief scaling is meaningless.
const MIN_HEIGHT_SCALE: float = 1.0

## Slope in degrees above which regiments cannot hold formation. Deployment bands are
## flattened until they are under this, and it is the nav bake's `agent_max_slope`.
const MAX_WALKABLE_SLOPE: float = 40.0

## Must match `NavigationAgent3D.radius` on `battle_system/nodes/regiment.tscn`.
const AGENT_RADIUS: float = 3.0
const AGENT_HEIGHT: float = 3.0
const AGENT_MAX_CLIMB: float = 1.5

## Nav bake grid. Smaller is more accurate and slower; 0.5 m holds regiment-scale detail.
const NAV_CELL_SIZE: float = 0.5
const NAV_CELL_HEIGHT: float = 0.25

## Vertical margin above and below the terrain in the bake AABB. Tall enough to contain
## props standing on the highest ground; every extra metre is another Recast voxel layer
## across the whole map, so this is deliberately tight.
const NAV_AABB_MARGIN: float = 12.0

enum Preset {
	COASTAL_HILLS,
	RIVER_VALLEY,
	ROLLING_HILLS,
	STEEP_MOUNTAINS,
	PLATEAU,
	CUSTOM,
}


## Fraction of a map's `height_scale` that a preset's peak-to-valley relief should occupy.
## Kept beside WORLD_HEIGHT_MAX because the two are one unit: a preset can never be raised
## without checking it against the cap in the same file.
static func preset_relief_ratio(preset: int) -> float:
	match preset:
		Preset.COASTAL_HILLS:
			return 0.45
		Preset.RIVER_VALLEY:
			return 0.60
		Preset.ROLLING_HILLS:
			return 0.75
		Preset.STEEP_MOUNTAINS:
			return 1.0
		Preset.PLATEAU:
			return 0.85
		_:
			return 0.75


static func clamp_height_scale(height_scale: float) -> float:
	return clampf(height_scale, MIN_HEIGHT_SCALE, WORLD_HEIGHT_MAX)
