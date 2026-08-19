# The /root-resident half of campaign_loop_probe — see that file's header.
extends Node

const BOOT_TIMEOUT_SEC: float = 60.0

var _failures: int = 0
var _last_battle_result: Dictionary = {}


func _ready() -> void:
	BattleSignals.battle_ended.connect(func(result: Dictionary) -> void:
		_last_battle_result = result)
	_run.call_deferred()


func _say(line: String) -> void:
	printerr(line)


func _check(ok: bool, what: String) -> void:
	if ok:
		_say("  [OK]   " + what)
	else:
		_failures += 1
		_say("  [FAIL] " + what)


## Await until predicate() is true or timeout. Returns success.
func _await_until(predicate: Callable, what: String, timeout: float = BOOT_TIMEOUT_SEC) -> bool:
	var waited := 0.0
	while waited < timeout:
		if predicate.call():
			return true
		await get_tree().create_timer(0.5).timeout
		waited += 0.5
	_check(false, "TIMEOUT waiting for: " + what)
	return false


func _player_regiment_count() -> int:
	return get_tree().get_nodes_in_group("player_regiments").size()


func _run() -> void:
	_say("===== CAMPAIGN LOOP PROBE (full, real scenes) =====")

	# --- 1. New campaign ---
	CampaignManager.start_new_campaign()
	_check(CampaignManager.player_general_profile != null, "new campaign creates a general")
	_check(CampaignManager.battalions.size() > 0, "starting battalion exists")

	# --- 2. Contracts on TURN 1 ---
	await get_tree().process_frame
	var contracts: Array = ContractManager.get_available_contracts()
	_check(contracts.size() > 0, "contracts offered on turn 1 (%d)" % contracts.size())
	if contracts.is_empty():
		return _finish()

	var pick1 = _pick_single_battle_contract(contracts)
	if pick1 == null:
		_say("  [SKIP] all offered contracts are multi-battle (CAPTURE_TERRITORY); "
			+ "single-battle payout assertions do not apply this run")
		return _finish()
	if not await _fight_contract_battle(pick1, 1):
		return _finish()

	# --- 8. Round two: the loop LOOPS ---
	var contracts2: Array = ContractManager.get_available_contracts()
	_check(contracts2.size() > 0, "contracts still on offer after battle 1 (%d)" % contracts2.size())
	if contracts2.is_empty():
		return _finish()
	var pick2 = _pick_single_battle_contract(contracts2)
	if pick2 == null:
		_say("  [SKIP] round two offered only multi-battle contracts")
		return _finish()
	if not await _fight_contract_battle(pick2, 2):
		return _finish()

	_finish()


## CAPTURE_TERRITORY contracts deliberately stay active and unpaid across
## multiple battles — the single-battle payout assertions only hold for
## one-battle objectives.
##
## Returns null when the offer sheet contains ONLY multi-battle contracts.
## The old fallback was `return contracts[0]`, which handed back a
## CAPTURE_TERRITORY contract anyway and then asserted a single-battle payout
## against it. Contract generation is random, so roughly one run in three
## failed with "paid exactly once: 3000 -> 3000" — the game behaving CORRECTLY
## (territory contracts pay only when the last settlement falls) being reported
## as a defect. A gate that cries wolf gets bypassed, so this now skips instead.
func _pick_single_battle_contract(contracts: Array):
	for c in contracts:
		if c.objective_type != ContractData.ObjectiveType.CAPTURE_TERRITORY:
			return c
	return null


## Accept + march + boot + force-win + return; all loop assertions inside.
## Returns false to abort the probe.
func _fight_contract_battle(contract, round_num: int) -> bool:
	_say("--- contract battle %d: %s ---" % [round_num, contract.contract_name])
	_check(ContractManager.accept_contract(contract), "contract accepted")
	var battalion = CampaignManager.battalions[0]
	var expected_units: int = battalion.regiments.size()
	var first_name: String = battalion.regiments[0].regiment_name
	var starting: int = battalion.regiments[0].current_soldiers
	var gold_before: int = CampaignManager.current_gold

	ContractManager.start_contract_battle(battalion)

	# Battle scene must boot with the CAMPAIGN army, not a stress roster
	if not await _await_until(func() -> bool: return _player_regiment_count() > 0,
			"battle %d scene boots player regiments" % round_num):
		return false
	# Let the spawn wave settle
	await get_tree().create_timer(2.0).timeout
	var spawned: Array = get_tree().get_nodes_in_group("player_regiments")
	_check(spawned.size() == expected_units,
		"battle %d fields the battalion's %d regiments (got %d)" % [round_num, expected_units, spawned.size()])
	var names: Array[String] = []
	for reg in spawned:
		if reg.data:
			names.append(reg.data.regiment_name)
	_check(first_name in names,
		"campaign regiment '%s' is on the field (not a stress roster)" % first_name)
	_check(DeploymentManager.is_deployment_phase(),
		"battle %d begins in DEPLOYMENT phase" % round_num)

	# Enter combat, then force a player victory through the real end path
	DeploymentManager.start_battle()
	await get_tree().create_timer(1.5).timeout
	_check(BattleManager.is_battle_active, "battle %d is active after start" % round_num)
	_last_battle_result = {}
	BattleManager._end_battle("player")
	await get_tree().process_frame
	_check(_last_battle_result.get("winner", "") == "player",
		"battle_ended reports player victory")

	# Return to campaign through the real transition
	BattleTransition.return_to_campaign(_last_battle_result)
	if not await _await_until(func() -> bool:
			var cs := get_tree().current_scene
			return cs != null and cs.scene_file_path.contains("campaign_map"),
			"return to campaign map after battle %d" % round_num):
		return false
	await get_tree().process_frame

	# --- Payout: EXACTLY once ---
	var expected_gold: int = gold_before + contract.gold_reward
	_check(CampaignManager.current_gold == expected_gold,
		"paid exactly once: %d -> %d (reward %d)" % [gold_before, CampaignManager.current_gold, contract.gold_reward])
	_check(CampaignManager.completed_contracts.count(contract.contract_id) == 1,
		"completed_contracts holds the id exactly once")
	_check(ContractManager.get_active_contract() == null, "active contract cleared")

	# --- Casualties + veterancy persisted (only assert shape, values vary) ---
	_check(battalion.regiments[0].current_soldiers <= starting,
		"casualty report applied to campaign resource (%d -> %d)" % [starting, battalion.regiments[0].current_soldiers])

	# --- Save round-trip keeps the loadout ---
	var reg_full: Dictionary = CampaignManager._serialize_regiment(battalion.regiments[0])
	_check(reg_full.get("weapon_class", -1) == battalion.regiments[0].weapon_class, "save carries weapon_class")
	var restored: RegimentData = CampaignManager._deserialize_regiment(reg_full)
	_check(restored.current_soldiers == battalion.regiments[0].current_soldiers, "save round-trip keeps current_soldiers")
	return true


func _finish() -> void:
	_say("===== CAMPAIGN LOOP: %d failure(s) =====" % _failures)
	get_tree().quit(1 if _failures > 0 else 0)
