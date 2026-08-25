# Dark Shadows UI Theme Generator
# AAA-RTS design language: grim iron/brass/parchment chrome, Total War-style
# panel and typography conventions. Spec: production/war_room/ui_polish_2026-08-25/
# research_tw_controls_and_design_language.md Part 2 (design language) +
# analysis/ui_current_state_audit.md (implementer constraints).
class_name DarkShadowsTheme
extends RefCounted


## ---------------------------------------------------------------------------
## PALETTE — design-language tokens (research §Palette)
## ---------------------------------------------------------------------------
const IRON_UMBER := Color("#2B2620")      ## Base panel fill (frame layer)
const INK_SHADOW := Color("#14110D")      ## Inner/content fill, header strips, shadows
const OILED_STEEL := Color("#4A4740")     ## Bevel highlight, disabled fill
const AGED_BRASS := Color("#8A6A3C")      ## Default border/trim, neutral accents
const BRIGHT_BRASS := Color("#C9A55C")    ## Hover/active border
const BONE_PARCHMENT := Color("#D8CDB0")  ## Primary text
const BLOOD_EMBER := Color("#8C1F1F")     ## Danger, low health, negative deltas
const MOSS_VERDIGRIS := Color("#5C7A45")  ## Healthy, holding, positive deltas
const EMBER_AMBER := Color("#C8842A")     ## Caution: low ammo, wavering, timers running out

## Deprecated aliases — old call sites (main_menu.gd etc) keep compiling
## against the new tokens. New code should reference the named tokens above
## directly rather than these.
const COLOR_BG_DARK := INK_SHADOW
const COLOR_BG_MEDIUM := IRON_UMBER
const COLOR_BG_LIGHT := OILED_STEEL
const COLOR_BORDER := AGED_BRASS
const COLOR_BORDER_HIGHLIGHT := BRIGHT_BRASS
const COLOR_TEXT := BONE_PARCHMENT
const COLOR_TEXT_DIM := OILED_STEEL
const COLOR_TEXT_HIGHLIGHT := BRIGHT_BRASS
const COLOR_ACCENT := AGED_BRASS
const COLOR_ACCENT_DARK := AGED_BRASS
const COLOR_BLOOD := BLOOD_EMBER
const COLOR_HOVER := OILED_STEEL
const COLOR_PRESSED := INK_SHADOW
const COLOR_DISABLED := OILED_STEEL


## ---------------------------------------------------------------------------
## FACTION ACCENTS — trim/border only, never large fills (research §Faction
## accent slots). Values are RegimentData.faction_color truth pulled from each
## faction's *_general_regiment.tres (audit §Faction colors — "system 1", the
## authoritative one that also feeds gameplay tint + formation_3d team_tint),
## NOT the research doc's placeholder hexes — this keeps the UI in sync with
## what the 3D world already renders instead of adding a fourth palette.
## Confirmed exact matches: human #3366CC, undead #B7B099, horde #8C5724,
## lizardman #268C73, tegnar #731C17 (tegnar also matches the research hex).
## ---------------------------------------------------------------------------
static func faction_accent(faction: String) -> Color:
	match faction:
		"human":
			return Color(0.2, 0.4, 0.8, 1.0)      # #3366CC — human_general_regiment.tres
		"undead":
			return Color(0.72, 0.69, 0.6, 1.0)    # #B7B099 — undead_general_regiment.tres
		"horde":
			return Color(0.55, 0.34, 0.14, 1.0)   # #8C5724 — horde_general_regiment.tres
		"lizardman":
			return Color(0.15, 0.55, 0.45, 1.0)   # #268C73 — lizard_general_regiment.tres
		"tegnar":
			return Color(0.45, 0.11, 0.09, 1.0)   # #731C17 — tegnar_general_regiment.tres
		_:
			return AGED_BRASS


## ---------------------------------------------------------------------------
## TYPOGRAPHY (research §Typography) — OFL fonts under assets/fonts/.
## Cinzel and EB Garamond ship from Google Fonts as variable fonts (one file,
## "wght" axis) rather than separate static Regular/Bold files; weight is
## selected with a FontVariation instead of a second file. Spectral ships
## static per-weight files, so Regular/Medium are loaded directly.
## ---------------------------------------------------------------------------
const FONT_SIZE_TITLE := 28
const FONT_SIZE_HEADER := 18
const FONT_SIZE_BODY := 14
const FONT_SIZE_SMALL := 12
const FONT_SIZE_STAT := 13

const CINZEL_PATH := "res://assets/fonts/Cinzel/Cinzel-Variable.ttf"
const EB_GARAMOND_PATH := "res://assets/fonts/EB_Garamond/EBGaramond-Variable.ttf"
const EB_GARAMOND_ITALIC_PATH := "res://assets/fonts/EB_Garamond/EBGaramond-Italic-Variable.ttf"
const SPECTRAL_REGULAR_PATH := "res://assets/fonts/Spectral/Spectral-Regular.ttf"
const SPECTRAL_MEDIUM_PATH := "res://assets/fonts/Spectral/Spectral-Medium.ttf"


static func _weighted(base_path: String, weight: int) -> FontVariation:
	var variation := FontVariation.new()
	variation.base_font = load(base_path) as FontFile
	variation.variation_opentype = {"wght": weight}
	return variation


## Cinzel's lowercase letterforms are unicase/monumental caps by design, so
## title-case source text already reads as small-caps — no OpenType feature
## toggle is needed to hit the research's "Cinzel small-caps" header spec.
static func cinzel_regular() -> FontVariation:
	return _weighted(CINZEL_PATH, 400)


static func cinzel_bold() -> FontVariation:
	return _weighted(CINZEL_PATH, 700)


static func eb_garamond_regular() -> FontVariation:
	return _weighted(EB_GARAMOND_PATH, 400)


static func eb_garamond_bold() -> FontVariation:
	return _weighted(EB_GARAMOND_PATH, 700)


static func eb_garamond_italic() -> FontVariation:
	return _weighted(EB_GARAMOND_ITALIC_PATH, 400)


static func spectral_regular() -> Font:
	return load(SPECTRAL_REGULAR_PATH) as FontFile


static func spectral_medium() -> Font:
	return load(SPECTRAL_MEDIUM_PATH) as FontFile


static func create_theme() -> Theme:
	var theme := Theme.new()

	theme.default_font = eb_garamond_regular()
	theme.default_font_size = FONT_SIZE_BODY

	_setup_type_variations(theme)
	_setup_button_styles(theme)
	_setup_panel_styles(theme)
	_setup_label_styles(theme)
	_setup_progressbar_styles(theme)
	_setup_lineedit_styles(theme)
	_setup_itemlist_styles(theme)
	_setup_optionbutton_styles(theme)
	_setup_slider_styles(theme)
	_setup_scroll_styles(theme)
	_setup_tab_styles(theme)
	_setup_tooltip_styles(theme)

	return theme


## ---------------------------------------------------------------------------
## PANEL RECIPE (research §Panel recipe) — StyleBoxFlat, no painted textures.
## ---------------------------------------------------------------------------

## Outer frame layer: Iron Umber fill, Aged Brass border, drop shadow.
static func make_frame_panel() -> StyleBoxFlat:
	var sb := StyleBoxFlat.new()
	sb.bg_color = Color(IRON_UMBER, 0.92)
	sb.border_color = Color(AGED_BRASS, 0.85)
	sb.set_border_width_all(2)
	sb.set_corner_radius_all(4)
	sb.shadow_color = Color(0, 0, 0, 0.5)
	sb.shadow_size = 6
	sb.shadow_offset = Vector2(0, 3)
	sb.content_margin_left = 12
	sb.content_margin_right = 12
	sb.content_margin_top = 12
	sb.content_margin_bottom = 12
	return sb


## Inner content layer (sits inset ~2px inside a frame panel): Ink Shadow
## fill, no border — the two-flat-layer bevel the research calls for in place
## of a gradient texture.
static func make_content_panel() -> StyleBoxFlat:
	var sb := StyleBoxFlat.new()
	sb.bg_color = Color(INK_SHADOW, 0.97)
	sb.set_corner_radius_all(2)
	sb.content_margin_left = 10
	sb.content_margin_right = 10
	sb.content_margin_top = 8
	sb.content_margin_bottom = 8
	return sb


## Header strip for a panel: Ink Shadow fill, single Aged Brass hairline along
## the bottom edge. Pair with the "HeaderLabel" type variation (Cinzel) for
## the row's text.
static func make_header_strip() -> StyleBoxFlat:
	var sb := StyleBoxFlat.new()
	sb.bg_color = Color(INK_SHADOW, 0.9)
	sb.border_width_bottom = 1
	sb.border_color = AGED_BRASS
	sb.corner_radius_top_left = 3
	sb.corner_radius_top_right = 3
	sb.content_margin_left = 10
	sb.content_margin_right = 10
	sb.content_margin_top = 4
	sb.content_margin_bottom = 4
	return sb


## Button normal state — frame recipe with button-sized margins. The
## symmetric 18/10 left-right/top-bottom split keeps the label centered in
## the clickable rect (his "click points don't align" report, 2026-08-18) —
## do not change to an asymmetric top/bottom split.
static func make_button_normal() -> StyleBoxFlat:
	var sb := StyleBoxFlat.new()
	sb.bg_color = Color(IRON_UMBER, 0.92)
	sb.border_color = Color(AGED_BRASS, 0.85)
	sb.set_border_width_all(2)
	sb.set_corner_radius_all(4)
	sb.shadow_color = Color(0, 0, 0, 0.5)
	sb.shadow_size = 6
	sb.shadow_offset = Vector2(0, 3)
	sb.content_margin_left = 18
	sb.content_margin_right = 18
	sb.content_margin_top = 10
	sb.content_margin_bottom = 10
	return sb


## Hover — border brightens to Bright Brass and gains 1px. Callers that want
## the research's 0.08-0.12s tween should animate a StyleBoxFlat.duplicate()
## between make_button_normal() and this rather than snapping.
static func make_button_hover() -> StyleBoxFlat:
	var sb := make_button_normal()
	sb.border_color = BRIGHT_BRASS
	sb.set_border_width_all(3)
	return sb


## Pressed — fill darkens ~15%, border stays at the hover brass so the click
## still reads against the frame.
static func make_button_pressed() -> StyleBoxFlat:
	var sb := make_button_hover()
	sb.bg_color = Color(IRON_UMBER, 0.92).darkened(0.15)
	return sb


static func make_button_disabled() -> StyleBoxFlat:
	var sb := make_button_normal()
	sb.bg_color = Color(INK_SHADOW, 0.92)
	sb.border_color = Color(OILED_STEEL, 0.6)
	sb.shadow_size = 0
	return sb


## Selection ring for cards/groups — faction-accent border, transparent fill,
## so it can sit over a portrait/thumbnail. Caller pulses alpha 0.6->1.0 on a
## ~1.2s loop (research §Panel recipe, "Selected").
static func make_selected_ring(accent: Color) -> StyleBoxFlat:
	var sb := StyleBoxFlat.new()
	sb.bg_color = Color.TRANSPARENT
	sb.border_color = accent
	sb.set_border_width_all(3)
	sb.set_corner_radius_all(4)
	return sb


## Two-tier tooltip container background — see ds_tooltip.gd for the header /
## stat-grid / hairline / flavor-line layout that goes inside it.
static func make_tooltip_panel() -> StyleBoxFlat:
	var sb := StyleBoxFlat.new()
	sb.bg_color = Color(INK_SHADOW, 0.97)
	sb.border_color = Color(AGED_BRASS, 0.9)
	sb.set_border_width_all(1)
	sb.set_corner_radius_all(3)
	sb.shadow_color = Color(0, 0, 0, 0.4)
	sb.shadow_size = 4
	sb.shadow_offset = Vector2(0, 2)
	sb.content_margin_left = 10
	sb.content_margin_right = 10
	sb.content_margin_top = 8
	sb.content_margin_bottom = 8
	return sb


static func _setup_type_variations(theme: Theme) -> void:
	theme.set_type_variation("TitleLabel", "Label")
	theme.set_font("font", "TitleLabel", cinzel_bold())
	theme.set_font_size("font_size", "TitleLabel", FONT_SIZE_TITLE)
	theme.set_color("font_color", "TitleLabel", BRIGHT_BRASS)
	theme.set_color("font_shadow_color", "TitleLabel", Color(0, 0, 0, 0.7))
	theme.set_constant("shadow_offset_x", "TitleLabel", 2)
	theme.set_constant("shadow_offset_y", "TitleLabel", 2)

	theme.set_type_variation("HeaderLabel", "Label")
	theme.set_font("font", "HeaderLabel", cinzel_regular())
	theme.set_font_size("font_size", "HeaderLabel", FONT_SIZE_HEADER)
	theme.set_color("font_color", "HeaderLabel", BONE_PARCHMENT)
	theme.set_color("font_shadow_color", "HeaderLabel", Color(0, 0, 0, 0.6))
	theme.set_constant("shadow_offset_x", "HeaderLabel", 1)
	theme.set_constant("shadow_offset_y", "HeaderLabel", 1)

	theme.set_type_variation("StatLabel", "Label")
	theme.set_font("font", "StatLabel", spectral_regular())
	theme.set_font_size("font_size", "StatLabel", FONT_SIZE_STAT)
	theme.set_color("font_color", "StatLabel", BONE_PARCHMENT)


static func _setup_button_styles(theme: Theme) -> void:
	theme.set_stylebox("normal", "Button", make_button_normal())
	theme.set_stylebox("hover", "Button", make_button_hover())
	theme.set_stylebox("pressed", "Button", make_button_pressed())
	theme.set_stylebox("disabled", "Button", make_button_disabled())

	var focus := StyleBoxFlat.new()
	focus.bg_color = Color.TRANSPARENT
	focus.border_color = BRIGHT_BRASS
	focus.set_border_width_all(3)
	focus.set_corner_radius_all(4)
	theme.set_stylebox("focus", "Button", focus)

	theme.set_font("font", "Button", eb_garamond_regular())
	theme.set_color("font_color", "Button", BONE_PARCHMENT)
	theme.set_color("font_hover_color", "Button", BRIGHT_BRASS)
	theme.set_color("font_pressed_color", "Button", BRIGHT_BRASS)
	theme.set_color("font_disabled_color", "Button", OILED_STEEL)

	theme.set_font_size("font_size", "Button", FONT_SIZE_BODY + 2)


static func _setup_panel_styles(theme: Theme) -> void:
	var panel := make_frame_panel()
	theme.set_stylebox("panel", "Panel", panel)
	theme.set_stylebox("panel", "PanelContainer", panel)

	var popup := make_frame_panel()
	popup.shadow_size = 8
	theme.set_stylebox("panel", "PopupPanel", popup)


static func _setup_label_styles(theme: Theme) -> void:
	theme.set_font("font", "Label", eb_garamond_regular())
	theme.set_color("font_color", "Label", BONE_PARCHMENT)
	theme.set_color("font_shadow_color", "Label", Color(0, 0, 0, 0.5))
	theme.set_constant("shadow_offset_x", "Label", 1)
	theme.set_constant("shadow_offset_y", "Label", 1)
	theme.set_font_size("font_size", "Label", FONT_SIZE_BODY)


## Neutral chrome default for the TW-style health/morale/ammo bars. The
## per-state colours (green health, white morale, brown ammo) stay as
## per-widget overrides in unit_card.gd — a Theme's ProgressBar entry can only
## express one fill colour, not the three simultaneous variants a single card
## needs, so this only fixes the "bare default Godot bar" look for every
## ProgressBar that does NOT get its own override (audit's "per-widget
## overrides beat Theme" gotcha, expected and intentional here).
static func _setup_progressbar_styles(theme: Theme) -> void:
	var bg := StyleBoxFlat.new()
	bg.bg_color = Color(INK_SHADOW, 0.9)
	bg.border_color = Color(AGED_BRASS, 0.6)
	bg.set_border_width_all(1)
	bg.set_corner_radius_all(2)

	var fill := StyleBoxFlat.new()
	fill.bg_color = BRIGHT_BRASS
	fill.set_corner_radius_all(2)

	theme.set_stylebox("background", "ProgressBar", bg)
	theme.set_stylebox("fill", "ProgressBar", fill)
	theme.set_font("font", "ProgressBar", spectral_regular())
	theme.set_color("font_color", "ProgressBar", BONE_PARCHMENT)
	theme.set_font_size("font_size", "ProgressBar", FONT_SIZE_SMALL)


static func _setup_lineedit_styles(theme: Theme) -> void:
	var normal := make_content_panel()
	normal.border_color = Color(AGED_BRASS, 0.7)
	normal.set_border_width_all(2)
	normal.set_corner_radius_all(2)

	var focus := normal.duplicate()
	focus.border_color = BRIGHT_BRASS

	theme.set_stylebox("normal", "LineEdit", normal)
	theme.set_stylebox("focus", "LineEdit", focus)
	theme.set_font("font", "LineEdit", eb_garamond_regular())
	theme.set_color("font_color", "LineEdit", BONE_PARCHMENT)
	theme.set_color("font_placeholder_color", "LineEdit", OILED_STEEL)
	theme.set_color("caret_color", "LineEdit", BRIGHT_BRASS)
	theme.set_color("selection_color", "LineEdit", Color(AGED_BRASS, 0.5))


static func _setup_itemlist_styles(theme: Theme) -> void:
	var panel := make_content_panel()
	panel.border_color = Color(AGED_BRASS, 0.6)
	panel.set_border_width_all(2)

	var selected := StyleBoxFlat.new()
	selected.bg_color = Color(AGED_BRASS, 0.35)
	selected.set_corner_radius_all(2)

	theme.set_stylebox("panel", "ItemList", panel)
	theme.set_stylebox("selected", "ItemList", selected)
	theme.set_stylebox("selected_focus", "ItemList", selected)
	theme.set_font("font", "ItemList", eb_garamond_regular())
	theme.set_color("font_color", "ItemList", BONE_PARCHMENT)
	theme.set_color("font_selected_color", "ItemList", BRIGHT_BRASS)


static func _setup_optionbutton_styles(theme: Theme) -> void:
	var normal := make_button_normal()
	normal.content_margin_left = 12
	normal.content_margin_right = 24
	normal.content_margin_top = 6
	normal.content_margin_bottom = 6

	var hover := normal.duplicate()
	hover.border_color = BRIGHT_BRASS

	theme.set_stylebox("normal", "OptionButton", normal)
	theme.set_stylebox("hover", "OptionButton", hover)
	theme.set_stylebox("pressed", "OptionButton", normal)
	theme.set_font("font", "OptionButton", eb_garamond_regular())
	theme.set_color("font_color", "OptionButton", BONE_PARCHMENT)


static func _setup_slider_styles(theme: Theme) -> void:
	var slider_style := StyleBoxFlat.new()
	slider_style.bg_color = Color(INK_SHADOW, 0.95)
	slider_style.border_color = Color(AGED_BRASS, 0.6)
	slider_style.set_border_width_all(1)
	slider_style.set_corner_radius_all(2)

	var grabber := StyleBoxFlat.new()
	grabber.bg_color = BRIGHT_BRASS
	grabber.set_corner_radius_all(4)

	var grabber_area := StyleBoxFlat.new()
	grabber_area.bg_color = Color(AGED_BRASS, 0.7)
	grabber_area.set_corner_radius_all(2)

	theme.set_stylebox("slider", "HSlider", slider_style)
	theme.set_stylebox("grabber_area", "HSlider", grabber_area)
	theme.set_stylebox("grabber_area_highlight", "HSlider", grabber_area)


static func _setup_scroll_styles(theme: Theme) -> void:
	var scroll_bg := StyleBoxFlat.new()
	scroll_bg.bg_color = Color(INK_SHADOW, 0.9)
	scroll_bg.set_corner_radius_all(2)

	var scroll_grabber := StyleBoxFlat.new()
	scroll_grabber.bg_color = AGED_BRASS
	scroll_grabber.set_corner_radius_all(2)

	var scroll_grabber_hover := scroll_grabber.duplicate()
	scroll_grabber_hover.bg_color = BRIGHT_BRASS

	theme.set_stylebox("scroll", "VScrollBar", scroll_bg)
	theme.set_stylebox("grabber", "VScrollBar", scroll_grabber)
	theme.set_stylebox("grabber_highlight", "VScrollBar", scroll_grabber_hover)
	theme.set_stylebox("grabber_pressed", "VScrollBar", scroll_grabber_hover)

	theme.set_stylebox("scroll", "HScrollBar", scroll_bg)
	theme.set_stylebox("grabber", "HScrollBar", scroll_grabber)
	theme.set_stylebox("grabber_highlight", "HScrollBar", scroll_grabber_hover)


static func _setup_tab_styles(theme: Theme) -> void:
	var tab_selected := make_header_strip()
	tab_selected.set_border_width_all(2)
	tab_selected.border_width_bottom = 0
	tab_selected.border_color = BRIGHT_BRASS
	tab_selected.corner_radius_bottom_left = 0
	tab_selected.corner_radius_bottom_right = 0

	var tab_unselected := tab_selected.duplicate()
	tab_unselected.bg_color = Color(IRON_UMBER, 0.75)
	tab_unselected.border_color = Color(AGED_BRASS, 0.6)

	var panel := make_frame_panel()
	panel.corner_radius_top_left = 0

	theme.set_stylebox("tab_selected", "TabContainer", tab_selected)
	theme.set_stylebox("tab_unselected", "TabContainer", tab_unselected)
	theme.set_stylebox("tab_hovered", "TabContainer", tab_selected)
	theme.set_stylebox("panel", "TabContainer", panel)
	theme.set_font("font", "TabContainer", eb_garamond_regular())
	theme.set_color("font_selected_color", "TabContainer", BRIGHT_BRASS)
	theme.set_color("font_unselected_color", "TabContainer", OILED_STEEL)


## Stock-engine tooltip chrome (audit: zero custom tooltips exist project-wide
## today, so this alone lifts every un-migrated hover off the default gray
## popup). The two-tier header/stat-grid/flavor layout lives in ds_tooltip.gd
## for widgets that opt into a _make_custom_tooltip override.
static func _setup_tooltip_styles(theme: Theme) -> void:
	theme.set_stylebox("panel", "TooltipPanel", make_tooltip_panel())
	theme.set_font("font", "TooltipLabel", eb_garamond_regular())
	theme.set_font_size("font_size", "TooltipLabel", FONT_SIZE_SMALL)
	theme.set_color("font_color", "TooltipLabel", BONE_PARCHMENT)
	theme.set_color("font_shadow_color", "TooltipLabel", Color(0, 0, 0, 0.5))


## Create a decorated panel with corner ornaments.
## NOTE: the research's shared corner-motif TextureRect (§Panel recipe,
## "Corner ornament") is not implemented here — no motif texture asset exists
## in the project yet. Flagged rather than fabricated; wire it in once art
## lands. This helper otherwise still matches make_frame_panel()'s language.
static func create_ornate_panel() -> StyleBoxFlat:
	var panel := make_frame_panel()
	panel.set_border_width_all(4)
	panel.set_corner_radius_all(8)
	panel.content_margin_left = 20
	panel.content_margin_right = 20
	panel.content_margin_top = 20
	panel.content_margin_bottom = 20
	return panel


## Create title label style.
static func create_title_style() -> Dictionary:
	return {
		"font_size": FONT_SIZE_TITLE,
		"font_color": BRIGHT_BRASS,
		"shadow_color": Color(0, 0, 0, 0.7),
		"shadow_offset": Vector2(2, 2)
	}


## Create subtitle label style.
static func create_subtitle_style() -> Dictionary:
	return {
		"font_size": FONT_SIZE_HEADER,
		"font_color": OILED_STEEL,
		"shadow_color": Color(0, 0, 0, 0.5),
		"shadow_offset": Vector2(1, 1)
	}
