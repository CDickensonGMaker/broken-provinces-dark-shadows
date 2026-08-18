# Proves the campaign loop closes FOR REAL: new campaign -> contract on turn 1
# -> march -> the actual battle scene boots with the actual campaign armies ->
# battle ends -> paid exactly once, casualties + veterancy persist -> a SECOND
# contract battle boots in the same session. Every assertion maps to a loop
# break found in the 2026-08-17 audit (stress hijack, orphan contract path,
# double payout, deployment phase stuck in COMBAT).
#
#   godot --headless --path . tools/campaign_loop_probe.tscn
#
# The probe scene is REPLACED by real scene changes, so the logic runs in a
# runner parented to /root that survives them. Exit 0 = loop closed.
extends Node

const BOOT_TIMEOUT_SEC: float = 60.0


func _ready() -> void:
	# The probe scene dies at the first change_scene; the runner lives on /root.
	var runner := Node.new()
	runner.name = "CampaignLoopRunner"
	runner.set_script(load("res://tools/campaign_loop_runner.gd"))
	get_tree().root.add_child.call_deferred(runner)
