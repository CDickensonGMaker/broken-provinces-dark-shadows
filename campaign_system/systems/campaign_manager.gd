# Core campaign state management.
# Handles turns, battalions, contracts, generals, and save data.
extends Node

# Preload to ensure class is available
const BattalionDataScript = preload("res://campaign_system/data/battalion_data.gd")

# Campaign state
var company_name: String = "The Black Company"
var current_gold: int = 2000
var turn_number: int = 1
var campaign_seed: int = 0  # Used to seed deterministic weather. Set on new campaign.

# Battalions (1-5 player battalions)
var battalions: Array = []  # Array of BattalionData
var selected_battalion = null  # BattalionData

# === GENERAL TRAIT SYSTEM (Phase 9) ===
var player_general_profile = null  # GeneralProfile - typed dynamically to avoid load order issues
var trait_manager = null  # TraitManager - typed dynamically to avoid load order issues

# Contracts
var active_contract = null  # ContractData when implemented
var completed_contracts: Array[String] = []

# Scene reference
var campaign_map_scene_path: String = "res://campaign_system/scenes/campaign_map.tscn"

# Is campaign mode active
var is_campaign_active: bool = false


func _ready() -> void:
	# Initialize trait manager for general traits system (load at runtime to avoid class_name order issues)
	var TraitManagerScript = load("res://campaign_system/systems/trait_manager.gd")
	trait_manager = TraitManagerScript.new()
	trait_manager.name = "TraitManager"
	add_child(trait_manager)

	# Connect to relevant signals (only if not already connected)
	if CampaignSignals:
		if not CampaignSignals.battalion_selected.is_connected(_on_battalion_selected):
			CampaignSignals.battalion_selected.connect(_on_battalion_selected)
		if not CampaignSignals.turn_ended.is_connected(_on_turn_ended):
			CampaignSignals.turn_ended.connect(_on_turn_ended)
		if not CampaignSignals.battle_returning.is_connected(_on_battle_returning):
			CampaignSignals.battle_returning.connect(_on_battle_returning)


func start_new_campaign() -> void:
	company_name = "The Black Company"
	current_gold = 2000
	turn_number = 1
	campaign_seed = randi()  # New seed every new campaign
	battalions.clear()
	completed_contracts.clear()
	active_contract = null
	is_campaign_active = true

	# Create starting battalion with test regiments
	var starting_battalion = _create_starting_battalion()
	battalions.append(starting_battalion)

	# Create the player's general with random starting traits
	player_general_profile = create_new_general("Commander")
	print("[CampaignManager] Created general '%s' with %d traits" % [
		player_general_profile.general_name,
		player_general_profile.traits.size()
	])

	CampaignSignals.turn_started.emit(turn_number)


func _create_starting_battalion():
	var battalion = BattalionDataScript.new()
	battalion.battalion_id = "battalion_1"
	battalion.battalion_name = "Iron Wolves"
	battalion.map_position = Vector2(360, 520)  # Westervale - player starting region
	battalion.movement_points = 100.0
	battalion.max_movement_points = 100.0

	# Create test regiments
	var swordsmen := RegimentData.new()
	swordsmen.regiment_name = "Iron Wolf Swordsmen"
	swordsmen.unit_type = UnitType.Type.INFANTRY
	swordsmen.max_soldiers = 40
	swordsmen.current_soldiers = 40
	swordsmen.attack = 12
	swordsmen.defense = 12
	swordsmen.set_meta("upkeep_cost", 15)

	var spearmen := RegimentData.new()
	spearmen.regiment_name = "Iron Wolf Spearmen"
	spearmen.unit_type = UnitType.Type.INFANTRY
	spearmen.max_soldiers = 40
	spearmen.current_soldiers = 40
	spearmen.attack = 10
	spearmen.defense = 14
	spearmen.charge_bonus = 8
	spearmen.set_meta("upkeep_cost", 12)

	var archers := RegimentData.new()
	archers.regiment_name = "Iron Wolf Archers"
	archers.unit_type = UnitType.Type.RANGED
	archers.max_soldiers = 30
	archers.current_soldiers = 30
	archers.attack = 6
	archers.defense = 6
	archers.ballistic_skill = 14
	archers.max_ammo = 24
	archers.current_ammo = 24
	archers.range_distance = 40.0
	# A RANGED unit with no weapon_class makes CombatManager push_error and fall
	# back to BOW on every shot (combat_manager.gd:438). These are the STARTING
	# army — the first regiments a new campaign ever fields were malformed, and
	# it only surfaced when contract generation happened to roster them.
	archers.weapon_class = RegimentData.WeaponClass.BOW
	archers.set_meta("upkeep_cost", 18)

	battalion.regiments = [swordsmen, spearmen, archers]
	# 8/24 decree: code-built armies ship explicit tiers or the refit
	# FAIL-on-unset gate names them the moment the tab opens.
	for r: RegimentData in battalion.regiments:
		r.equipment_tier = 2
		r.equipment_tier_cap = 4
	return battalion


func end_turn() -> void:
	# Pay upkeep
	var total_upkeep := get_total_upkeep()
	if current_gold >= total_upkeep:
		current_gold -= total_upkeep
		CampaignSignals.upkeep_paid.emit(total_upkeep)
		CampaignSignals.gold_changed.emit(current_gold, -total_upkeep)
	else:
		CampaignSignals.insufficient_funds.emit(total_upkeep, current_gold)
		# Still deduct what we can
		current_gold = 0
		CampaignSignals.gold_changed.emit(current_gold, -current_gold)

	# Refresh all battalion movement
	for battalion in battalions:
		battalion.refresh_movement()

	# Replenish losses. BattalionData.apply_replenishment() had ZERO call sites
	# — the turn cycle only paid upkeep and refreshed movement — so armies never
	# recovered a single man between battles, ~50 settlement .tres carried
	# base_replenishment values nothing read, and the veterancy dilution rule
	# (the Napoleon trade this whole campaign layer is built around) could never
	# fire because the function containing it was never called.
	_replenish_battalions()

	turn_number += 1
	CampaignSignals.turn_ended.emit(turn_number - 1)
	CampaignSignals.turn_started.emit(turn_number)


## Base fraction of a regiment restored per turn in the field, before any
## settlement or trait bonus. Deliberately small: recovery should feel like a
## reason to hold territory, not a reason to ignore casualties.
const FIELD_REPLENISH_RATE: float = 0.03
## Turns a battalion must wait after a battle before it recovers at all.
const REPLENISH_COOLDOWN_TURNS: int = 1


## Recover losses for every battalion, then tick their post-battle cooldown.
func _replenish_battalions() -> void:
	for battalion in battalions:
		if battalion.replenishment_cooldown > 0:
			battalion.replenishment_cooldown -= 1
			continue

		var rate: float = FIELD_REPLENISH_RATE
		if not battalion.in_friendly_territory:
			rate *= 0.5  # Deep in hostile country, recovery nearly stops.
		# A general's logistics traits speed it up (army_stamina_mod doubles as
		# the "keeps his army in the field" statistic).
		if BattleModifiers and BattleModifiers.is_active():
			rate *= 1.0 + BattleModifiers.get_army_stamina_mod(true)

		var before: int = _battalion_strength(battalion)
		battalion.apply_replenishment(rate)
		var gained: int = _battalion_strength(battalion) - before
		if gained > 0:
			CampaignSignals.replenishment_applied.emit(battalion, gained)


func _battalion_strength(battalion) -> int:
	var total: int = 0
	for regiment in battalion.regiments:
		total += regiment.current_soldiers
	return total


func get_total_upkeep() -> int:
	var total := 0
	for battalion in battalions:
		total += battalion.get_total_upkeep()
	return total


func add_gold(amount: int, source: String = "reward") -> void:
	current_gold += amount
	CampaignSignals.reward_received.emit(amount, source)
	CampaignSignals.gold_changed.emit(current_gold, amount)


func _on_battalion_selected(battalion_node: Node) -> void:
	# Find matching BattalionData
	for battalion in battalions:
		if battalion.battalion_id == battalion_node.battalion_data.battalion_id:
			selected_battalion = battalion
			return


func _on_turn_ended(_turn: int) -> void:
	pass  # Additional turn end logic


func _on_battle_returning(result: Dictionary) -> void:
	is_campaign_active = true

	# Find the battalion that fought (from result, not global selected_battalion)
	var battalion = _find_battalion_by_id(result.get("battalion_id", ""))
	if not battalion:
		battalion = selected_battalion  # Fallback to selected

	# Apply casualties to the correct battalion
	if battalion and result.has("casualties"):
		battalion.apply_battle_casualties(result.casualties)

	# CONTRACT PAYOUT LIVES IN ContractManager ONLY. This handler used to also
	# pay gold_reward and append completed_contracts — both listeners fired on
	# battle_returning, so every contract victory PAID TWICE and logged twice
	# (2026-08-18 loop fix). ContractManager._on_battle_returning is the sole
	# completion owner (it pays, appends to completed_contracts here, and
	# clears its own active_contract).


func _find_battalion_by_id(id: String):
	"""Find battalion by ID for multi-battalion support."""
	if id.is_empty():
		return null
	for b in battalions:
		if b.battalion_id == id:
			return b
	return null


func get_save_data() -> Dictionary:
	var battalion_saves := []
	for battalion in battalions:
		battalion_saves.append({
			"id": battalion.battalion_id,
			"name": battalion.battalion_name,
			"position": {"x": battalion.map_position.x, "y": battalion.map_position.y},
			"movement": battalion.movement_points,
			# Regiment data would need separate serialization
		})

	# Save general profile data
	var general_data: Dictionary = {}
	if player_general_profile:
		general_data = player_general_profile.to_save_data()

	# Contract state (save v2): the loop's income and active contract used to
	# vanish on load. Contract tres templates keep their resource_path, so we
	# save paths and reload the resources.
	var contract_state := {}
	if ContractManager:
		var active = ContractManager.get_active_contract()
		if active and active.resource_path != "":
			contract_state["active_contract_path"] = active.resource_path
		var occupied := {}
		for settlement_id in ContractManager.occupied_settlements:
			var c = ContractManager.occupied_settlements[settlement_id]
			if c and c.resource_path != "":
				occupied[str(settlement_id)] = c.resource_path
		contract_state["occupied_settlements"] = occupied

	return {
		"save_version": 2,
		"company_name": company_name,
		"gold": current_gold,
		"turn": turn_number,
		"campaign_seed": campaign_seed,
		"battalions": battalion_saves,
		"completed_contracts": completed_contracts,
		"general_profile": general_data,
		"contract_state": contract_state,
	}


func load_save_data(data: Dictionary) -> void:
	company_name = data.get("company_name", "The Black Company")
	current_gold = data.get("gold", 2000)
	turn_number = data.get("turn", 1)
	campaign_seed = data.get("campaign_seed", 0)
	completed_contracts = data.get("completed_contracts", [])

	# Sync calendar with restored turn number
	if CampaignCalendar:
		CampaignCalendar.sync_with_turn(turn_number)

	# Load battalions
	battalions.clear()
	var battalion_saves: Array = data.get("battalions", [])
	for bat_data in battalion_saves:
		var battalion = BattalionDataScript.new()
		battalion.battalion_id = bat_data.get("id", "battalion_1")
		battalion.battalion_name = bat_data.get("name", "Unknown Battalion")
		var pos_data: Dictionary = bat_data.get("position", {"x": 500, "y": 500})
		battalion.map_position = Vector2(pos_data.get("x", 500), pos_data.get("y", 500))
		battalion.movement_points = bat_data.get("movement", 100.0)
		battalion.max_movement_points = 100.0

		# Load regiment data (v2 generic field set; reads v1 saves via defaults)
		var regiment_saves: Array = bat_data.get("regiments", [])
		for reg_data in regiment_saves:
			battalion.regiments.append(_deserialize_regiment(reg_data))

		# If no regiments saved, create defaults
		if battalion.regiments.is_empty():
			battalion.regiments = _create_default_regiments()

		battalions.append(battalion)

	# If no battalions loaded, create starting one
	if battalions.is_empty():
		battalions.append(_create_starting_battalion())

	# Restore contract state (save v2)
	var contract_state: Dictionary = data.get("contract_state", {})
	if ContractManager and contract_state.size() > 0:
		var active_path: String = contract_state.get("active_contract_path", "")
		if active_path != "" and ResourceLoader.exists(active_path):
			ContractManager.active_contract = load(active_path)
		var occupied: Dictionary = contract_state.get("occupied_settlements", {})
		ContractManager.occupied_settlements.clear()
		for settlement_id in occupied:
			var c_path: String = occupied[settlement_id]
			if ResourceLoader.exists(c_path):
				ContractManager.occupied_settlements[settlement_id] = load(c_path)

	# Load general profile
	var general_data: Dictionary = data.get("general_profile", {})
	if general_data.size() > 0 and trait_manager:
		var GeneralProfileScript = load("res://campaign_system/data/general_profile.gd")
		player_general_profile = GeneralProfileScript.new()
		player_general_profile.from_save_data(general_data)
		# Resolve trait IDs to actual trait resources
		var trait_ids: Array = general_data.get("trait_ids", [])
		trait_manager.load_profile_traits(player_general_profile, trait_ids)
		print("[CampaignManager] Loaded general '%s' with %d traits" % [
			player_general_profile.general_name,
			player_general_profile.traits.size()
		])
	else:
		# Create new general if none saved
		player_general_profile = create_new_general("Commander")

	is_campaign_active = true


# Save v2: everything gameplay-relevant on a RegimentData, generically. The v1
# hand-picked list dropped 14 of 15 probed fields — loaded armies came back as
# bare-stat generic infantry with no weapons, no sprites, no faction.
const REGIMENT_SAVE_FIELDS: Array[String] = [
	"regiment_name", "unit_type", "faction", "race", "personality", "is_elite",
	"discipline", "attack", "defense", "weapon_skill", "ballistic_skill",
	"strength", "armor", "max_soldiers", "current_soldiers", "base_morale",
	"morale_save", "walk_speed", "run_speed", "charge_speed",
	"charge_speed_distance", "charge_bonus", "mass", "turn_rate",
	"weapon_class", "max_ammo", "current_ammo", "range_distance",
	"breath_cooldown", "default_round_type", "fire_pattern_override",
	"reload_time_override", "scatter_override", "anti_cavalry", "is_large",
	"causes_fear", "causes_terror", "immune_to_psychology", "is_stubborn",
	"is_frenzied", "hates_faction", "sprite_front_direction", "has_aura",
	"aura_radius", "aura_morale_bonus", "hero_trait",
]
const REGIMENT_SAVE_METAS: Array[String] = [
	"upkeep_cost", "veterancy_level", "veterancy_xp",
]

## Exports that are Resources/Textures — saved as PATHS below, not by value,
## and therefore skipped by the reflective sweep.
const REGIMENT_SAVE_SKIP: Array[String] = [
	"sprite_atlas", "granted_spells", "sprite_texture", "unit_card_portrait",
	"artillery_model",
]


## Every storable export on a RegimentData, discovered by REFLECTION.
##
## REGIMENT_SAVE_FIELDS above is a hand-maintained list, and it had already
## drifted: RegimentData carries 59 exports and the list named 46. Silently
## dropped on every campaign save/load were kills_per_wound (HIS specials
## doctrine — trolls and dragons reverted to killing one man per wound),
## aura_casualty_resistance and aura_threshold_bonus (both consumed live), and
## all five artillery_* fields. The v1 list had the same failure before it, per
## the comment above. A hand-written mirror of a growing class WILL drift
## again, so the list is no longer the authority — this is.
func _storable_regiment_fields(regiment: RegimentData) -> Array:
	var fields: Array = []
	for prop in regiment.get_property_list():
		if not (prop.usage & PROPERTY_USAGE_SCRIPT_VARIABLE):
			continue
		if not (prop.usage & PROPERTY_USAGE_STORAGE):
			continue
		var pname: String = prop.name
		if pname in REGIMENT_SAVE_SKIP:
			continue
		fields.append(pname)
	return fields


func _serialize_regiment(regiment: RegimentData) -> Dictionary:
	var out := {}
	for field in _storable_regiment_fields(regiment):
		out[field] = regiment.get(field)
	var metas := {}
	for meta_key in REGIMENT_SAVE_METAS:
		if regiment.has_meta(meta_key):
			metas[meta_key] = regiment.get_meta(meta_key)
	out["metas"] = metas
	# Sub-resources restore by path (atlases/spells are shared, not duplicated,
	# so their resource_path survives the campaign duplicate())
	if regiment.sprite_atlas and regiment.sprite_atlas.resource_path != "":
		out["sprite_atlas_path"] = regiment.sprite_atlas.resource_path
	var spell_paths: Array = []
	for spell in regiment.granted_spells:
		if spell and spell.resource_path != "":
			spell_paths.append(spell.resource_path)
	if spell_paths.size() > 0:
		out["granted_spell_paths"] = spell_paths
	# Renderer identity key (D1 migration, d1_renderer_decree_2026-08-24.md
	# §V.4) — id-keyed replacement for sprite_atlas_path. model_unit_id is
	# already in the reflective sweep above (out[field] = regiment.get(field)),
	# so this only fills the gap for a regiment nobody ever tagged.
	if regiment.model_unit_id == "":
		out["model_unit_id"] = _derive_unit_id(regiment)
	return out


## Mirrors RefitPanel.get_tier_atlas_key's id derivation (campaign_system/ui/
## refit_panel.gd:210-221) so the two id schemes never diverge: resource_path
## survives only on regiments loaded straight from UnitCatalog — duplicate()
## (used at every recruit/spawn site) drops it — so the fallback is a slug of
## regiment_name, which every save has always carried.
func _derive_unit_id(regiment: RegimentData) -> String:
	if regiment.resource_path != "":
		return regiment.resource_path.get_file().get_basename().trim_suffix("_regiment")
	return regiment.regiment_name.to_lower().replace(" ", "_")


func _deserialize_regiment(reg_data: Dictionary) -> RegimentData:
	var regiment := RegimentData.new()
	# Legacy v1 key: "name" instead of "regiment_name"
	if reg_data.has("name"):
		regiment.regiment_name = reg_data["name"]
	# Load by reflection too, so a field added to RegimentData round-trips
	# without anyone remembering to update a list. Old saves simply lack the
	# newer keys and keep their defaults.
	for field in _storable_regiment_fields(regiment):
		if reg_data.has(field):
			regiment.set(field, reg_data[field])
	var metas: Dictionary = reg_data.get("metas", {})
	for meta_key in metas:
		regiment.set_meta(meta_key, metas[meta_key])
	# Save migration (d1_renderer_decree_2026-08-24.md §V.4): a pre-8/25 save
	# only ever wrote sprite_atlas_path and has no "model_unit_id" key, so the
	# reflective load above leaves the default "". Without this the regiment
	# has no renderer identity at all and UnitModelResolver can never find its
	# GLB — backfill it the same way a fresh serialize would.
	if regiment.model_unit_id == "":
		regiment.model_unit_id = _derive_unit_id(regiment)
	var atlas_path: String = reg_data.get("sprite_atlas_path", "")
	if atlas_path != "" and ResourceLoader.exists(atlas_path):
		regiment.sprite_atlas = load(atlas_path)
	for spell_path in reg_data.get("granted_spell_paths", []):
		if ResourceLoader.exists(spell_path):
			regiment.granted_spells.append(load(spell_path))
	return regiment


func _create_default_regiments() -> Array:
	var regiments: Array = []

	var swordsmen := RegimentData.new()
	swordsmen.regiment_name = "Swordsmen"
	swordsmen.unit_type = UnitType.Type.INFANTRY
	swordsmen.max_soldiers = 40
	swordsmen.current_soldiers = 40
	swordsmen.attack = 12
	swordsmen.defense = 12
	swordsmen.equipment_tier = 2
	swordsmen.equipment_tier_cap = 4
	regiments.append(swordsmen)

	return regiments


func save_campaign(save_name: String = "") -> bool:
	## Save the current campaign to a file
	if save_name.is_empty():
		save_name = "campaign_%d" % Time.get_unix_time_from_system()

	var save_dir := "user://saves/"
	if not DirAccess.dir_exists_absolute(save_dir):
		DirAccess.make_dir_recursive_absolute(save_dir)

	var save_path := save_dir + save_name + ".sav"
	var data := get_save_data()

	# Include full regiment data
	var battalion_saves: Array = []
	for battalion in battalions:
		var reg_saves: Array = []
		for regiment in battalion.regiments:
			reg_saves.append(_serialize_regiment(regiment))

		battalion_saves.append({
			"id": battalion.battalion_id,
			"name": battalion.battalion_name,
			"position": {"x": battalion.map_position.x, "y": battalion.map_position.y},
			"movement": battalion.movement_points,
			"regiments": reg_saves,
		})

	data["battalions"] = battalion_saves

	var file := FileAccess.open(save_path, FileAccess.WRITE)
	if not file:
		push_error("Failed to create save file: %s" % save_path)
		return false

	var json_text := JSON.stringify(data, "\t")
	file.store_string(json_text)
	file.close()
	print("Campaign saved to: %s" % save_path)
	return true


# =============================================================================
# GENERAL TRAIT SYSTEM
# =============================================================================

## Create a new general with random starting traits.
## @param name: The general's name
## @return: The created GeneralProfile
func create_new_general(general_name: String):
	if not trait_manager:
		push_error("CampaignManager: TraitManager not initialized")
		return null

	var profile = trait_manager.create_general(general_name)

	# Log the traits for debugging
	for t in profile.traits:
		print("[CampaignManager] General '%s' has trait: %s" % [general_name, t.trait_name])

	return profile


## Get the current player general profile.
func get_player_general():
	return player_general_profile


## Record battle results for the player general.
## Call this after a battle ends.
func record_general_battle(won: bool, kills: int) -> void:
	if not player_general_profile:
		return

	var rank_before: int = player_general_profile.commander_rank
	player_general_profile.record_battle(won, kills)

	if player_general_profile.commander_rank != rank_before:
		CampaignSignals.general_rank_advanced.emit(
			player_general_profile.commander_rank,
			player_general_profile.get_rank_name())

	# Actually GRANT the traits the general has earned.
	#
	# This used to compute the eligible list and only print() it. Everything
	# below it worked — thresholds, conflict checks, unlocked_traits,
	# save/load — but nothing ever called unlock_trait(), so unlocked_traits
	# stayed empty for an entire campaign and the three unlockable traits
	# (Reserves Master, Siege Master, Tactical Genius) could not be obtained by
	# playing. The general's record was kept faithfully and then announced to a
	# console nobody reads.
	if trait_manager:
		for t in trait_manager.get_unlockable_traits(player_general_profile):
			if not trait_manager.unlock_trait(player_general_profile, t.trait_id):
				continue
			# INTERIM until a trait-selection screen exists: an earned trait is
			# equipped straight away when the general has a free slot. Total War
			# lets the player CHOOSE which earned trait to take, and the pool
			# (unlocked_traits) plus the signal below are already the right shape
			# for that screen — when it lands, drop this auto-equip and let the
			# player pick. Without it the trait would sit in a pool nothing can
			# reach and the progression would still be invisible.
			if player_general_profile.can_add_trait(t):
				player_general_profile.add_trait(t)
			CampaignSignals.general_trait_unlocked.emit(t)


## Add a trait to the player general.
## Returns false if trait cannot be added (conflicts, max traits, etc.)
func add_trait_to_general(trait_id: String, subchoice: int = -1) -> bool:
	if not player_general_profile or not trait_manager:
		return false

	var general_trait = trait_manager.get_trait(trait_id)
	if not general_trait:
		push_warning("CampaignManager: Unknown trait ID: %s" % trait_id)
		return false

	return player_general_profile.add_trait(general_trait, subchoice)


## Remove a trait from the player general.
func remove_trait_from_general(trait_id: String) -> bool:
	if not player_general_profile:
		return false
	return player_general_profile.remove_trait(trait_id)


## Get available traits that the player can choose from (for level-up UI).
func get_available_traits_for_selection() -> Array:
	if not player_general_profile or not trait_manager:
		return []
	return trait_manager.get_available_traits_for_unlock(player_general_profile)
