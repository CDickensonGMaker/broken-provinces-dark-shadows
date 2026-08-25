# Unit card UI element - displays regiment info like Total War
# Enhanced with: card states, rank chevrons, unit type icons, status indicators,
# improved morale display, and ability cooldown badges
# Re-skinned onto DarkShadowsTheme tokens 2026-08-25 (production/war_room/
# ui_polish_2026-08-25/) - every colour below traces to ui/themes/dark_shadows_theme.gd,
# none are ad-hoc literals. Layout and sizes are unchanged.
class_name UnitCard
extends PanelContainer

const Theme_ := preload("res://ui/themes/dark_shadows_theme.gd")
const DSTooltip_ := preload("res://ui/themes/ds_tooltip.gd")


signal card_clicked(regiment: Regiment)
signal card_right_clicked(regiment: Regiment)
signal card_shift_clicked(regiment: Regiment)  # Multi-select support (add to selection)
signal card_ctrl_clicked(regiment: Regiment)   # Toggle selection support

var regiment: Regiment
var is_selected: bool = false

# === PHASE 2: Simplified background ===
# State communicated via border color only, not background
# Removed STATE_BG_COLORS - was competing with morale bar for attention
const COLOR_BG_NEUTRAL = Color(Theme_.IRON_UMBER, 0.95)  # Neutral dark

# === CARD STATE SYSTEM (Task 1) ===
enum CardState {
	NORMAL,
	SELECTED,
	HOVER,
	TAKING_DAMAGE,
	WAVERING,
	ROUTING,
	DEAD
}

var card_state: CardState = CardState.NORMAL
var _damage_flash_timer: float = 0.0
var _wavering_pulse_timer: float = 0.0
const DAMAGE_FLASH_DURATION: float = 0.8
const DAMAGE_FLASH_SPEED: float = 25.0  # ~4 Hz
const WAVERING_PULSE_SPEED: float = 6.28  # 1 Hz

# State colors — normal/selected share the same quiet brass trim; selection
# reads through the pulsing faction-accent ring (_selection_ring), not a
# border swap (research DO-NOT: "static colour-swap selection").
const COLOR_BORDER_NORMAL = Color(Theme_.AGED_BRASS, 0.6)
const COLOR_BORDER_DAMAGE = Theme_.BLOOD_EMBER
const COLOR_BORDER_WAVERING = Theme_.BRIGHT_BRASS
const COLOR_BORDER_ROUTING = Theme_.OILED_STEEL
const COLOR_MODULATE_ROUTING = Theme_.OILED_STEEL
const COLOR_MODULATE_DEAD = Color(Theme_.OILED_STEEL, 0.5)

# Hover — border brightens to Bright Brass (research §Panel recipe).
const COLOR_BORDER_HOVER = Theme_.BRIGHT_BRASS
const HOVER_TWEEN_DURATION: float = 0.1
const SELECTION_PULSE_DURATION: float = 0.6  # half-cycle; full loop = 1.2s

# === CHEVRON BADGES (Task 2) — rank is read from chevron COUNT (1/2/3),
# so only two brass tiers are needed: standard vs. elite gold ===
const CHEVRON_COLORS = {
	0: Color.TRANSPARENT,                     # FRESH - invisible
	1: Theme_.AGED_BRASS,                     # BLOODED - brass
	2: Theme_.AGED_BRASS,                     # VETERAN - brass
	3: Theme_.BRIGHT_BRASS,                   # ELITE - bright gold
}

# === UNIT TYPE ICONS (Task 3) — distinct chrome tones, no invented hues ===
const UNIT_TYPE_COLORS = {
	UnitType.Type.INFANTRY: Theme_.AGED_BRASS,
	UnitType.Type.CAVALRY: Theme_.BRIGHT_BRASS,
	UnitType.Type.RANGED: Theme_.BONE_PARCHMENT,
	UnitType.Type.ARTILLERY: Theme_.OILED_STEEL,
}

const UNIT_TYPE_LETTERS = {
	UnitType.Type.INFANTRY: "I",
	UnitType.Type.CAVALRY: "C",
	UnitType.Type.RANGED: "R",
	UnitType.Type.ARTILLERY: "A",
}

# Status icon colors — all derived from the five palette tokens (research
# DO-NOT: engine blue anywhere), separated by lightness within each family
# since several can appear side by side in the same badge row.
const COLOR_STATUS_BRACED = Theme_.OILED_STEEL
const COLOR_STATUS_CHARGING = Theme_.BRIGHT_BRASS
const COLOR_STATUS_INSPIRED = Theme_.BRIGHT_BRASS
const COLOR_STATUS_HOLD_FIRE = Theme_.BLOOD_EMBER
const COLOR_STATUS_RUNNING = Theme_.BONE_PARCHMENT
const COLOR_STATUS_SHAKEN = Theme_.BLOOD_EMBER
const COLOR_STATUS_AIMING = Theme_.AGED_BRASS
const COLOR_STATUS_SHOOTING = Theme_.BLOOD_EMBER
const COLOR_STATUS_RELOADING = Theme_.OILED_STEEL

# === MORALE THRESHOLDS (Task 4) ===
const MORALE_STEADY_THRESHOLD: float = 70.0
const MORALE_WAVERING_THRESHOLD: float = 40.0
const MORALE_SHAKEN_THRESHOLD: float = 20.0

# Threshold tick marks on the morale bar — the fill itself is a flat Bone
# Parchment per the TW spec (research: "white bar beneath = morale"); these
# marks are what still communicate the steady/wavering/shaken bands.
const COLOR_MORALE_STEADY = Theme_.BONE_PARCHMENT
const COLOR_MORALE_WAVERING = Theme_.BRIGHT_BRASS
const COLOR_MORALE_SHAKEN = Theme_.AGED_BRASS
const COLOR_MORALE_BROKEN = Theme_.BLOOD_EMBER

# === THE THREE BAR FILLS (research: the one place per-widget colour stays) ===
# Health green is the single new hue this file introduces — a desaturated
# olive that reads as "grim/rugged" rather than an engine-default bright
# green, so it stays legible next to Bright Brass without competing with it.
const COLOR_HEALTH_HEALTHY = Color("#5C7A45")   # olive — belongs to this palette, not stock
const COLOR_HEALTH_WOUNDED = Theme_.BRIGHT_BRASS
const COLOR_HEALTH_CRITICAL = Theme_.BLOOD_EMBER
const COLOR_MORALE_FILL = Theme_.BONE_PARCHMENT
const COLOR_AMMO_NORMAL = Theme_.AGED_BRASS
const COLOR_AMMO_LOW = Theme_.BRIGHT_BRASS
const COLOR_AMMO_EMPTY = Theme_.BLOOD_EMBER

# === PORTRAIT MANIFEST (Blender bust-render pass) ===
const PORTRAIT_DIR := "res://assets/ui/portraits/"
const PORTRAIT_MANIFEST_PATH := PORTRAIT_DIR + "portraits_manifest.json"
static var _portrait_manifest: Dictionary = {}
static var _portrait_manifest_loaded: bool = false
static var _missing_portrait_warned: Dictionary = {}  # unit_id -> true, one warning ever

# UI elements - existing
var portrait_rect: TextureRect
var name_label: Label
var soldier_count_label: Label
var health_bar: ProgressBar
var morale_bar: ProgressBar
var ammo_label: Label
var ammo_bar: ProgressBar
var ammo_warning_label: Label
var ammo_container: VBoxContainer

# UI elements - new
var chevron_container: HBoxContainer  # Phase 2: Hidden, will move to selected panel
var unit_type_edge: ColorRect  # Phase 2: 4px edge indicator for unit type
var status_container: HBoxContainer
var morale_bar_container: Control
var morale_threshold_markers: Array[ColorRect] = []
var morale_cap_marker: ColorRect  # Vertical notch showing morale cap
var morale_cap_shade: ColorRect   # Shaded region above cap
var ability_cooldown_container: HBoxContainer

# Artillery reload UI
var artillery_reload_container: VBoxContainer
var artillery_reload_bar: ProgressBar
var artillery_state_label: Label
var _cached_reload_style: StyleBoxFlat = null

# Regiment state label (shows IDLE, MARCHING, AIMING, etc.)
var regiment_state_label: Label
var _last_regiment_state_text: String = ""

# Ammo warning state
var _ammo_warning_active: bool = false
var _ammo_warning_timer: float = 0.0
var _ammo_empty_warning_played: bool = false
var _ammo_low_warning_played: bool = false
const AMMO_LOW_THRESHOLD: float = 0.25  # 25%
const AMMO_WARNING_FLASH_SPEED: float = 4.0  # Flashes per second

# === CACHED STYLEBOXES (Performance Optimization) ===
# These are created once and reused to avoid per-frame allocations
var _cached_morale_style: StyleBoxFlat = null
var _cached_health_style: StyleBoxFlat = null
var _cached_ammo_style: StyleBoxFlat = null
var _cached_panel_style: StyleBoxFlat = null

# === STATE HASHES FOR DIRTY CHECKING ===
# Only rebuild UI elements when underlying state actually changes
var _last_chevron_level: int = -1
var _last_status_hash: int = -1  # Bitmask: braced|charging|inspired|hold_fire
var _last_morale_band: int = -1  # 0=broken, 1=shaken, 2=wavering, 3=steady
var _last_health_band: int = -1  # 0=critical, 1=low, 2=healthy
var _last_ammo_band: int = -1    # 0=empty, 1=low, 2=normal
var _last_card_state: CardState = CardState.NORMAL
var _last_ability_hash: int = -1

# === THROTTLED UPDATE TIMER ===
var _slow_update_timer: float = 0.0
const SLOW_UPDATE_INTERVAL: float = 0.25  # 4Hz instead of 60Hz for non-critical updates

# === PORTRAIT ===
var portrait_bg: ColorRect
var portrait_accent_overlay: ColorRect

# === SELECTION RING + HOVER TWEENS ===
var _selection_ring: Panel
var _selection_tween: Tween
var _hover_tween: Tween


func _ready():
	_setup_ui()
	mouse_entered.connect(_on_mouse_entered)
	mouse_exited.connect(_on_mouse_exited)

	# Connect to battle signals for card state updates
	if BattleSignals:
		BattleSignals.regiment_attacked.connect(_on_regiment_attacked)
		BattleSignals.regiment_routing.connect(_on_regiment_routing)
		BattleSignals.regiment_rallied.connect(_on_regiment_rallied)
		BattleSignals.stance_changed.connect(_on_stance_changed)
		BattleSignals.formation_type_changed.connect(_on_formation_changed)
		BattleSignals.ability_ready.connect(_on_ability_ready)


func _setup_ui():
	# Unit cards: 85px wide, 145px tall for better readability
	custom_minimum_size = Vector2(85, 145)
	# Ensure this card captures mouse clicks
	mouse_filter = Control.MOUSE_FILTER_STOP
	mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND

	# Phase 2: Main layout is HBox with [type edge | content]
	var main_hbox = HBoxContainer.new()
	main_hbox.add_theme_constant_override("separation", 0)
	main_hbox.mouse_filter = Control.MOUSE_FILTER_PASS
	add_child(main_hbox)

	# Unit type edge (4px left border colored by type)
	unit_type_edge = ColorRect.new()
	unit_type_edge.custom_minimum_size = Vector2(4, 0)
	unit_type_edge.size_flags_vertical = Control.SIZE_EXPAND_FILL
	unit_type_edge.color = UNIT_TYPE_COLORS[UnitType.Type.INFANTRY]  # Default infantry
	unit_type_edge.mouse_filter = Control.MOUSE_FILTER_IGNORE
	main_hbox.add_child(unit_type_edge)

	var vbox = VBoxContainer.new()
	vbox.add_theme_constant_override("separation", 1)
	vbox.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	# Children should pass mouse events to parent (this card)
	vbox.mouse_filter = Control.MOUSE_FILTER_PASS
	main_hbox.add_child(vbox)

	# Portrait area with faction color background
	var portrait_container = Control.new()
	portrait_container.custom_minimum_size = Vector2(75, 55)  # Taller portrait
	portrait_container.mouse_filter = Control.MOUSE_FILTER_PASS
	vbox.add_child(portrait_container)

	# Dark backing behind the portrait (always on) plus a faction-accent tint
	# shown only when no bust art is available (manifest miss or unset unit_id).
	portrait_bg = ColorRect.new()
	portrait_bg.set_anchors_preset(Control.PRESET_FULL_RECT)
	portrait_bg.color = Color(Theme_.INK_SHADOW, 0.9)
	portrait_bg.mouse_filter = Control.MOUSE_FILTER_IGNORE
	portrait_container.add_child(portrait_bg)

	portrait_accent_overlay = ColorRect.new()
	portrait_accent_overlay.set_anchors_preset(Control.PRESET_FULL_RECT)
	portrait_accent_overlay.color = Color(Theme_.AGED_BRASS, 0.35)
	portrait_accent_overlay.mouse_filter = Control.MOUSE_FILTER_IGNORE
	portrait_accent_overlay.visible = false
	portrait_container.add_child(portrait_accent_overlay)

	portrait_rect = TextureRect.new()
	portrait_rect.set_anchors_preset(Control.PRESET_FULL_RECT)
	portrait_rect.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	portrait_rect.mouse_filter = Control.MOUSE_FILTER_PASS
	portrait_container.add_child(portrait_rect)

	# Phase 1: Overlay surface for badges (anchored instead of absolute position)
	var overlay_surface = Control.new()
	overlay_surface.set_anchors_preset(Control.PRESET_FULL_RECT)
	overlay_surface.mouse_filter = Control.MOUSE_FILTER_IGNORE
	portrait_container.add_child(overlay_surface)

	# === CHEVRON BADGES - Phase 2: Hidden (moved to selected unit panel) ===
	chevron_container = HBoxContainer.new()
	chevron_container.set_anchors_preset(Control.PRESET_TOP_LEFT)
	chevron_container.offset_left = 2
	chevron_container.offset_top = 2
	chevron_container.add_theme_constant_override("separation", 1)
	chevron_container.mouse_filter = Control.MOUSE_FILTER_PASS
	chevron_container.visible = false  # Phase 2: Hidden, chevrons shown in selected panel
	overlay_surface.add_child(chevron_container)

	# === UNIT TYPE EDGE (Phase 2) - 4px left edge colored by unit type ===
	# Replaces the corner badge with a subtle peripheral indicator
	unit_type_edge = ColorRect.new()
	unit_type_edge.custom_minimum_size = Vector2(4, 0)
	unit_type_edge.color = UNIT_TYPE_COLORS[UnitType.Type.INFANTRY]  # Default infantry
	unit_type_edge.mouse_filter = Control.MOUSE_FILTER_IGNORE
	# Note: Added to card layout in setup(), not overlay

	# Unit name - readable size
	name_label = Label.new()
	name_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	name_label.add_theme_font_size_override("font_size", 9)
	name_label.clip_text = true  # Clip if too long
	name_label.custom_minimum_size.x = 76
	vbox.add_child(name_label)

	# === REGIMENT STATE LABEL - shows current action ===
	regiment_state_label = Label.new()
	regiment_state_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	regiment_state_label.add_theme_font_size_override("font_size", 7)
	regiment_state_label.add_theme_color_override("font_color", Color(Theme_.BONE_PARCHMENT, 0.6))
	regiment_state_label.text = "IDLE"
	regiment_state_label.custom_minimum_size.x = 76
	vbox.add_child(regiment_state_label)

	# === STATUS ICONS (Task 3) - compact row ===
	status_container = HBoxContainer.new()
	status_container.custom_minimum_size = Vector2(0, 10)
	status_container.add_theme_constant_override("separation", 1)
	status_container.alignment = BoxContainer.ALIGNMENT_CENTER
	status_container.mouse_filter = Control.MOUSE_FILTER_PASS
	vbox.add_child(status_container)

	# Soldier count - smaller
	soldier_count_label = Label.new()
	soldier_count_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	soldier_count_label.add_theme_font_size_override("font_size", 8)
	vbox.add_child(soldier_count_label)

	# Health bar - visible
	# PASS, not the ProgressBar default STOP: the bars covered the bottom
	# half of every card and ATE the clicks — the reason ctrl-clicking the
	# unit bar "didn't interact like Total War" (his report 2026-08-18).
	# PASS keeps tooltips working while the card's _gui_input gets the click.
	health_bar = ProgressBar.new()
	health_bar.custom_minimum_size = Vector2(74, 6)
	health_bar.show_percentage = false
	health_bar.max_value = 100
	health_bar.mouse_filter = Control.MOUSE_FILTER_PASS
	vbox.add_child(health_bar)

	# === MORALE BAR WITH THRESHOLDS (Task 4) ===
	morale_bar_container = Control.new()
	morale_bar_container.custom_minimum_size = Vector2(74, 6)
	morale_bar_container.mouse_filter = Control.MOUSE_FILTER_PASS
	vbox.add_child(morale_bar_container)

	morale_bar = ProgressBar.new()
	morale_bar.set_anchors_preset(Control.PRESET_FULL_RECT)
	morale_bar.show_percentage = false
	morale_bar.max_value = 100
	morale_bar.mouse_filter = Control.MOUSE_FILTER_PASS
	var morale_style = StyleBoxFlat.new()
	morale_style.bg_color = COLOR_MORALE_FILL
	morale_bar.add_theme_stylebox_override("fill", morale_style)
	morale_bar_container.add_child(morale_bar)

	# Add threshold markers
	_add_morale_marker(MORALE_STEADY_THRESHOLD, COLOR_MORALE_STEADY)
	_add_morale_marker(MORALE_WAVERING_THRESHOLD, COLOR_MORALE_WAVERING)
	_add_morale_marker(MORALE_SHAKEN_THRESHOLD, COLOR_MORALE_BROKEN)

	# Morale cap shade (region above cap where recovery is diminished)
	morale_cap_shade = ColorRect.new()
	morale_cap_shade.custom_minimum_size = Vector2(0, 6)
	morale_cap_shade.color = Color(Theme_.INK_SHADOW, 0.5)  # Semi-transparent dark overlay
	morale_cap_shade.position = Vector2(74, 0)  # Start off-screen, will be positioned in update
	morale_cap_shade.size = Vector2(0, 6)
	morale_cap_shade.mouse_filter = Control.MOUSE_FILTER_IGNORE
	morale_bar_container.add_child(morale_cap_shade)

	# Morale cap marker (vertical notch showing current cap)
	morale_cap_marker = ColorRect.new()
	morale_cap_marker.custom_minimum_size = Vector2(2, 6)
	morale_cap_marker.color = Color(Theme_.BRIGHT_BRASS, 0.85)  # Notch
	morale_cap_marker.position = Vector2(74, 0)  # Will be positioned in update
	morale_cap_marker.mouse_filter = Control.MOUSE_FILTER_IGNORE
	morale_bar_container.add_child(morale_cap_marker)

	# Ammo container (for ranged units) - compact
	ammo_container = VBoxContainer.new()
	ammo_container.add_theme_constant_override("separation", 0)
	ammo_container.visible = false
	vbox.add_child(ammo_container)

	# Ammo bar - visible
	ammo_bar = ProgressBar.new()
	ammo_bar.custom_minimum_size = Vector2(74, 5)
	ammo_bar.show_percentage = false
	ammo_bar.max_value = 100
	ammo_bar.mouse_filter = Control.MOUSE_FILTER_PASS
	var ammo_bar_style = StyleBoxFlat.new()
	ammo_bar_style.bg_color = COLOR_AMMO_NORMAL
	ammo_bar.add_theme_stylebox_override("fill", ammo_bar_style)
	var ammo_bg_style = StyleBoxFlat.new()
	ammo_bg_style.bg_color = Color(Theme_.INK_SHADOW, 0.9)
	ammo_bar.add_theme_stylebox_override("background", ammo_bg_style)
	ammo_container.add_child(ammo_bar)

	# Ammo count label - hide text, just use bar
	ammo_label = Label.new()
	ammo_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	ammo_label.add_theme_font_size_override("font_size", 7)
	ammo_label.add_theme_color_override("font_color", Color(Theme_.BONE_PARCHMENT, 0.85))
	ammo_label.visible = false  # Hide text for skinnier look
	ammo_container.add_child(ammo_label)

	# OUT OF AMMO warning label - abbreviated
	ammo_warning_label = Label.new()
	ammo_warning_label.text = "NO AMMO"
	ammo_warning_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	ammo_warning_label.add_theme_font_size_override("font_size", 6)
	ammo_warning_label.add_theme_color_override("font_color", Theme_.BLOOD_EMBER)
	ammo_warning_label.visible = false
	ammo_container.add_child(ammo_warning_label)

	# === ARTILLERY RELOAD STATUS (prominent visual feedback) ===
	artillery_reload_container = VBoxContainer.new()
	artillery_reload_container.add_theme_constant_override("separation", 1)
	artillery_reload_container.visible = false  # Hidden for non-artillery
	vbox.add_child(artillery_reload_container)

	# Artillery state label (AIMING / RELOADING)
	artillery_state_label = Label.new()
	artillery_state_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	artillery_state_label.add_theme_font_size_override("font_size", 8)
	artillery_state_label.add_theme_color_override("font_color", COLOR_STATUS_AIMING)
	artillery_state_label.text = "AIMING"
	artillery_reload_container.add_child(artillery_state_label)

	# Artillery reload progress bar
	artillery_reload_bar = ProgressBar.new()
	artillery_reload_bar.custom_minimum_size = Vector2(74, 6)
	artillery_reload_bar.show_percentage = false
	artillery_reload_bar.min_value = 0
	artillery_reload_bar.max_value = 100
	artillery_reload_bar.mouse_filter = Control.MOUSE_FILTER_PASS
	artillery_reload_bar.value = 80  # Artillery starts 80% loaded
	var reload_bar_style = StyleBoxFlat.new()
	reload_bar_style.bg_color = COLOR_STATUS_AIMING  # Orange when reloading
	artillery_reload_bar.add_theme_stylebox_override("fill", reload_bar_style)
	var reload_bg_style = StyleBoxFlat.new()
	reload_bg_style.bg_color = Color(Theme_.INK_SHADOW, 0.9)
	artillery_reload_bar.add_theme_stylebox_override("background", reload_bg_style)
	artillery_reload_container.add_child(artillery_reload_bar)

	# Cache the reload bar style for updates
	_cached_reload_style = reload_bar_style

	# === ABILITY COOLDOWN BADGES (Task 5) - bottom-right of card ===
	ability_cooldown_container = HBoxContainer.new()
	ability_cooldown_container.set_anchors_preset(Control.PRESET_BOTTOM_RIGHT)
	ability_cooldown_container.offset_left = -32
	ability_cooldown_container.offset_right = -2
	ability_cooldown_container.offset_top = -14
	ability_cooldown_container.offset_bottom = -2
	ability_cooldown_container.add_theme_constant_override("separation", 1)
	ability_cooldown_container.mouse_filter = Control.MOUSE_FILTER_PASS
	add_child(ability_cooldown_container)  # Add to card, not portrait overlay

	# === SELECTION RING (research: faction-accent ring + pulse, not a
	# border colour-swap) — drawn last so it sits above all card content ===
	_selection_ring = Panel.new()
	_selection_ring.set_anchors_preset(Control.PRESET_FULL_RECT)
	_selection_ring.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_selection_ring.visible = false
	add_child(_selection_ring)

	# === CREATE CACHED STYLEBOXES (Performance Optimization) ===
	_cached_morale_style = StyleBoxFlat.new()
	_cached_morale_style.bg_color = COLOR_MORALE_FILL

	_cached_health_style = StyleBoxFlat.new()
	_cached_health_style.bg_color = COLOR_HEALTH_HEALTHY

	_cached_ammo_style = StyleBoxFlat.new()
	_cached_ammo_style.bg_color = COLOR_AMMO_NORMAL

	# Panel style will be set in setup() from regiment faction color
	_cached_panel_style = null


func _add_morale_marker(threshold: float, color: Color):
	var marker = ColorRect.new()
	marker.custom_minimum_size = Vector2(1, 6)
	marker.color = color
	marker.color.a = 0.6
	# Scale threshold position for 74px wide bar
	marker.position = Vector2((threshold / 100.0) * 74 - 0.5, 0)
	morale_bar_container.add_child(marker)
	morale_threshold_markers.append(marker)


func setup(reg: Regiment):
	regiment = reg
	if not regiment:
		return

	# Abbreviate long names for skinnier cards
	var display_name: String = regiment.data.regiment_name
	if display_name.length() > 10:
		display_name = display_name.substr(0, 9) + "."
	name_label.text = display_name
	_setup_unit_type_badge()

	# Initialize cached panel style - will update color based on state
	_cached_panel_style = StyleBoxFlat.new()
	_cached_panel_style.bg_color = COLOR_BG_NEUTRAL
	_cached_panel_style.corner_radius_top_left = 3
	_cached_panel_style.corner_radius_top_right = 3
	_cached_panel_style.corner_radius_bottom_left = 3
	_cached_panel_style.corner_radius_bottom_right = 3
	_cached_panel_style.border_width_left = 1
	_cached_panel_style.border_width_right = 1
	_cached_panel_style.border_width_top = 1
	_cached_panel_style.border_width_bottom = 1
	_cached_panel_style.border_color = COLOR_BORDER_NORMAL
	add_theme_stylebox_override("panel", _cached_panel_style)

	# Selection ring stylebox — faction-accent border, transparent fill,
	# pulsed on/off by _apply_card_state_visuals_cached().
	var faction: String = regiment.data.faction if regiment.data else ""
	_selection_ring.add_theme_stylebox_override("panel", Theme_.make_selected_ring(Theme_.faction_accent(faction)))

	_load_portrait()

	# Reset dirty-check state for fresh regiment
	_last_chevron_level = -1
	_last_status_hash = -1
	_last_morale_band = -1
	_last_health_band = -1
	_last_ammo_band = -1
	_last_card_state = CardState.NORMAL
	_last_ability_hash = -1

	# Force initial update
	_update_display_throttled()

	# Show ammo container for ranged units
	if regiment.data.max_ammo > 0:
		ammo_container.visible = true
		ammo_bar.max_value = regiment.data.max_ammo
		_ammo_empty_warning_played = false
		_ammo_low_warning_played = false

	# Show artillery reload container for artillery units
	if regiment.data.unit_type == UnitType.Type.ARTILLERY:
		artillery_reload_container.visible = true

	# Build card tooltip with hatred info if applicable
	_update_card_tooltip()


func _setup_unit_type_edge():
	# Phase 2: Set edge color based on unit type (peripheral type indicator)
	if not regiment or not regiment.data:
		return

	var unit_type = regiment.data.unit_type
	var color = UNIT_TYPE_COLORS.get(unit_type, Theme_.OILED_STEEL)
	unit_type_edge.color = color


# Legacy compatibility alias
func _setup_unit_type_badge():
	_setup_unit_type_edge()


# === PORTRAIT (Blender bust-render pass, production/war_room/ui_polish_2026-08-25/) ===
#
# CONTRACT for the manifest the Blender window writes:
#   assets/ui/portraits/portraits_manifest.json — a flat JSON object,
#   { "<unit_id>": "<path>", ... } where <unit_id> is RegimentData.model_unit_id
#   (the same catalog id the D1 renderer bridge already keys on — see
#   regiment_data.gd's "RENDERER MODEL KEY" doc comment) and <path> is either
#   a full "res://..." path or a filename/relative path resolved against
#   assets/ui/portraits/ (e.g. "skelwar.png" -> res://assets/ui/portraits/skelwar.png).
#   Missing file, missing manifest, or missing unit_id all degrade gracefully;
#   nothing here throws.
#
# Lookup order: (1) regiment.data.unit_card_portrait, an existing per-regiment
# @export the data model already had but no code ever consumed — honoured
# first so a hand-authored portrait always wins; (2) the manifest by
# model_unit_id; (3) a faction-accent-tinted blank over the Ink Shadow backing.
func _load_portrait() -> void:
	if not regiment or not regiment.data:
		return

	if regiment.data.unit_card_portrait:
		portrait_rect.texture = regiment.data.unit_card_portrait
		portrait_accent_overlay.visible = false
		return

	_load_portrait_manifest_once()
	var unit_id: String = regiment.data.model_unit_id
	var faction: String = regiment.data.faction

	if not unit_id.is_empty() and _portrait_manifest.has(unit_id):
		var rel: String = String(_portrait_manifest[unit_id])
		var full_path: String = rel if rel.begins_with("res://") else PORTRAIT_DIR.path_join(rel)
		if ResourceLoader.exists(full_path):
			var tex := load(full_path) as Texture2D
			if tex:
				portrait_rect.texture = tex
				portrait_accent_overlay.visible = false
				return

	# Fallback: faction-accent-tinted blank.
	portrait_rect.texture = null
	portrait_accent_overlay.color = Color(Theme_.faction_accent(faction), 0.35)
	portrait_accent_overlay.visible = true

	var manifest_has_entries: bool = _portrait_manifest_loaded and not _portrait_manifest.is_empty()
	if manifest_has_entries and not unit_id.is_empty() and not _portrait_manifest.has(unit_id):
		if not _missing_portrait_warned.has(unit_id):
			_missing_portrait_warned[unit_id] = true
			push_warning("UnitCard: no portrait manifest entry for unit_id '%s'" % unit_id)


static func _load_portrait_manifest_once() -> void:
	if _portrait_manifest_loaded:
		return
	_portrait_manifest_loaded = true
	if not FileAccess.file_exists(PORTRAIT_MANIFEST_PATH):
		return
	var f := FileAccess.open(PORTRAIT_MANIFEST_PATH, FileAccess.READ)
	if not f:
		return
	var parsed: Variant = JSON.parse_string(f.get_as_text())
	if parsed is Dictionary:
		_portrait_manifest = parsed


func _process(delta: float):
	if not regiment:
		return

	# === 60Hz UPDATES (animations that need smooth playback) ===
	_update_card_state(delta)
	_update_ammo_warning(delta)

	# Apply card state visuals only when state actually changes
	if card_state != _last_card_state:
		_apply_card_state_visuals_cached()
		_last_card_state = card_state

	# === 4Hz THROTTLED UPDATES (non-critical visual updates) ===
	_slow_update_timer += delta
	if _slow_update_timer >= SLOW_UPDATE_INTERVAL:
		_slow_update_timer = 0.0
		_update_display_throttled()
		_update_chevrons_throttled()
		_update_status_icons_throttled()
		_update_morale_display_throttled()
		_update_ability_cooldowns_throttled()
		_update_artillery_reload_throttled()
		_update_regiment_state_label()
		_update_state_background_color()


# === CARD STATE SYSTEM (Task 1) ===

func _update_card_state(delta: float):
	if not regiment:
		return

	# Update damage flash timer
	if _damage_flash_timer > 0:
		_damage_flash_timer -= delta
		if _damage_flash_timer <= 0:
			_damage_flash_timer = 0.0

	# Update wavering pulse
	_wavering_pulse_timer += delta * WAVERING_PULSE_SPEED

	# Determine card state based on regiment state
	if regiment.state == Regiment.State.DEAD:
		card_state = CardState.DEAD
	elif regiment.state == Regiment.State.ROUTING:
		card_state = CardState.ROUTING
	elif _damage_flash_timer > 0:
		card_state = CardState.TAKING_DAMAGE
	elif regiment.current_morale < MORALE_STEADY_THRESHOLD and regiment.current_morale >= MORALE_WAVERING_THRESHOLD:
		card_state = CardState.WAVERING
	elif is_selected:
		card_state = CardState.SELECTED
	else:
		card_state = CardState.NORMAL


func _apply_card_state_visuals_cached():
	# Uses cached panel style - no duplicate() per frame
	if not _cached_panel_style:
		return

	match card_state:
		CardState.NORMAL:
			_cached_panel_style.border_width_left = 1
			_cached_panel_style.border_width_right = 1
			_cached_panel_style.border_width_top = 1
			_cached_panel_style.border_width_bottom = 1
			_cached_panel_style.border_color = COLOR_BORDER_HOVER if _is_hovering else COLOR_BORDER_NORMAL
			modulate = Color.WHITE

		CardState.SELECTED:
			# Selection is carried by the pulsing faction-accent ring
			# (_selection_ring), not a border colour-swap — research
			# DO-NOT: "static colour-swap selection with no glow/pulse".
			_cached_panel_style.border_width_left = 1
			_cached_panel_style.border_width_right = 1
			_cached_panel_style.border_width_top = 1
			_cached_panel_style.border_width_bottom = 1
			_cached_panel_style.border_color = COLOR_BORDER_HOVER if _is_hovering else COLOR_BORDER_NORMAL
			modulate = Color.WHITE

		CardState.TAKING_DAMAGE:
			var flash_intensity = sin(_damage_flash_timer * DAMAGE_FLASH_SPEED) * 0.5 + 0.5
			_cached_panel_style.border_width_left = 4
			_cached_panel_style.border_width_right = 4
			_cached_panel_style.border_width_top = 4
			_cached_panel_style.border_width_bottom = 4
			var border_color = COLOR_BORDER_DAMAGE
			border_color.a = 0.7 + flash_intensity * 0.3
			_cached_panel_style.border_color = border_color
			modulate = Color(1.0 + flash_intensity * 0.2, 1.0, 1.0)

		CardState.WAVERING:
			var pulse = sin(_wavering_pulse_timer) * 0.5 + 0.5
			_cached_panel_style.border_width_left = 2
			_cached_panel_style.border_width_right = 2
			_cached_panel_style.border_width_top = 2
			_cached_panel_style.border_width_bottom = 2
			var border_color = COLOR_BORDER_WAVERING
			border_color.a = 0.6 + pulse * 0.4
			_cached_panel_style.border_color = border_color
			modulate = Color.WHITE

		CardState.ROUTING:
			_cached_panel_style.border_width_left = 2
			_cached_panel_style.border_width_right = 2
			_cached_panel_style.border_width_top = 2
			_cached_panel_style.border_width_bottom = 2
			_cached_panel_style.border_color = COLOR_BORDER_ROUTING
			modulate = COLOR_MODULATE_ROUTING

		CardState.DEAD:
			_cached_panel_style.border_width_left = 1
			_cached_panel_style.border_width_right = 1
			_cached_panel_style.border_width_top = 1
			_cached_panel_style.border_width_bottom = 1
			_cached_panel_style.border_color = COLOR_MODULATE_DEAD
			modulate = COLOR_MODULATE_DEAD

	# Style is already applied - Godot will detect property changes automatically
	# No need to call add_theme_stylebox_override again

	if card_state == CardState.SELECTED:
		_start_selection_pulse()
	else:
		_stop_selection_pulse()


# Legacy function for compatibility - redirects to cached version
func _apply_card_state_visuals():
	_apply_card_state_visuals_cached()


# === SELECTION RING PULSE (research: alpha 0.6->1.0, ~1.2s loop) ===

func _start_selection_pulse() -> void:
	_selection_ring.visible = true
	if _selection_tween and _selection_tween.is_valid():
		return  # Already pulsing
	_selection_tween = create_tween()
	_selection_tween.set_loops()
	_selection_tween.tween_property(_selection_ring, "modulate:a", 1.0, SELECTION_PULSE_DURATION).from(0.6)
	_selection_tween.tween_property(_selection_ring, "modulate:a", 0.6, SELECTION_PULSE_DURATION)


func _stop_selection_pulse() -> void:
	if _selection_tween and _selection_tween.is_valid():
		_selection_tween.kill()
	_selection_tween = null
	_selection_ring.visible = false
	_selection_ring.modulate.a = 1.0


# === HOVER BORDER TWEEN (research: brighten to Bright Brass, 0.08-0.12s) ===

var _is_hovering: bool = false


func _set_card_border_color(c: Color) -> void:
	if _cached_panel_style:
		_cached_panel_style.border_color = c


func _tween_hover_border(target_color: Color) -> void:
	if not _cached_panel_style:
		return
	if _hover_tween and _hover_tween.is_valid():
		_hover_tween.kill()
	_hover_tween = create_tween()
	_hover_tween.tween_method(_set_card_border_color, _cached_panel_style.border_color, target_color, HOVER_TWEEN_DURATION)


func _on_regiment_attacked(attacker: Regiment, defender: Regiment, damage: int):
	if defender == regiment:
		_damage_flash_timer = DAMAGE_FLASH_DURATION


func _on_regiment_routing(reg: Regiment):
	if reg == regiment:
		card_state = CardState.ROUTING


func _on_regiment_rallied(reg: Regiment):
	if reg == regiment:
		card_state = CardState.NORMAL


func _on_stance_changed(reg: Node, _old_stance: int, new_stance: int) -> void:
	if reg != regiment:
		return
	_update_stance_indicator(new_stance)


func _on_formation_changed(reg: Node, _old_formation: int, new_formation: int) -> void:
	if reg != regiment:
		return
	_update_formation_indicator(new_formation)


func _on_ability_ready(reg: Node, ability_id: int) -> void:
	if reg != regiment:
		return
	_flash_ability_ready(ability_id)


func _update_stance_indicator(_stance: int) -> void:
	# Stance is already shown via status icons (braced, etc.)
	# This could be enhanced to show a stance badge
	pass


func _update_formation_indicator(_formation: int) -> void:
	# Formation changes trigger visual update in next _process tick
	# Could add a formation badge similar to unit type badge
	pass


func _flash_ability_ready(_ability_id: int) -> void:
	# Flash the ability cooldown badge to indicate ready
	# Create a brief visual pulse effect
	var tween := create_tween()
	tween.tween_property(ability_cooldown_container, "modulate", Color(1.5, 1.5, 0.5), 0.2)
	tween.tween_property(ability_cooldown_container, "modulate", Color.WHITE, 0.3)


# === CHEVRON BADGES (Task 2) ===

func _update_chevrons_throttled():
	if not regiment or not regiment.veterancy:
		return

	var level: int = regiment.veterancy.current_level

	# Skip if unchanged - dirty check
	if level == _last_chevron_level:
		return
	_last_chevron_level = level

	# Only now do we clear and rebuild
	for child in chevron_container.get_children():
		child.queue_free()

	if level == 0:
		return  # FRESH - no chevrons

	var color: Color = CHEVRON_COLORS.get(level, Theme_.BRIGHT_BRASS)

	for i in range(level):
		var chevron = _create_chevron(color)
		chevron_container.add_child(chevron)


# Legacy function for compatibility
func _update_chevrons():
	_update_chevrons_throttled()


func _create_chevron(color: Color) -> Control:
	# Create a simple chevron/triangle badge - smaller for compact cards
	var badge = Panel.new()
	badge.custom_minimum_size = Vector2(8, 8)
	badge.mouse_filter = Control.MOUSE_FILTER_PASS

	var style = StyleBoxFlat.new()
	style.bg_color = color
	style.set_corner_radius_all(1)
	badge.add_theme_stylebox_override("panel", style)

	# Add a "^" symbol for chevron look
	var lbl = Label.new()
	lbl.text = "^"
	lbl.add_theme_font_size_override("font_size", 6)
	lbl.add_theme_color_override("font_color", Theme_.INK_SHADOW)
	lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	lbl.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	lbl.set_anchors_preset(Control.PRESET_FULL_RECT)
	lbl.mouse_filter = Control.MOUSE_FILTER_IGNORE
	badge.add_child(lbl)

	return badge


# === STATUS ICONS (Task 3) ===

func _update_status_icons_throttled():
	if not regiment:
		return

	# Compute status bitmask for dirty checking
	var status_hash: int = 0
	if regiment.is_braced:
		status_hash |= 1
	if regiment.has_charged and regiment.state == Regiment.State.MARCHING:
		status_hash |= 2
	if regiment.inspire_active:
		status_hash |= 4
	if regiment.hold_fire:
		status_hash |= 8
	# Movement mode: bit 16 = running
	if regiment.leader and regiment.leader.move_mode == RegimentLeader.MoveMode.RUN:
		status_hash |= 16
	# Shaken: bit 32 = morale cap below 100 (hasn't fully recovered)
	if regiment.unit_morale and regiment.unit_morale.get_morale_cap() < 99.5:
		status_hash |= 32

	# Ranged unit firing state: bits 64 = AIMING, 128 = RELOADING, 256 = SHOOTING
	if regiment.data and regiment.data.max_ammo > 0 and regiment.firing:
		# Access the FiringState enum from RegimentFiring class
		var RegimentFiringClass = load("res://battle_system/ai/commander/regiment_firing.gd")
		if RegimentFiringClass and regiment.firing.has_method("get_firing_state"):
			var firing_state = regiment.firing.get_firing_state()
			if firing_state == RegimentFiringClass.FiringState.SHOOTING:
				status_hash |= 256
			elif firing_state == RegimentFiringClass.FiringState.AIMING:
				status_hash |= 64
			elif firing_state == RegimentFiringClass.FiringState.RELOADING:
				status_hash |= 128

	# Skip if unchanged
	if status_hash == _last_status_hash:
		return
	_last_status_hash = status_hash

	# Only now do we clear and rebuild
	for child in status_container.get_children():
		child.queue_free()

	# Check each status and add icons
	if status_hash & 1:
		_add_status_icon("B", COLOR_STATUS_BRACED, "Braced")

	if status_hash & 2:
		_add_status_icon("!", COLOR_STATUS_CHARGING, "Charging")

	if status_hash & 4:
		_add_status_icon("*", COLOR_STATUS_INSPIRED, "Inspired")

	if status_hash & 8:
		_add_status_icon("X", COLOR_STATUS_HOLD_FIRE, "Hold Fire")

	if status_hash & 16:
		_add_status_icon("R", COLOR_STATUS_RUNNING, "Running (press R to toggle)")

	if status_hash & 32:
		var cap: float = regiment.unit_morale.get_morale_cap() if regiment.unit_morale else 100.0
		_add_status_icon("~", COLOR_STATUS_SHAKEN, "Shaken (cap: %.0f%% - hasn't fully recovered)" % cap)

	# Ranged unit firing states
	if status_hash & 256:
		_add_status_icon("!", COLOR_STATUS_SHOOTING, "SHOOTING - Firing volley")

	if status_hash & 64:
		_add_status_icon("A", COLOR_STATUS_AIMING, "AIMING - Ready to fire")

	if status_hash & 128:
		_add_status_icon("R", COLOR_STATUS_RELOADING, "RELOADING")


# Legacy function for compatibility
func _update_status_icons():
	_update_status_icons_throttled()


func _add_status_icon(letter: String, color: Color, tooltip: String):
	var icon = Panel.new()
	icon.custom_minimum_size = Vector2(10, 10)  # Smaller for skinnier cards
	icon.tooltip_text = tooltip
	icon.mouse_filter = Control.MOUSE_FILTER_PASS

	var style = StyleBoxFlat.new()
	style.bg_color = color
	style.set_corner_radius_all(2)
	icon.add_theme_stylebox_override("panel", style)

	var lbl = Label.new()
	lbl.text = letter
	lbl.add_theme_font_size_override("font_size", 7)
	lbl.add_theme_color_override("font_color", Theme_.BONE_PARCHMENT)
	lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	lbl.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	lbl.set_anchors_preset(Control.PRESET_FULL_RECT)
	lbl.mouse_filter = Control.MOUSE_FILTER_IGNORE
	icon.add_child(lbl)

	status_container.add_child(icon)


# === MORALE DISPLAY (Task 4) ===

func _update_morale_display_throttled():
	if not regiment:
		return

	var morale = regiment.current_morale
	morale_bar.value = morale

	# Get morale cap from unit_morale component
	var cap: float = 100.0
	if regiment.unit_morale:
		cap = regiment.unit_morale.get_morale_cap()

	# Update cap marker position (74px bar width)
	if morale_cap_marker:
		var cap_x: float = (cap / 100.0) * 74.0 - 1.0  # -1 to center the 2px marker
		morale_cap_marker.position.x = cap_x
		# Only show cap marker if cap < 100
		morale_cap_marker.visible = cap < 99.5

	# Update cap shade (region above cap)
	if morale_cap_shade:
		var cap_x: float = (cap / 100.0) * 74.0
		morale_cap_shade.position.x = cap_x
		morale_cap_shade.size.x = 74.0 - cap_x
		morale_cap_shade.visible = cap < 99.5

	# Determine morale band (0-3) — TW convention keeps the morale fill a
	# flat Bone Parchment (set once in _setup_ui); the band only feeds the
	# threshold marks already on the bar and the tooltip's state name.
	var morale_band: int
	var state_name: String
	if morale >= MORALE_STEADY_THRESHOLD:
		morale_band = 3
		state_name = "Steady"
	elif morale >= MORALE_WAVERING_THRESHOLD:
		morale_band = 2
		state_name = "Wavering"
	elif morale >= MORALE_SHAKEN_THRESHOLD:
		morale_band = 1
		state_name = "Shaken"
	else:
		morale_band = 0
		state_name = "Broken"
	_last_morale_band = morale_band

	# Tooltip shows current morale and cap
	if cap < 99.5:
		morale_bar.tooltip_text = "Morale: %.0f / %.0f (cap) - %s" % [morale, cap, state_name]
	else:
		morale_bar.tooltip_text = "Morale: %.0f%% (%s)" % [morale, state_name]


# Legacy function for compatibility
func _update_morale_display():
	_update_morale_display_throttled()


# === ARTILLERY RELOAD DISPLAY ===

func _update_artillery_reload_throttled():
	## Update artillery reload bar and state label.
	## Shows AIMING (ready to fire) or RELOADING with progress bar.
	if not regiment or not regiment.data:
		return

	# Only for artillery units
	if regiment.data.unit_type != UnitType.Type.ARTILLERY:
		return

	if not artillery_reload_container or not artillery_reload_bar or not artillery_state_label:
		return

	# Check if regiment has firing component
	if not regiment.firing:
		artillery_state_label.text = "NO FIRING"
		artillery_state_label.add_theme_color_override("font_color", Theme_.OILED_STEEL)
		artillery_reload_bar.value = 0
		# DEBUG: Artillery has no firing component
		if Engine.get_process_frames() % 60 == 0:
			print("[UNIT CARD DEBUG] %s: No firing component!" % (regiment.data.regiment_name if regiment.data else "?"))
		return

	# Get firing state and progress
	var RegimentFiringClass = load("res://battle_system/ai/commander/regiment_firing.gd")
	if not RegimentFiringClass or not regiment.firing.has_method("get_firing_state"):
		return

	var firing_state = regiment.firing.get_firing_state()
	var reload_progress: float = regiment.firing.get_reload_progress() * 100.0 if regiment.firing.has_method("get_reload_progress") else 0.0

	# Update bar value
	artillery_reload_bar.value = reload_progress

	# Update label and colors based on state
	if firing_state == RegimentFiringClass.FiringState.SHOOTING:
		artillery_state_label.text = "⚔ FIRE!"
		artillery_state_label.add_theme_color_override("font_color", COLOR_STATUS_SHOOTING)  # Red-orange
		if _cached_reload_style:
			_cached_reload_style.bg_color = COLOR_STATUS_SHOOTING  # Red-orange fill
			artillery_reload_bar.add_theme_stylebox_override("fill", _cached_reload_style)
	elif firing_state == RegimentFiringClass.FiringState.AIMING:
		artillery_state_label.text = "⚡ READY"
		artillery_state_label.add_theme_color_override("font_color", Theme_.BRIGHT_BRASS)
		if _cached_reload_style:
			_cached_reload_style.bg_color = Theme_.BRIGHT_BRASS
			artillery_reload_bar.add_theme_stylebox_override("fill", _cached_reload_style)
	elif firing_state == RegimentFiringClass.FiringState.RELOADING:
		artillery_state_label.text = "⟳ RELOAD"
		artillery_state_label.add_theme_color_override("font_color", COLOR_STATUS_AIMING)  # Orange
		if _cached_reload_style:
			_cached_reload_style.bg_color = COLOR_STATUS_AIMING  # Orange fill
			artillery_reload_bar.add_theme_stylebox_override("fill", _cached_reload_style)
	else:
		# IDLE state
		artillery_state_label.text = "IDLE"
		artillery_state_label.add_theme_color_override("font_color", Theme_.OILED_STEEL)
		if _cached_reload_style:
			_cached_reload_style.bg_color = Theme_.OILED_STEEL
			artillery_reload_bar.add_theme_stylebox_override("fill", _cached_reload_style)

	# Update tooltip with detailed info
	artillery_reload_bar.tooltip_text = "%s (%.0f%% loaded)" % [artillery_state_label.text, reload_progress]


# === PHASE 2: Neutral background (state via border only) ===
func _update_state_background_color():
	# Phase 2: Use neutral background - state is communicated via border color
	# This avoids competing with morale bar for attention
	if not _cached_panel_style:
		return
	# Use constant neutral background
	_cached_panel_style.bg_color = COLOR_BG_NEUTRAL


# === REGIMENT STATE LABEL UPDATE ===
func _update_regiment_state_label():
	if not regiment or not regiment_state_label:
		return

	var state_text: String = ""
	var state_color: Color = Theme_.OILED_STEEL  # Default

	# Get base regiment state — all colours trace to Theme_ tokens; distinct
	# states share a family (brass=active/positive, ember=danger) since text
	# content, not hue alone, carries most of the meaning here.
	match regiment.state:
		Regiment.State.IDLE:
			state_text = "IDLE"
			state_color = Color(Theme_.BONE_PARCHMENT, 0.6)
		Regiment.State.MARCHING:
			state_text = "MARCHING"
			state_color = Theme_.AGED_BRASS
		Regiment.State.ENGAGING:
			state_text = "ENGAGING"
			state_color = Theme_.BLOOD_EMBER
		Regiment.State.ROUTING:
			state_text = "ROUTING"
			state_color = Theme_.BLOOD_EMBER
		Regiment.State.RALLYING:
			state_text = "RALLYING"
			state_color = Theme_.BRIGHT_BRASS
		Regiment.State.DEAD:
			state_text = "DEAD"
			state_color = Theme_.OILED_STEEL

	# Override with firing state for ranged/artillery units
	if regiment.firing and regiment.firing.has_method("get_firing_state"):
		var RegimentFiringClass = load("res://battle_system/ai/commander/regiment_firing.gd")
		if RegimentFiringClass:
			var firing_state = regiment.firing.get_firing_state()
			match firing_state:
				RegimentFiringClass.FiringState.SHOOTING:
					state_text = "SHOOTING"
					state_color = Theme_.BLOOD_EMBER
				RegimentFiringClass.FiringState.AIMING:
					state_text = "AIMING"
					state_color = Theme_.AGED_BRASS
				RegimentFiringClass.FiringState.RELOADING:
					state_text = "RELOADING"
					state_color = Theme_.OILED_STEEL
				_:
					# Keep base state if IDLE firing state
					if regiment.state == Regiment.State.IDLE and regiment.data.max_ammo > 0:
						state_text = "READY"
						state_color = Theme_.BRIGHT_BRASS

	# Check if in melee combat (ENGAGING state)
	if regiment.state == Regiment.State.ENGAGING:
		state_text = "IN MELEE"
		state_color = Theme_.BLOOD_EMBER

	# Check if charging (has_charged + marching toward enemy)
	if regiment.has_charged and regiment.state == Regiment.State.MARCHING:
		state_text = "CHARGING"
		state_color = Theme_.BRIGHT_BRASS

	# Check if braced
	if regiment.is_braced:
		state_text = "BRACED"
		state_color = Theme_.OILED_STEEL

	# Only update if changed (dirty check)
	if state_text != _last_regiment_state_text:
		_last_regiment_state_text = state_text
		regiment_state_label.text = state_text
		regiment_state_label.add_theme_color_override("font_color", state_color)


# === ABILITY COOLDOWNS (Task 5) ===

func _update_ability_cooldowns_throttled():
	if not regiment or not regiment.abilities:
		return

	# Compute hash of cooldown states for dirty checking
	var ability_hash: int = 0
	for ability in regiment.abilities.available_abilities:
		var ratio = regiment.abilities.get_cooldown_ratio(ability)
		# Hash: ability ID + quantized ratio (4 levels: 0, 0.33, 0.66, 1.0)
		var quantized: int = int(ratio * 3)
		ability_hash = ability_hash * 17 + ability * 4 + quantized

	# Skip if unchanged
	if ability_hash == _last_ability_hash:
		return
	_last_ability_hash = ability_hash

	# Only now do we clear and rebuild
	for child in ability_cooldown_container.get_children():
		child.queue_free()

	# Check each ability for cooldown
	for ability in regiment.abilities.available_abilities:
		var ratio = regiment.abilities.get_cooldown_ratio(ability)
		if ratio > 0:
			var data: AbilityData = AbilityType.get_ability(ability)
			var remaining: float = ratio * (data.cooldown if data else 0.0)
			var badge = _create_cooldown_badge(remaining)
			ability_cooldown_container.add_child(badge)


# Legacy function for compatibility
func _update_ability_cooldowns():
	_update_ability_cooldowns_throttled()


func _create_cooldown_badge(seconds: float) -> Control:
	var badge = Panel.new()
	badge.custom_minimum_size = Vector2(12, 12)  # Smaller for compact cards

	var style = StyleBoxFlat.new()
	style.bg_color = Color(Theme_.INK_SHADOW, 0.85)
	style.set_corner_radius_all(6)  # Circular
	badge.add_theme_stylebox_override("panel", style)

	var lbl = Label.new()
	lbl.text = "%.0f" % seconds
	lbl.add_theme_font_size_override("font_size", 7)
	lbl.add_theme_color_override("font_color", Theme_.BONE_PARCHMENT)
	lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	lbl.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	lbl.set_anchors_preset(Control.PRESET_FULL_RECT)
	badge.add_child(lbl)

	return badge


# === EXISTING FUNCTIONALITY ===

func _update_display_throttled():
	if not regiment or not regiment.data:
		return

	var health_pct = (float(regiment.current_soldiers) / float(regiment.data.max_soldiers)) * 100
	health_bar.value = health_pct

	soldier_count_label.text = "%d / %d" % [regiment.current_soldiers, regiment.data.max_soldiers]

	# Determine health band for dirty checking
	var health_band: int
	if health_pct > 60:
		health_band = 2
	elif health_pct > 30:
		health_band = 1
	else:
		health_band = 0

	# Only update health style if band changed
	if health_band != _last_health_band:
		_last_health_band = health_band
		match health_band:
			2: _cached_health_style.bg_color = COLOR_HEALTH_HEALTHY
			1: _cached_health_style.bg_color = COLOR_HEALTH_WOUNDED
			0: _cached_health_style.bg_color = COLOR_HEALTH_CRITICAL
		health_bar.add_theme_stylebox_override("fill", _cached_health_style)

	# Update ammo display for ranged units
	if regiment.data.max_ammo > 0:
		var ammo_ratio: float = float(regiment.current_ammo) / float(regiment.data.max_ammo)
		ammo_bar.value = regiment.current_ammo
		ammo_label.text = "%d / %d" % [regiment.current_ammo, regiment.data.max_ammo]

		# Determine ammo band for dirty checking
		var ammo_band: int
		if regiment.current_ammo <= 0:
			ammo_band = 0
		elif ammo_ratio <= AMMO_LOW_THRESHOLD:
			ammo_band = 1
		else:
			ammo_band = 2

		# Only update ammo style if band changed
		if ammo_band != _last_ammo_band:
			_last_ammo_band = ammo_band
			match ammo_band:
				0:
					_cached_ammo_style.bg_color = COLOR_AMMO_EMPTY
					ammo_warning_label.visible = true
					ammo_label.visible = false
					_ammo_warning_active = true
					if not _ammo_empty_warning_played:
						_ammo_empty_warning_played = true
						_play_ammo_warning_sound("ammo_empty")
				1:
					_cached_ammo_style.bg_color = COLOR_AMMO_LOW
					ammo_warning_label.visible = false
					ammo_label.visible = true
					_ammo_warning_active = true
					if not _ammo_low_warning_played:
						_ammo_low_warning_played = true
						_play_ammo_warning_sound("ammo_low")
				2:
					_cached_ammo_style.bg_color = COLOR_AMMO_NORMAL
					ammo_warning_label.visible = false
					ammo_label.visible = true
					_ammo_warning_active = false
			ammo_bar.add_theme_stylebox_override("fill", _cached_ammo_style)


# Legacy function for compatibility
func _update_display():
	_update_display_throttled()


func _update_card_tooltip():
	## Stock Control only offers a tooltip at all when tooltip_text is
	## non-empty; the rich content itself renders through
	## _make_custom_tooltip() -> DSTooltip.build() below. This just has to
	## be non-empty, not informative.
	if not regiment or not regiment.data:
		tooltip_text = ""
		return
	tooltip_text = regiment.data.regiment_name


## Two-tier DSTooltip per the design language (ds_tooltip.gd): header = unit
## name, subtitle = type/rank, stat rows = the same soldier/health/morale/ammo
## figures the card already tracks, flavor = hatred (enemy regiments) or the
## regiment's own veterancy bonus — both read from live data, never invented.
func _make_custom_tooltip(_for_text: String) -> Object:
	if not regiment or not regiment.data:
		return null

	var header: String = regiment.data.regiment_name
	var unit_type_name: String = UnitType.Type.keys()[regiment.data.unit_type].capitalize()
	var subtitle: String = unit_type_name
	if regiment.veterancy:
		subtitle = "%s · %s" % [unit_type_name, regiment.veterancy.get_level_name()]

	var stat_rows: Array = []
	stat_rows.append(["Soldiers", "%d / %d" % [regiment.current_soldiers, regiment.data.max_soldiers]])
	var health_pct: float = 0.0
	if regiment.data.max_soldiers > 0:
		health_pct = (float(regiment.current_soldiers) / float(regiment.data.max_soldiers)) * 100.0
	stat_rows.append(["Health", "%.0f%%" % health_pct, health_pct <= 30.0])
	stat_rows.append(["Morale", "%.0f%%" % regiment.current_morale, regiment.current_morale < MORALE_WAVERING_THRESHOLD])
	if regiment.data.max_ammo > 0:
		stat_rows.append(["Ammo", "%d / %d" % [regiment.current_ammo, regiment.data.max_ammo], regiment.current_ammo <= 0])

	var flavor: String = ""
	if not regiment.is_player_controlled and CombatManager and CombatManager.hatred_calculator:
		flavor = CombatManager.hatred_calculator.get_hatred_tooltip(true, regiment)
	if flavor.is_empty() and regiment.veterancy and regiment.veterancy.current_level > 0:
		var melee_bonus: float = regiment.veterancy.get_melee_bonus() * 100.0
		var morale_bonus: float = regiment.veterancy.get_morale_bonus()
		flavor = "%s: +%.0f%% melee, +%.0f morale" % [regiment.veterancy.get_level_name(), melee_bonus, morale_bonus]

	return DSTooltip_.build(header, stat_rows, flavor, subtitle)


func _update_ammo_warning(delta: float):
	if not _ammo_warning_active or not regiment or regiment.data.max_ammo <= 0:
		ammo_bar.modulate = Color.WHITE
		return

	_ammo_warning_timer += delta * AMMO_WARNING_FLASH_SPEED * TAU
	var flash_intensity: float = (sin(_ammo_warning_timer) + 1.0) * 0.5

	if regiment.current_ammo <= 0:
		ammo_bar.modulate = Color(1.0, 0.5 + flash_intensity * 0.5, 0.5 + flash_intensity * 0.5)
		ammo_warning_label.modulate = Color(1.0, 0.3 + flash_intensity * 0.7, 0.3 + flash_intensity * 0.7)
	else:
		ammo_bar.modulate = Color(1.0 + flash_intensity * 0.3, 1.0, 1.0)


func _play_ammo_warning_sound(event_name: String):
	var audio_manager: Node = _find_audio_manager()
	if audio_manager and audio_manager.has_method("play_morale_event"):
		audio_manager.play_morale_event(event_name)


func _find_audio_manager() -> Node:
	var managers = get_tree().get_nodes_in_group("audio_manager")
	if managers.size() > 0:
		return managers[0]
	for node in get_tree().root.get_children():
		if node is AudioManager:
			return node
		var found = _find_audio_manager_recursive(node)
		if found:
			return found
	return null


func _find_audio_manager_recursive(parent: Node) -> Node:
	for child in parent.get_children():
		if child is AudioManager:
			return child
		var found = _find_audio_manager_recursive(child)
		if found:
			return found
	return null


func set_selected(selected: bool):
	is_selected = selected
	# State update will handle visuals in _process


func _update_selection_visual():
	# Now handled by card state system
	pass


func _on_mouse_entered():
	_is_hovering = true
	if card_state == CardState.NORMAL or card_state == CardState.SELECTED:
		_tween_hover_border(COLOR_BORDER_HOVER)


func _on_mouse_exited():
	_is_hovering = false
	if card_state == CardState.NORMAL or card_state == CardState.SELECTED:
		_tween_hover_border(COLOR_BORDER_NORMAL)


func _gui_input(event: InputEvent):
	# Total War card grammar (his ruling 2026-08-18): plain click = select
	# ONLY this unit, ctrl-click = toggle in/out of selection, shift-click =
	# range-select from the last clicked card, double-click = jump the camera.
	# Modifiers read from the EVENT (not Input polling — the event is the
	# truth at click time), and every click is consumed so it never falls
	# through to the battlefield behind the bar.
	if event is InputEventMouseButton and event.pressed:
		if event.button_index == MOUSE_BUTTON_LEFT:
			if event.ctrl_pressed:
				card_ctrl_clicked.emit(regiment)
			elif event.shift_pressed:
				card_shift_clicked.emit(regiment)
			elif event.double_click:
				# TW: double-click zooms to the unit (single click no longer
				# yanks the camera — that was fighting the player).
				card_clicked.emit(regiment)
				_center_camera_on_regiment()
			else:
				card_clicked.emit(regiment)
		elif event.button_index == MOUSE_BUTTON_RIGHT:
			card_right_clicked.emit(regiment)
		accept_event()


func _center_camera_on_regiment():
	"""Center the battle camera on this regiment's position."""
	if not regiment or not is_instance_valid(regiment):
		return

	# Find the battle camera
	var camera = _find_battle_camera()
	if camera and camera.has_method("center_on_regiment"):
		camera.center_on_regiment(regiment)


func _find_battle_camera() -> Camera3D:
	"""Find the battle camera in the scene."""
	var cameras = get_tree().get_nodes_in_group("battle_camera")
	if cameras.size() > 0:
		return cameras[0]

	# Fallback: search for Camera3D with the script
	var viewport = get_viewport()
	if viewport:
		var camera = viewport.get_camera_3d()
		if camera:
			return camera

	return null
