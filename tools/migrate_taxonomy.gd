# One-time data migration (2026-08-17): moves race/size/anti-cavalry knowledge out of
# regiment-NAME sniffing and into RegimentData exports, so the engine stops reading
# Warhammer strings at runtime. Name matching happens HERE, once, offline — the only
# place it is legitimate. Also audits ranged regiments for a declared weapon_class,
# because the runtime name-inference fallback is being deleted.
#
#   godot --headless --path . --script tools/migrate_taxonomy.gd
#
# Idempotent: re-running rewrites the same values.
extends SceneTree

const REGIMENT_DIR := "res://battle_system/data/regiments/"

const FACTION_TO_RACE := {
	"empire": "human",
	"dwarf": "dwarf",
	"greenskin": "orc",
	"undead": "undead",
	"skaven": "skaven",
	"woodelf": "elf",
	"neutral": "",
}

const ANTI_CAVALRY_HINTS := ["halb", "pike", "spear", "lance", "schiltron"]
const LARGE_HINTS := ["giant", "dragon", "treeman", "troll", "ogre", "mammoth", "hydra", "wyvern"]

# Faction general spell kits (was color-literal dispatch in regiment.gd)
const GENERAL_SPELLS := {
	"empire": ["hold_the_line", "healing_light", "fireball"],
	"dwarf": ["ancestral_might", "fireball"],
	"greenskin": ["war_bellow", "fireball"],
	"undead": ["dread_aura", "fireball"],
}
const SPELL_DIR := "res://battle_system/data/spells/"


func _init() -> void:
	var changed := 0
	var missing_weapon_class: PackedStringArray = []
	var dir := DirAccess.open(REGIMENT_DIR)
	if dir == null:
		push_error("cannot open " + REGIMENT_DIR)
		quit(1)
		return

	for file in dir.get_files():
		if not file.ends_with(".tres"):
			continue
		var path := REGIMENT_DIR + file
		var data: RegimentData = load(path)
		if data == null:
			push_error("failed to load " + path)
			continue

		var name_lower := data.regiment_name.to_lower()
		var dirty := false

		var race: String = FACTION_TO_RACE.get(data.faction, "")
		if data.race != race:
			data.race = race
			dirty = true

		var anti_cav := _matches(name_lower, ANTI_CAVALRY_HINTS)
		if data.anti_cavalry != anti_cav:
			data.anti_cavalry = anti_cav
			dirty = true

		var large := _matches(name_lower, LARGE_HINTS) or data.unit_type == UnitType.Type.MONSTER
		if data.is_large != large:
			data.is_large = large
			dirty = true

		if data.unit_type == UnitType.Type.GENERAL and data.granted_spells.is_empty():
			var kit: Array = GENERAL_SPELLS.get(data.faction, ["fireball"])
			var spells: Array[SpellData] = []
			for spell_id in kit:
				var spell_path: String = SPELL_DIR + spell_id + ".tres"
				if ResourceLoader.exists(spell_path):
					spells.append(load(spell_path))
			if spells.size() > 0:
				data.granted_spells = spells
				dirty = true

		# Audit: ranged units must declare a weapon class (runtime inference is gone)
		if data.weapon_class == RegimentData.WeaponClass.NONE \
				and (data.ballistic_skill > 0 or data.max_ammo > 0):
			missing_weapon_class.append("%s (%s)" % [file, data.regiment_name])

		if dirty:
			var err := ResourceSaver.save(data, path)
			if err != OK:
				push_error("save failed %s: %d" % [path, err])
			else:
				changed += 1

	print("migrated %d regiment resources" % changed)
	if missing_weapon_class.size() > 0:
		print("RANGED WITHOUT weapon_class (fix these .tres by hand):")
		for entry in missing_weapon_class:
			print("  - " + entry)
	quit(0)


func _matches(name_lower: String, hints: Array) -> bool:
	for hint in hints:
		if hint in name_lower:
			return true
	return false
