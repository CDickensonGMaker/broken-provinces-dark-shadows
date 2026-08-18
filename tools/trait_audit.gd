extends SceneTree
## Audits every GeneralTrait resource.
##
## Run: godot --headless --path . --script tools/trait_audit.gd
##
## Checks three things that have each already gone wrong:
##   1. every trait loads and its conflicts_with targets exist
##   2. the unlock ladder is actually reachable at each career stage
##   3. no trait advertises a modifier that no gameplay code reads — content
##      promising an effect the game never applies is the bug class this
##      whole system kept hitting.
func _init() -> void:
	var tm = load("res://campaign_system/systems/trait_manager.gd").new()
	root.add_child(tm)
	await process_frame

	var total: int = tm.all_traits.size()
	var unlockable: int = 0
	var starting: int = 0
	var dead_mod_users: Array = []
	# Modifiers NO gameplay code reads. A trait that advertises one of these is
	# flavour text: the player is promised an effect the game never applies.
	# Keep this list honest — when a modifier gets wired, delete it from here.
	# (army_speed_mod, army_stamina_mod, rally_success_mod and
	# hatred_morale_bonus were all on this list until 2026-08-18.)
	var DEAD := ["reinforcement_speed_mod",
		"aggression_mod", "caution_mod", "opportunism_mod"]

	for t in tm.all_traits.values():
		if t.is_unlockable:
			unlockable += 1
		else:
			starting += 1
		for m in DEAD:
			if absf(t.get(m)) > 0.0001:
				dead_mod_users.append("%s uses %s" % [t.trait_id, m])

	print("TRAITS total=%d  unlockable=%d  starting-pool=%d" % [total, unlockable, starting])
	print("traits using DEAD modifiers: %d %s" % [dead_mod_users.size(),
		str(dead_mod_users.slice(0, 5))])

	# Ladder reachability: simulate a long career and count what becomes available.
	var GP = load("res://campaign_system/data/general_profile.gd")
	var p = GP.new()
	p.general_name = "Audit"
	var milestones := [1, 2, 5, 9, 14, 20]
	for target in milestones:
		while p.battles_fought < target:
			p.record_battle(true, 30)
		var avail: int = tm.get_unlockable_traits(p).size()
		print("  after %2d battles (%4d kills, rank %-9s): %3d traits unlocked-eligible"
			% [p.battles_fought, p.total_kills, p.get_rank_name(), avail])

	# Conflict sanity: every conflicts_with target must exist.
	var bad_refs: Array = []
	for t in tm.all_traits.values():
		for cid in t.conflicts_with:
			if not tm.all_traits.has(cid):
				bad_refs.append("%s -> %s" % [t.trait_id, cid])
	print("dangling conflict references: %d %s" % [bad_refs.size(), str(bad_refs)])
	quit()
