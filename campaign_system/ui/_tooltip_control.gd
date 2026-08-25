# Shared script for a plain PanelContainer (unit roster cards, etc.) that
# wants the DSTooltip two-tier layout instead of the stock gray tooltip.
# Godot only calls _make_custom_tooltip if tooltip_text is non-empty, so
# callers must set both tooltip_text (fallback) and the "_ds_tooltip_*" meta
# before/after set_script (see unit_roster_panel.gd's _attach_card_tooltip).
extends PanelContainer


func _make_custom_tooltip(for_text: String) -> Control:
	var header: String = str(get_meta("_ds_tooltip_header", for_text))
	var subtitle: String = str(get_meta("_ds_tooltip_subtitle", ""))
	var rows: Array = get_meta("_ds_tooltip_rows", [])
	var flavor: String = str(get_meta("_ds_tooltip_flavor", ""))
	return DSTooltip.build(header, rows, flavor, subtitle)
