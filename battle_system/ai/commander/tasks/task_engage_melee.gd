class_name TaskEngageMelee
extends BTNode

## Behavior tree task for melee combat.
## Handles charging and sustained melee engagement.

var commander: CommanderAI
# COMBAT FIX: Reduced from 7.0 to 5.0 to ensure MeleeArea collision (radius 6.0) has already
# triggered before AI engages. This prevents units from "engaging" at 14-25m visual distance.
const MELEE_RANGE: float = 5.0  # Must be INSIDE MeleeArea overlap (2*6.0=12m center-to-center)
# Charges must BEGIN far enough out to accumulate MIN_CHARGE_DISTANCE (10m)
# before the MeleeAreas overlap (12-16m centre-to-centre depending on scene).
# At the old 15.0 the charge started already inside contact range, so
# has_valid_charge() was false on every AI charge and charge impact/knockback
# were dead code in AI play (found 2026-08-17).
const CHARGE_RANGE: float = 35.0
const DEFENSIVE_ENGAGE_RANGE: float = 18.0  # Auto-engage enemies within this range when DEFENSIVE

func _init(p_commander: CommanderAI) -> void:
	super._init("EngageMelee")
	commander = p_commander


func tick(_delta: float) -> Status:
	## Engage target in melee combat.

	var regiment: Node = commander.regiment
	if not regiment or not is_instance_valid(regiment):
		return Status.FAILURE

	# Artillery units should NEVER melee - they stay at range and retreat if necessary
	# Return FAILURE so behavior tree doesn't push them into melee
	if regiment.data and regiment.data.unit_type == UnitType.Type.ARTILLERY:
		return Status.FAILURE

	# Validate target - check for freed instances before accessing properties
	var target_ref: Variant = blackboard.get("target")
	if target_ref == null or not is_instance_valid(target_ref):
		return Status.FAILURE

	var target: Node = target_ref as Node
	if not target:
		return Status.FAILURE

	if target.state == Regiment.State.DEAD:
		commander.clear_target()
		return Status.FAILURE

	var distance: float = regiment.global_position.distance_to(target.global_position)

	# Already engaged? Don't issue any new orders - let combat resolve
	if regiment.state == Regiment.State.ENGAGING:
		return Status.RUNNING

	# In melee range - register the melee FIRST, and only flip states if the
	# CombatManager accepted it. Setting ENGAGING before a begin_melee that
	# no-ops (deployment phase, invalid pair) froze both regiments in a fake
	# engagement no system would ever resolve (found 2026-08-17).
	if distance <= MELEE_RANGE:
		if not CombatManager.begin_melee(regiment, target):
			return Status.FAILURE
		regiment.leader.stop_movement()
		regiment.set_state(Regiment.State.ENGAGING)
		# Also stop the target if they're an enemy
		if target.is_player_controlled != regiment.is_player_controlled:
			target.leader.stop_movement()
			if target.state != Regiment.State.ENGAGING:
				target.set_state(Regiment.State.ENGAGING)
		return Status.RUNNING

	# DEFENSIVE STANCE - hold position, only engage if enemy comes close
	# Per game bible: "Holds position, will attack threats approaching"
	if commander.current_stance == CommanderAI.Stance.DEFENSIVE:
		if distance <= DEFENSIVE_ENGAGE_RANGE:
			# Enemy close enough - short move to engage
			if regiment.state != Regiment.State.MARCHING:
				commander.issue_move_order(target.global_position)
			return Status.RUNNING
		else:
			# Enemy too far - hold position, clear target, wait for them to approach
			commander.clear_target()
			return Status.FAILURE

	# In charge range - charge! (only for non-DEFENSIVE stances)
	# Initiate ONCE: re-issuing every BT tick reset charge_start_position each
	# 2s, so accumulated charge distance never reached the 10m validity minimum
	# and no AI charge ever counted (found 2026-08-17).
	if distance <= CHARGE_RANGE and regiment.data.charge_bonus > 0:
		if regiment.current_order != OrderType.Type.CHARGE:
			if DebugFlags and DebugFlags.combat:
				print("[CHARGE] %s initiating at %.1fm (order was %d)" % [
					regiment.data.regiment_name, distance, regiment.current_order])
			_initiate_charge(target)
		return Status.RUNNING

	# Need to get closer - re-issue move if stopped but still outside melee range
	# Previously only checked != MARCHING, causing deadlock when infantry
	# reached destination (state -> IDLE) but was still outside MELEE_RANGE
	if regiment.state == Regiment.State.IDLE:
		commander.issue_move_order(target.global_position)
	return Status.RUNNING


func _initiate_charge(target: Node) -> void:
	## Begin a charge towards the target.
	if not is_instance_valid(target):
		return

	var regiment: Node = commander.regiment
	if not regiment or not is_instance_valid(regiment):
		return

	# Apply charge morale effect to enemy
	if target.has_method("get") and target.get("unit_morale"):
		var is_cavalry: bool = regiment.data.unit_type == UnitType.Type.CAVALRY
		if is_cavalry:
			var event: MoraleEvent = MoraleEvent.cavalry_charge(regiment.global_position)
			target.unit_morale.apply_event_to_all(event)
		else:
			var event: MoraleEvent = MoraleEvent.infantry_charge(regiment.global_position)
			target.unit_morale.apply_event_to_all(event)

	# Issue charge order
	commander.issue_charge_order(target)
