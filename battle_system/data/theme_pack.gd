# Themable asset roster for the battle engine.
# Games inject their own pack via set_active(); without one, get_active()
# loads res://battle_system/data/default_theme.tres if it exists, else falls
# back to the in-code defaults below (the original asset paths), so behavior
# is unchanged for this project.
class_name ThemePack
extends Resource

const DEFAULT_THEME_PATH: String = "res://battle_system/data/default_theme.tres"

# Preload to avoid parse-order issues with class_name
const UnitTypeScript = preload("res://battle_system/data/unit_type.gd")

# === HERO EMBLEMS ===
# Faction/side string -> texture path. "default" key is the fallback.
# Also supports "player" and "enemy" for side-based emblems.
@export var hero_emblem_paths: Dictionary[String, String] = {
	"player": "res://assets/ui/hero_emblems/emblem_player.png",
	"enemy": "res://assets/ui/hero_emblems/emblem_enemy.png",
	# 4-race taxonomy (2026-08-17). Textures are inherited placeholders:
	# horde reuses the old greenskin emblem, lizardman the old woodelf emblem.
	"human": "res://assets/ui/hero_emblems/emblem_empire.png",
	"undead": "res://assets/ui/hero_emblems/emblem_undead.png",
	"horde": "res://assets/ui/hero_emblems/emblem_greenskin.png",
	"lizardman": "res://assets/ui/hero_emblems/emblem_woodelf.png",
	# Tegnar (§C5, 2026-08-24): GENERATED placeholder — flat oxblood + tug
	# (horse-tail standard) glyph. Never points at the inherited rip art.
	"tegnar": "res://assets/ui/hero_emblems/emblem_tegnar.png",
	"neutral": "res://assets/ui/hero_emblems/emblem_neutral.png",
	"default": "res://assets/ui/hero_emblems/emblem_default.png",
}

# === REGIMENT BANNERS ===
# Banner textures by unit type (player). Keys are UnitType.Type values.
@export var unit_type_banner_paths: Dictionary[int, String] = {
	UnitTypeScript.Type.INFANTRY: "res://assets/banners/sword_banner_player.png",
	UnitTypeScript.Type.RANGED: "res://assets/banners/archer_banner_player.png",
	UnitTypeScript.Type.CAVALRY: "res://assets/banners/calvary_banner_player.png",
	UnitTypeScript.Type.ARTILLERY: "res://assets/banners/spear_banner_player.png",  # Reuse for artillery
}

# Banner textures by faction (enemy). "empire" key is the generic fallback.
# 4-race taxonomy (2026-08-17). Placeholder textures: horde reuses the old
# ork banner, lizardman reuses the old dwarf banner until real art lands.
@export var faction_banner_paths: Dictionary[String, String] = {
	"horde": "res://assets/banners/ork_units_banner.png",
	"undead": "res://assets/banners/undead_units_banner.png",
	"lizardman": "res://assets/banners/dwarf_units_banner.png",
	# Tegnar (§C5, 2026-08-24): GENERATED placeholder, same class as the emblem.
	"tegnar": "res://assets/banners/tegnar_units_banner.png",
	"human": "res://assets/banners/empire_units_banner.png",
	"bandit": "res://assets/banners/sword_banner_player.png",  # Fallback
	# Legacy fallback key: regiment_banner.gd resolves unknown factions via
	# faction_banners.get("empire", ""). Keep until that fallback is re-keyed.
	"empire": "res://assets/banners/empire_units_banner.png",
}

# Special unit name keyword -> banner path (overrides unit type banners)
@export var special_unit_banner_paths: Dictionary[String, String] = {
	"spearmen": "res://assets/banners/spear_banner_player.png",
	"pikemen": "res://assets/banners/spear_banner_player.png",
	"halberdiers": "res://assets/banners/spear_banner_player.png",
}

# === AUDIO DIRECTORY ROOTS ===
# AudioManager concatenates "dir + filename", so it normalizes these to a
# trailing slash on read.
@export var audio_music_dir: String = "res://assets/audio/music/"
@export var audio_sfx_combat_dir: String = "res://assets/audio/sfx/combat/"
@export var audio_sfx_ui_dir: String = "res://assets/audio/sfx/ui/"
@export var audio_sfx_ambient_dir: String = "res://assets/audio/sfx/ambient/"
@export var audio_voice_orders_dir: String = "res://assets/audio/voice/orders/"
@export var audio_voice_combat_dir: String = "res://assets/audio/voice/combat/"
@export var audio_voice_morale_dir: String = "res://assets/audio/voice/morale/"

static var _active: ThemePack = null


static func set_active(pack: ThemePack) -> void:
	_active = pack


static func get_active() -> ThemePack:
	if _active == null:
		if ResourceLoader.exists(DEFAULT_THEME_PATH):
			_active = load(DEFAULT_THEME_PATH) as ThemePack
		if _active == null:
			# No theme resource shipped - field defaults carry the original paths
			_active = ThemePack.new()
	return _active
