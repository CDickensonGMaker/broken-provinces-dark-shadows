# Refit panel — the equipment-tier upgrade loop (§B, 2026-08-24 decree).
# Lists the battalion's regiments with their equipment tier/cap; one purchase
# buys +1 tier, gated by the settlement's forge chain. Effect is armor and
# defense ONLY (8/19 law) — the tiered models get their reason to appear.
class_name RefitPanel
extends Control


signal unit_upgraded(regiment: Resource, upgrade_type: String, cost: int)


# =============================================================================
# LAW (8/19 equipment decree + 8/24 roster decree §B)
# =============================================================================

## Stat effect per tier bought: equipment raises armor + defense ONLY — never
## attack, never WS. Veterancy owns everything else (no compounding).
const ARMOR_PER_TIER: int = 2
const DEFENSE_PER_TIER: int = 1

## Cost scales with the tier being bought (gold = COST_PER_TIER × target tier).
const COST_PER_TIER: int = 150

## t5 is NEVER purchasable (Lord-General-only, 8/19 law).
const MAX_PURCHASABLE_TIER: int = 4

# Building gates — a ladder, mapped honestly to the buildings that exist
# (building_data.gd categories + campaign_system/data/buildings/*.tres):
#   t2 ← BLACKSMITH present            (blacksmith_t1 "Blacksmith")
#   t3 ← ARMORY present                (armory_t1 "Armory")
#   t4 ← ARMORY at building tier ≥ 2   (armory_t2 "Advanced Armory")
# The decree names a "Plate Forge" for the t4 gate; no such building exists in
# the data — Advanced Armory is the honest stand-in until one is authored.
const T4_ARMORY_BUILDING_TIER: int = 2

# Current settlement and battalion
var current_settlement: Resource = null
var current_battalion: Resource = null
var selected_regiment: Resource = null

## Forge chain read from the settlement's buildings (0 = absent).
var _blacksmith_tier: int = 0
var _armory_tier: int = 0

# UI elements
var unit_list: ItemList = null
var upgrade_panel: VBoxContainer = null
var gold_label: Label = null
var no_upgrades_label: Label = null


func _ready() -> void:
	theme = DarkShadowsTheme.create_theme()
	_setup_ui()


func _setup_ui() -> void:
	var frame := PanelContainer.new()
	frame.name = "Frame"
	frame.add_theme_stylebox_override("panel", DarkShadowsTheme.make_frame_panel())
	frame.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	add_child(frame)

	var frame_vbox := VBoxContainer.new()
	frame_vbox.add_theme_constant_override("separation", 0)
	frame.add_child(frame_vbox)

	var header := Label.new()
	header.text = "REFIT & EQUIPMENT"
	header.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	header.add_theme_stylebox_override("normal", DarkShadowsTheme.make_header_strip())
	header.add_theme_font_override("font", DarkShadowsTheme.cinzel_bold())
	header.add_theme_font_size_override("font_size", DarkShadowsTheme.FONT_SIZE_HEADER)
	header.add_theme_color_override("font_color", DarkShadowsTheme.BRIGHT_BRASS)
	frame_vbox.add_child(header)

	var content := PanelContainer.new()
	content.add_theme_stylebox_override("panel", DarkShadowsTheme.make_content_panel())
	content.size_flags_vertical = Control.SIZE_EXPAND_FILL
	frame_vbox.add_child(content)

	var hbox := HBoxContainer.new()
	hbox.add_theme_constant_override("separation", 10)
	content.add_child(hbox)

	# Left side - unit list
	var list_panel := PanelContainer.new()
	list_panel.add_theme_stylebox_override("panel", DarkShadowsTheme.make_content_panel())
	list_panel.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	list_panel.size_flags_stretch_ratio = 0.4
	hbox.add_child(list_panel)

	var list_vbox := VBoxContainer.new()
	list_vbox.add_theme_constant_override("separation", 6)
	list_panel.add_child(list_vbox)

	var list_header := Label.new()
	list_header.text = "Select Unit to Refit"
	list_header.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	list_header.add_theme_font_override("font", DarkShadowsTheme.cinzel_regular())
	list_header.add_theme_color_override("font_color", DarkShadowsTheme.BONE_PARCHMENT)
	list_vbox.add_child(list_header)

	unit_list = ItemList.new()
	unit_list.size_flags_vertical = Control.SIZE_EXPAND_FILL
	unit_list.item_selected.connect(_on_unit_selected)
	list_vbox.add_child(unit_list)

	# Right side - upgrade options
	var upgrade_container := PanelContainer.new()
	upgrade_container.add_theme_stylebox_override("panel", DarkShadowsTheme.make_content_panel())
	upgrade_container.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	upgrade_container.size_flags_stretch_ratio = 0.6
	hbox.add_child(upgrade_container)

	upgrade_panel = VBoxContainer.new()
	upgrade_panel.add_theme_constant_override("separation", 12)
	upgrade_container.add_child(upgrade_panel)

	# Placeholder
	no_upgrades_label = Label.new()
	no_upgrades_label.text = "Select a unit to view its equipment tier"
	no_upgrades_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	no_upgrades_label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	no_upgrades_label.size_flags_vertical = Control.SIZE_EXPAND_FILL
	upgrade_panel.add_child(no_upgrades_label)

	# Gold display at bottom
	gold_label = Label.new()
	gold_label.add_theme_font_override("font", DarkShadowsTheme.spectral_regular())
	gold_label.add_theme_color_override("font_color", DarkShadowsTheme.BRIGHT_BRASS)
	upgrade_panel.add_child(gold_label)


## DarkShadowsTheme has no HSeparator recipe yet — modulate is the
## lightest-touch way to pull the engine-default separator off its stock
## light-gray line and onto the one brass border token.
func _brass_separator() -> HSeparator:
	var sep := HSeparator.new()
	sep.modulate = DarkShadowsTheme.AGED_BRASS
	return sep


func setup(settlement: Resource, battalion: Resource) -> void:
	## Bind the panel to a settlement (for the forge-chain gates) and the
	## battalion whose regiments can be refitted. settlement may be null —
	## no forge in reach means tiers show but nothing is purchasable.
	current_settlement = settlement
	current_battalion = battalion
	selected_regiment = null

	_read_forge_chain()
	_populate_unit_list()
	_update_gold_display()


# =============================================================================
# BUILDING GATES
# =============================================================================

func _read_forge_chain() -> void:
	## Read the settlement's blacksmith/armory chain (highest building tier
	## of each category present).
	_blacksmith_tier = 0
	_armory_tier = 0

	if not current_settlement:
		return

	for building in current_settlement.buildings:
		if building.category == BuildingData.BuildingCategory.ARMORY:
			_armory_tier = maxi(_armory_tier, building.tier)
		elif building.category == BuildingData.BuildingCategory.BLACKSMITH:
			_blacksmith_tier = maxi(_blacksmith_tier, building.tier)


func get_purchasable_ceiling() -> int:
	## Highest equipment tier the local forge chain can produce. The ladder is
	## progressive: each rung requires the ones below it.
	var ceiling: int = 1
	if _blacksmith_tier >= 1:
		ceiling = 2
	if ceiling == 2 and _armory_tier >= 1:
		ceiling = 3
	if ceiling == 3 and _armory_tier >= T4_ARMORY_BUILDING_TIER:
		ceiling = 4
	return mini(ceiling, MAX_PURCHASABLE_TIER)


func _gate_building_name(target_tier: int) -> String:
	## Player-facing name of the building that unlocks purchasing target_tier.
	match target_tier:
		2: return "Blacksmith"
		3: return "Armory"
		4: return "Advanced Armory"
	return "?"


# =============================================================================
# REGIMENT TIER ACCESS (typed field first, the FAIL-on-unset gate)
# =============================================================================

func _get_tier(regiment: Resource) -> int:
	## Current equipment tier. -1 = unset (fails the gate downstream).
	if regiment is RegimentData:
		return regiment.equipment_tier
	return int(regiment.get_meta("equipment_tier", -1))


func _get_tier_cap(regiment: Resource) -> int:
	## Faction/unit ceiling — how far this regiment may EVER be upgraded
	## (Vespera 2, lizard 3, Tegnar 3, horde 5 — one mechanism, five identities).
	if regiment is RegimentData:
		return regiment.equipment_tier_cap
	return int(regiment.get_meta("equipment_tier_cap", -1))


func _is_tier_unset(regiment: Resource) -> bool:
	## The FAIL-on-unset gate (8/19 law, finally live): -1 anywhere is a data
	## error, never a quiet default. Only RegimentData carries the contract;
	## bare mercenary Resources are paid-bloc and never upgrade anyway.
	if not (regiment is RegimentData):
		return false
	return regiment.equipment_tier == -1 or regiment.equipment_tier_cap == -1


func _is_paid(regiment: Resource) -> bool:
	## Paid-bloc swords arrive pre-equipped and never upgrade ("fixed at hire").
	if regiment is RegimentData and regiment.bloc == "paid":
		return true
	return bool(regiment.get_meta("is_mercenary", false))


func _regiment_display_name(regiment: Resource) -> String:
	if regiment is RegimentData:
		return regiment.regiment_name
	return str(regiment.get_meta("regiment_name", "Unknown"))


static func get_tier_atlas_key(regiment: Resource, tier: int) -> String:
	## VISUAL HOOK (§B5): the turntable bridge renders one sprite atlas per tier
	## rung and consumes this key — "<unit_id>_t<tier>" — to pick it at spawn.
	## unit_id is the catalog id (the .tres basename minus "_regiment"); runtime
	## regiments with no resource path fall back to a slug of regiment_name.
	## Until the bridge lands, the tier is shown on the panel rows instead.
	var unit_id: String = ""
	if regiment and regiment.resource_path != "":
		unit_id = regiment.resource_path.get_file().get_basename().trim_suffix("_regiment")
	elif regiment and "regiment_name" in regiment:
		unit_id = str(regiment.regiment_name).to_lower().replace(" ", "_")
	return "%s_t%d" % [unit_id, tier]


# =============================================================================
# UNIT LIST
# =============================================================================

func _populate_unit_list() -> void:
	unit_list.clear()

	if not current_battalion:
		return

	for regiment in current_battalion.regiments:
		var display: String = _regiment_display_name(regiment)
		if _is_tier_unset(regiment):
			push_error("RefitPanel: regiment '%s' has unset equipment_tier/cap (-1) — the FAIL-on-unset gate (8/19 law). Author explicit tiers on its data." % display)
			display += "  [TIER UNSET]"
		elif _is_paid(regiment):
			display += "  [T%d — fixed at hire]" % maxi(_get_tier(regiment), 0)
		else:
			display += "  [T%d/%d]" % [_get_tier(regiment), _get_tier_cap(regiment)]
		unit_list.add_item(display)


func _on_unit_selected(index: int) -> void:
	if not current_battalion:
		return
	if index < 0 or index >= current_battalion.regiments.size():
		return

	selected_regiment = current_battalion.regiments[index]
	_display_upgrade_options()


# =============================================================================
# UPGRADE DISPLAY
# =============================================================================

func _display_upgrade_options() -> void:
	# Clear existing
	for child in upgrade_panel.get_children():
		child.queue_free()

	if not selected_regiment:
		return

	var reg_name: String = _regiment_display_name(selected_regiment)

	# Unit header
	var header := Label.new()
	header.text = "Refit: %s" % reg_name
	header.add_theme_font_override("font", DarkShadowsTheme.cinzel_regular())
	header.add_theme_font_size_override("font_size", 18)
	header.add_theme_color_override("font_color", DarkShadowsTheme.BONE_PARCHMENT)
	upgrade_panel.add_child(header)

	upgrade_panel.add_child(_brass_separator())

	# The FAIL-on-unset gate: -1 is a data error, not a purchase.
	if _is_tier_unset(selected_regiment):
		var err := Label.new()
		err.text = "Equipment tier UNSET on this regiment's data.\nRefit refuses to guess (8/19 law) — fix the unit data."
		err.autowrap_mode = TextServer.AUTOWRAP_WORD
		err.add_theme_color_override("font_color", DarkShadowsTheme.BLOOD_EMBER)
		upgrade_panel.add_child(err)
		_add_footer()
		return

	var tier: int = _get_tier(selected_regiment)
	var cap: int = _get_tier_cap(selected_regiment)

	# Current tier status
	var status := Label.new()
	status.text = "Equipment Tier: %d / %d" % [tier, cap]
	status.add_theme_font_override("font", DarkShadowsTheme.spectral_regular())
	status.add_theme_color_override("font_color", DarkShadowsTheme.BRIGHT_BRASS if tier > 1 else DarkShadowsTheme.BONE_PARCHMENT)
	upgrade_panel.add_child(status)

	upgrade_panel.add_child(_brass_separator())

	# Paid bloc: fixed at hire, no upgrades ever.
	if _is_paid(selected_regiment):
		var paid := Label.new()
		paid.text = "Paid swords arrive pre-equipped — fixed at hire.\nNo upgrades."
		paid.autowrap_mode = TextServer.AUTOWRAP_WORD
		paid.add_theme_color_override("font_color", DarkShadowsTheme.OILED_STEEL)
		upgrade_panel.add_child(paid)
		_add_footer()
		return

	var target_tier: int = tier + 1
	var ceiling: int = get_purchasable_ceiling()

	if tier >= cap:
		var capped := Label.new()
		capped.text = "At its ceiling — tier %d is as far as this unit may ever be equipped." % cap
		capped.autowrap_mode = TextServer.AUTOWRAP_WORD
		capped.add_theme_color_override("font_color", DarkShadowsTheme.OILED_STEEL)
		upgrade_panel.add_child(capped)
	elif target_tier > MAX_PURCHASABLE_TIER:
		var never := Label.new()
		never.text = "Tier 5 is never for sale — Lord-General issue only."
		never.add_theme_color_override("font_color", DarkShadowsTheme.OILED_STEEL)
		upgrade_panel.add_child(never)
	elif target_tier > ceiling:
		var gated := Label.new()
		if not current_settlement:
			gated.text = "No forge in reach — refit requires a settlement with the right buildings."
		else:
			gated.text = "Requires a %s to reach tier %d." % [_gate_building_name(target_tier), target_tier]
		gated.autowrap_mode = TextServer.AUTOWRAP_WORD
		gated.add_theme_color_override("font_color", DarkShadowsTheme.OILED_STEEL)
		upgrade_panel.add_child(gated)
	else:
		var cost: int = _get_upgrade_cost(target_tier)

		var buy_box := HBoxContainer.new()
		upgrade_panel.add_child(buy_box)

		var buy_desc := Label.new()
		buy_desc.text = "Refit to Tier %d  (+%d Armor, +%d Defense)" % [
			target_tier, ARMOR_PER_TIER, DEFENSE_PER_TIER]
		buy_desc.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		buy_box.add_child(buy_desc)

		var buy_button := Button.new()
		buy_button.text = "%d Gold" % cost
		buy_button.disabled = CampaignManager.current_gold < cost
		buy_button.pressed.connect(_on_tier_purchase_pressed.bind(cost))
		buy_box.add_child(buy_button)

	_add_footer()


func _add_footer() -> void:
	# Spacer
	var spacer := Control.new()
	spacer.size_flags_vertical = Control.SIZE_EXPAND_FILL
	upgrade_panel.add_child(spacer)

	upgrade_panel.add_child(_brass_separator())

	var info := Label.new()
	info.text = "Refit raises Armor and Defense only. One purchase = one tier."
	info.autowrap_mode = TextServer.AUTOWRAP_WORD
	info.add_theme_color_override("font_color", DarkShadowsTheme.OILED_STEEL)
	upgrade_panel.add_child(info)

	# Gold display
	gold_label = Label.new()
	gold_label.add_theme_font_override("font", DarkShadowsTheme.spectral_regular())
	gold_label.add_theme_color_override("font_color", DarkShadowsTheme.BRIGHT_BRASS)
	upgrade_panel.add_child(gold_label)
	_update_gold_display()


func _get_upgrade_cost(target_tier: int) -> int:
	## Cost scales with the tier being bought.
	return COST_PER_TIER * target_tier


# =============================================================================
# PURCHASE
# =============================================================================

func _on_tier_purchase_pressed(cost: int) -> void:
	if not selected_regiment:
		return
	if _is_tier_unset(selected_regiment) or _is_paid(selected_regiment):
		return
	if CampaignManager.current_gold < cost:
		return

	var tier: int = _get_tier(selected_regiment)
	var cap: int = _get_tier_cap(selected_regiment)
	var target_tier: int = tier + 1

	# Re-validate every gate at purchase time — the display may be stale.
	if target_tier > cap or target_tier > MAX_PURCHASABLE_TIER \
			or target_tier > get_purchasable_ceiling():
		return

	CampaignManager.current_gold -= cost

	# Effect: armor +2, defense +1 per tier — and NOTHING else (8/19 law).
	# The battalion holds runtime RegimentData copies (never shared .tres), so
	# the stat lands on the campaign copy and serializes by value with the save.
	if selected_regiment is RegimentData:
		selected_regiment.equipment_tier = target_tier
		selected_regiment.armor += ARMOR_PER_TIER
		selected_regiment.defense += DEFENSE_PER_TIER
	# Meta mirrors the typed field — the panel's historical persistence surface,
	# kept so meta-only readers (roster cards, save metas) see the same truth.
	selected_regiment.set_meta("equipment_tier", target_tier)

	unit_upgraded.emit(selected_regiment, "tier", cost)

	# Refresh displays
	_populate_unit_list()
	_display_upgrade_options()


func _update_gold_display() -> void:
	if gold_label and CampaignManager:
		gold_label.text = "Your Gold: %d" % CampaignManager.current_gold


# =============================================================================
# AVAILABILITY (settlement panel / tab wiring)
# =============================================================================

func is_available() -> bool:
	## Refit needs at least a Blacksmith in the settlement's forge chain.
	return get_purchasable_ceiling() >= 2


func get_status_text() -> String:
	if not current_settlement:
		return "Not in controlled territory"

	if not is_available():
		return "No Blacksmith available"

	return "Refit up to Tier %d" % get_purchasable_ceiling()
