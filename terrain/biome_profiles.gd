class_name BiomeProfiles
extends RefCounted

## THE biome table. Eight European battlefield profiles: four base landscapes and a
## rocky-mountain variant of each. A profile is the single place a biome's terrain shape,
## ground palette and dressing densities are declared - a spawner that invents its own
## numbers puts vegetation somewhere the ground does not look like it should be there.
##
## `relief_ratio` is a fraction of the MAP's own `height_scale`, never an absolute height,
## so a biome can never raise a map past what its stub authored.

const DEFAULT_BIOME: String = "grasslands"

const GROUND_DIR: String = "res://assets/textures/terrain/"
const MODEL_DIR: String = "res://assets/models/"

const PROFILES: Dictionary = {
	"grasslands": {
		"preset": TerrainConfig.Preset.ROLLING_HILLS,
		"relief_ratio": 0.55,
		"params": {
			"base_frequency": 0.0022,
			"warp_strength": 26.0,
			"ridge_blend": 0.10,
			"detail_amplitude": 0.05,
			"smoothing_passes": 4,
		},
		"ground": "plains_floor1.png",
		"ground_steep": "rockhill_floor1.png",
		"ground_tint": Color(1.0, 1.0, 1.0),
		"uv_meters": 12.0,
		"woods_bias": -0.24,
		"tree_mult": 0.6,
		"bush_mult": 1.25,
		"rock_mult": 0.5,
		"building_mult": 1.0,
		"trees": ["props/kenney_tree_large.glb", "props/kenney_tree_shrub.glb"],
	},
	"grasslands_rocky": {
		"preset": TerrainConfig.Preset.STEEP_MOUNTAINS,
		"relief_ratio": 0.95,
		"params": {
			"base_frequency": 0.0018,
			"ridge_blend": 0.30,
			"cliff_sharpness": 2.0,
			"smoothing_passes": 3,
		},
		"ground": "rockhill_floor2.png",
		"ground_steep": "cliff.png",
		"ground_tint": Color(0.92, 0.95, 0.86),
		"uv_meters": 10.0,
		"woods_bias": -0.34,
		"tree_mult": 0.4,
		"bush_mult": 0.7,
		"rock_mult": 2.0,
		"building_mult": 0.5,
		"trees": ["props/kenney_tree_shrub.glb", "trees/fir_001.fbx"],
	},
	"river_grasslands": {
		"preset": TerrainConfig.Preset.ROLLING_HILLS,
		"relief_ratio": 0.55,
		"params": {
			"base_frequency": 0.0022,
			"warp_strength": 26.0,
			"ridge_blend": 0.10,
			"detail_amplitude": 0.05,
			"smoothing_passes": 4,
		},
		"ground": "plains_floor1.png",
		"ground_steep": "rockhill_floor1.png",
		"ground_tint": Color(1.0, 1.0, 1.0),
		"uv_meters": 12.0,
		"woods_bias": -0.24,
		"tree_mult": 0.6,
		"bush_mult": 1.25,
		"rock_mult": 0.5,
		"building_mult": 0.8,
		"trees": ["props/kenney_tree_large.glb", "props/kenney_tree_shrub.glb"],
		# See `river_of()` for the field contract. One channel along Z through x ~ 0
		# splits the two deployment sides - the classic river-battle layout. Crossings
		# are BRIDGES (owner ruling 2026-08-17: no crossing water without a bridge).
		"river": {
			"count": 1,
			"width_min": 6.0,
			"width_max": 12.0,
			"crossings": 3,
		},
	},
	"woodlands": {
		"preset": TerrainConfig.Preset.ROLLING_HILLS,
		"relief_ratio": 0.70,
		"params": {
			"base_frequency": 0.0026,
			"warp_strength": 34.0,
			"ridge_blend": 0.14,
			"detail_amplitude": 0.07,
			"smoothing_passes": 3,
		},
		"ground": "plains_floor2.png",
		"ground_steep": "rockhill_floor2.png",
		"ground_tint": Color(0.82, 0.90, 0.74),
		"uv_meters": 11.0,
		"woods_bias": 0.30,
		"tree_mult": 1.6,
		"bush_mult": 1.4,
		"rock_mult": 0.5,
		"building_mult": 0.8,
		"trees": ["props/kenney_tree_large.glb", "trees/fir_001.fbx",
			"props/kenney_tree_shrub.glb"],
	},
	"woodlands_rocky": {
		"preset": TerrainConfig.Preset.STEEP_MOUNTAINS,
		"relief_ratio": 1.0,
		"params": {
			"base_frequency": 0.0017,
			"ridge_blend": 0.32,
			"ridge_threshold": 0.18,
			"cliff_sharpness": 2.2,
		},
		"ground": "rockhill_floor1.png",
		"ground_steep": "cliff.png",
		"ground_tint": Color(0.80, 0.86, 0.72),
		"uv_meters": 10.0,
		"woods_bias": 0.10,
		"tree_mult": 1.0,
		"bush_mult": 0.9,
		"rock_mult": 1.6,
		"building_mult": 0.5,
		"trees": ["trees/fir_001.fbx", "props/kenney_tree_large.glb"],
	},
	"winter": {
		"preset": TerrainConfig.Preset.COASTAL_HILLS,
		"relief_ratio": 0.50,
		"params": {
			"base_frequency": 0.0020,
			"warp_strength": 14.0,
			"detail_amplitude": 0.02,
			"smoothing_passes": 5,
		},
		"ground": "snow_floor1.png",
		"ground_steep": "snow_rock1.png",
		"ground_tint": Color(1.0, 1.0, 1.0),
		"uv_meters": 13.0,
		"woods_bias": -0.10,
		"tree_mult": 0.7,
		"bush_mult": 0.3,
		"rock_mult": 0.6,
		"building_mult": 1.0,
		"trees": ["trees/fir_001.fbx"],
	},
	"winter_rocky": {
		"preset": TerrainConfig.Preset.STEEP_MOUNTAINS,
		"relief_ratio": 1.0,
		"params": {
			"base_frequency": 0.0016,
			"ridge_blend": 0.34,
			"ridge_sharpness": 1.7,
			"cliff_sharpness": 2.4,
		},
		"ground": "snow_rock1.png",
		"ground_steep": "cliff.png",
		"ground_tint": Color(1.0, 1.0, 1.0),
		"uv_meters": 10.0,
		"woods_bias": -0.22,
		"tree_mult": 0.5,
		"bush_mult": 0.2,
		"rock_mult": 1.8,
		"building_mult": 0.4,
		"trees": ["trees/fir_001.fbx"],
	},
	"desert": {
		"preset": TerrainConfig.Preset.PLATEAU,
		"relief_ratio": 0.50,
		"params": {
			"base_frequency": 0.0015,
			"cliff_threshold": 0.16,
			"cliff_sharpness": 5.0,
			"detail_amplitude": 0.04,
			"smoothing_passes": 2,
		},
		"ground": "sand_floor1.png",
		"ground_steep": "sand_rock1.png",
		"ground_tint": Color(1.0, 1.0, 1.0),
		"uv_meters": 14.0,
		"woods_bias": -0.60,
		"tree_mult": 0.15,
		"bush_mult": 0.25,
		"rock_mult": 0.9,
		"building_mult": 0.7,
		"trees": ["props/cactus_001.fbx"],
	},
	"desert_rocky": {
		"preset": TerrainConfig.Preset.STEEP_MOUNTAINS,
		"relief_ratio": 0.95,
		"params": {
			"base_frequency": 0.0017,
			"ridge_blend": 0.30,
			"cliff_threshold": 0.18,
			"cliff_sharpness": 4.0,
			"smoothing_passes": 2,
		},
		"ground": "sand_rock1.png",
		"ground_steep": "cliff.png",
		"ground_tint": Color(1.0, 1.0, 1.0),
		"uv_meters": 11.0,
		"woods_bias": -0.70,
		"tree_mult": 0.1,
		"bush_mult": 0.15,
		"rock_mult": 2.2,
		"building_mult": 0.4,
		"trees": ["props/cactus_001.fbx"],
	},
}


static func names() -> Array:
	return PROFILES.keys()


static func has(biome: String) -> bool:
	return PROFILES.has(biome)


static func get_profile(biome: String) -> Dictionary:
	if PROFILES.has(biome):
		return PROFILES[biome]
	return PROFILES[DEFAULT_BIOME]


static func preset_of(biome: String) -> int:
	return get_profile(biome).get("preset", TerrainConfig.Preset.ROLLING_HILLS)


static func relief_ratio_of(biome: String) -> float:
	var profile: Dictionary = get_profile(biome)
	if profile.has("relief_ratio"):
		return clampf(profile["relief_ratio"], 0.05, 1.0)
	return TerrainConfig.preset_relief_ratio(preset_of(biome))


## The biome's river request, or {} for no river (the default for every biome without a
## "river" key). Fields: count (int, channels per map), width_min/width_max (waterline
## metres), crossings (int, BRIDGE sites per channel - the channel itself is never
## walkable). BiomeTerrain._carve_rivers() consumes it.
static func river_of(biome: String) -> Dictionary:
	return get_profile(biome).get("river", {})


static func ground_texture_path(biome: String) -> String:
	return GROUND_DIR + str(get_profile(biome).get("ground", "plains_floor1.png"))


## Rock/dirt sheet the slope splat shows on steep ground; falls back to the shared cliff
## sheet so every biome always has a steep face even before one is authored.
static func ground_steep_texture_path(biome: String) -> String:
	return GROUND_DIR + str(get_profile(biome).get("ground_steep", "cliff.png"))


## Tree model paths that actually resolved. A biome whose anchor model is missing falls
## back to the shared Kenney trees rather than spawning nothing and reading as a bug.
static func tree_paths(biome: String) -> Array[String]:
	var out: Array[String] = []
	for rel: String in get_profile(biome).get("trees", []):
		var path: String = MODEL_DIR + rel
		if ResourceLoader.exists(path):
			out.append(path)
	if out.is_empty():
		out.append(MODEL_DIR + "props/kenney_tree_large.glb")
	return out
