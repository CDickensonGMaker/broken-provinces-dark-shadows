# Shared script for a plain Button that wants the DSTooltip two-tier layout
# instead of the stock gray tooltip. Godot only calls _make_custom_tooltip if
# tooltip_text is non-empty, so callers must set both tooltip_text (fallback)
# and the "_ds_tooltip_header"/"_ds_tooltip_flavor" meta before/after
# set_script (see reinforcement_panel.gd's _attach_tooltip).
extends Button


func _make_custom_tooltip(for_text: String) -> Control:
	var header: String = str(get_meta("_ds_tooltip_header", for_text))
	var flavor: String = str(get_meta("_ds_tooltip_flavor", ""))
	return DSTooltip.build(header, [], flavor)
