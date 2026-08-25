extends Node

const TerrainHelperScript = preload("res://battle_system/terrain/terrain_helper.gd")


var selected_regiments: Array[Regiment] = []
# int -> { "regiments": Array[Regiment], "locked": bool, "lock_offsets": Dictionary }
# lock_offsets is Regiment -> Vector3, the regiment's XZ offset from the
# group's centroid captured at the moment the group was locked (see
# _capture_lock_offsets). Unlocked groups always carry locked=false and an
# empty lock_offsets — save/recall reads only ["regiments"] for them, so
# behaviour for unlocked groups is unchanged from the old int->Array shape.
var saved_groups: Dictionary = {}
var drag_start: Vector2 = Vector2.ZERO
var is_dragging: bool = false
var last_click_time: float = 0.0
var last_clicked_regiment: Regiment = null
const DOUBLE_CLICK_TIME: float = 0.3
var _show_spell_ranges: bool = false

# QOL Phase 5: Hover preview state
var _hovered_regiment: Regiment = null
var _hover_update_timer: float = 0.0
const HOVER_UPDATE_INTERVAL: float = 0.1  # Update hover 10x/sec


func _process(delta: float) -> void:
	# QOL Phase 5: Hover preview - update periodically
	_hover_update_timer += delta
	if _hover_update_timer >= HOVER_UPDATE_INTERVAL:
		_hover_update_timer = 0.0
		_update_hover_state()


func _unhandled_input(event: InputEvent) -> void:
	# Handle ALT key for spell range display toggle
	if event is InputEventKey:
		if event.keycode == KEY_ALT:
			_show_spell_ranges = event.pressed
			_update_spell_range_display()


func _input(event):
	# Skip all input processing when on the campaign map
	if _is_campaign_map_active():
		return

	# Right-click move orders are now handled by FormationDragHandler
	# which supports both simple moves and drag-to-set-formation

	# Skip mouse input if not in battle viewport (e.g., clicking control panel in unit zoo)
	if event is InputEventMouseButton or event is InputEventMouseMotion:
		if not _is_mouse_in_battle_viewport():
			return

	if event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_LEFT:
		# During deployment, DeploymentManager handles unit dragging
		# We only handle selection when not dragging a unit
		var is_deployment = DeploymentManager and DeploymentManager.is_deployment_phase()
		var deployment_dragging = is_deployment and DeploymentManager.dragging_regiment != null

		if event.pressed:
			drag_start = event.position
			is_dragging = false
		else:
			# Don't process selection if deployment was dragging a unit
			if not deployment_dragging:
				if is_dragging:
					_finish_drag_select(event.position)
				else:
					_single_select(event.position)
			is_dragging = false

	if event is InputEventMouseMotion and Input.is_mouse_button_pressed(MOUSE_BUTTON_LEFT):
		# Check if deployment is dragging a unit
		var is_deployment = DeploymentManager and DeploymentManager.is_deployment_phase()
		var deployment_dragging = is_deployment and DeploymentManager.dragging_regiment != null
		var dist = event.position.distance_to(drag_start)

		if not deployment_dragging and dist > 5:
			is_dragging = true

	# Handle keyboard input
	if event is InputEventKey and event.pressed:
		_handle_key_input(event)


func _handle_key_input(event: InputEventKey):
	# Ctrl+G: Create next available group (1-9)
	if event.ctrl_pressed and event.keycode == KEY_G:
		_create_next_group()
		return

	# Ctrl+A: Select the whole army (Total War invariant control scheme; see
	# production/war_room/ui_polish_2026-08-25/
	# research_tw_controls_and_design_language.md Part 1 item 1).
	# CONFLICT: camera/battle_camera.gd:74 polls KEY_A with no ctrl_pressed
	# guard (`if Input.is_action_pressed("ui_left") or Input.is_key_pressed(KEY_A)`),
	# so holding Ctrl+A also pans the camera left. battle_camera.gd is outside
	# this pass's owned files — flagged for a follow-up: guard that poll with
	# `and not Input.is_key_pressed(KEY_CTRL)`.
	if event.ctrl_pressed and event.keycode == KEY_A:
		_select_whole_army()
		return

	# Control groups: Ctrl+0-9 save, 0-9 recall, Shift+0-9 add to selection
	for i in range(10):
		var key: int = KEY_0 + i
		if event.keycode == key:
			if event.ctrl_pressed:
				_save_group(i)
			elif event.shift_pressed:
				_add_group_to_selection(i)
			else:
				_recall_group(i)
			return

	# Stance hotkeys (Z, X, C, V)
	if not selected_regiments.is_empty():
		match event.keycode:
			KEY_Z:
				_set_stance_for_selected(StanceType.Type.AGGRESSIVE)
			KEY_X:
				_set_stance_for_selected(StanceType.Type.DEFENSIVE)
			KEY_C:
				_set_stance_for_selected(StanceType.Type.HOLD_GROUND)
			KEY_V:
				_set_stance_for_selected(StanceType.Type.SKIRMISH)
			KEY_G:
				# Guard mode - next click sets target
				_enter_guard_mode()

	# Formation hotkeys (F1-F4)
	if not selected_regiments.is_empty():
		match event.keycode:
			KEY_F1:
				_set_formation_for_selected(FormationType.Type.LINE)
			KEY_F2:
				_set_formation_for_selected(FormationType.Type.COLUMN)
			KEY_F3:
				_set_formation_for_selected(FormationType.Type.WEDGE)
			KEY_F4:
				_set_formation_for_selected(FormationType.Type.SQUARE)

	# Ability hotkeys (Q, E, F)
	if not selected_regiments.is_empty():
		match event.keycode:
			KEY_Q:
				_use_ability_hotkey(0)  # First ability
			KEY_E:
				_use_ability_hotkey(1)  # Second ability
			KEY_F:
				_use_ability_hotkey(2)  # Third ability (moved from R)

	# Run/Walk toggle (R key)
	if event.keycode == KEY_R and not selected_regiments.is_empty():
		_toggle_run_for_selected()

	# Hold position command (H key - not S, since S is used for WASD camera)
	if event.keycode == KEY_H:
		for regiment in selected_regiments:
			regiment.give_order(OrderType.Type.HOLD_POSITION, null, false, false, true)

	# === CAMERA SHORTCUTS (QOL Phase 1) ===

	# Space: Focus on selected units (cycles through if multiple)
	if event.keycode == KEY_SPACE and not selected_regiments.is_empty():
		_camera_focus_selected()
		return

	# Home: Focus on player's general
	if event.keycode == KEY_HOME:
		_camera_focus_general()
		return

	# End: Focus on battle center
	if event.keycode == KEY_END:
		_camera_focus_battle_center()
		return

	# Pause toggle (P key)
	if event.keycode == KEY_P:
		_toggle_pause()
		return

	# Camera bookmarks: F5-F8 to save, Shift+F5-F8 to recall
	for i in 4:
		var save_key: int = KEY_F5 + i
		if event.keycode == save_key:
			if event.shift_pressed:
				_camera_recall_bookmark(i)
			else:
				_camera_save_bookmark(i)
			return
func _single_select(screen_pos: Vector2):
	var regiment: Regiment = _raycast_regiment(screen_pos)
	var current_time: float = Time.get_unix_time_from_system()

	# Check for double-click on same unit
	if regiment and regiment == last_clicked_regiment:
		if current_time - last_click_time < DOUBLE_CLICK_TIME:
			# Double-click: select all units of same type
			_select_all_of_type(regiment)
			last_clicked_regiment = null
			return

	last_click_time = current_time
	last_clicked_regiment = regiment

	# Shift+click: add to selection
	# Ctrl+click: toggle in selection
	if Input.is_key_pressed(KEY_SHIFT):
		if regiment and regiment.is_player_controlled:
			_add_to_selection(regiment)
	elif Input.is_key_pressed(KEY_CTRL):
		if regiment and regiment.is_player_controlled:
			if regiment in selected_regiments:
				_remove_from_selection(regiment)
			else:
				_add_to_selection(regiment)
	else:
		# Normal click: clear and select
		clear_selection()
		if regiment and regiment.is_player_controlled:
			_add_to_selection(regiment)
func _finish_drag_select(end_pos: Vector2):
	# Shift or Ctrl: add to existing selection
	if not Input.is_key_pressed(KEY_CTRL) and not Input.is_key_pressed(KEY_SHIFT):
		clear_selection()
	var box: Rect2 = Rect2(drag_start, end_pos - drag_start).abs()
	for regiment in get_tree().get_nodes_in_group("player_regiments"):
		if _regiment_in_screen_rect(regiment, box):
			_add_to_selection(regiment)
func _add_to_selection(regiment: Regiment):
	if regiment not in selected_regiments:
		selected_regiments.append(regiment)
		# Show selection ring (QOL Phase 3)
		if regiment.has_method("set_selected_visual"):
			regiment.set_selected_visual(true)
		BattleSignals.regiment_selected.emit(regiment)


func clear_selection():
	for r in selected_regiments:
		# Hide selection ring (QOL Phase 3)
		if is_instance_valid(r) and r.has_method("set_selected_visual"):
			r.set_selected_visual(false)
		BattleSignals.regiment_deselected.emit(r)
	selected_regiments.clear()
	BattleSignals.selection_cleared.emit()
func _save_group(id: int):
	# Re-saving an already-locked group keeps it locked (composition changed,
	# not the player's lock intent) and re-captures offsets around the new
	# membership; a fresh/unlocked group stays unlocked exactly as before.
	var was_locked: bool = saved_groups.has(id) and saved_groups[id].get("locked", false)
	saved_groups[id] = {
		"regiments": selected_regiments.duplicate(),
		"locked": was_locked,
		"lock_offsets": {}
	}
	if was_locked:
		_capture_lock_offsets(id)
	BattleSignals.group_saved.emit(id, saved_groups[id]["regiments"])
func _recall_group(id: int):
	if saved_groups.has(id):
		clear_selection()
		for r in saved_groups[id]["regiments"]:
			if is_instance_valid(r):
				_add_to_selection(r)
		BattleSignals.group_recalled.emit(id)


func _select_whole_army() -> void:
	"""Select every living player regiment (Ctrl+A). Reuses the same
	clear -> _add_to_selection path _recall_group uses so cards, rings and
	signals sync exactly as group recall does."""
	clear_selection()
	for regiment in get_tree().get_nodes_in_group("player_regiments"):
		if is_instance_valid(regiment) and regiment.state != Regiment.State.DEAD:
			_add_to_selection(regiment)
func _raycast_regiment(screen_pos: Vector2) -> Regiment:
	var viewport := _get_battle_viewport()
	if not viewport:
		return null
	var camera := viewport.get_camera_3d()
	if camera == null:
		return null
	var world_3d := viewport.get_world_3d()
	if not world_3d:
		return null
	# Convert screen position to battle viewport coordinates
	var vp_pos := _convert_to_battle_viewport_pos(screen_pos)
	var ray_origin = camera.project_ray_origin(vp_pos)
	var ray_dir = camera.project_ray_normal(vp_pos)
	var ray_end = ray_origin + ray_dir * 1000
	var space = world_3d.direct_space_state

	# First try to detect areas (units)
	var query = PhysicsRayQueryParameters3D.create(ray_origin, ray_end)
	query.collide_with_areas = true  # Enable Area3D detection (MeleeArea)
	query.collide_with_bodies = true
	query.collision_mask = 2  # Only check layer 2 (units)
	var result = space.intersect_ray(query)

	if result:
		var collider = result.collider
		# Check if collider's owner/parent is a Regiment (e.g., MeleeArea)
		var parent = collider.get_parent()
		while parent:
			if parent is Regiment:
				return parent
			parent = parent.get_parent()

	# FALLBACK: Screen-space distance check (more reliable for RTS selection)
	# If raycast failed, check if click is near any regiment's screen position
	var closest_regiment: Regiment = null
	var closest_dist: float = 18.0  # Keep fallback strict to avoid "off" picks

	for regiment in get_tree().get_nodes_in_group("all_regiments"):
		if regiment is Regiment:
			if camera.is_position_behind(regiment.global_position):
				continue
			var regiment_screen_pos = camera.unproject_position(regiment.global_position)
			var dist = vp_pos.distance_to(regiment_screen_pos)
			if dist < closest_dist:
				closest_dist = dist
				closest_regiment = regiment

	return closest_regiment
func _regiment_in_screen_rect(regiment: Regiment, rect: Rect2) -> bool:
	var viewport := _get_battle_viewport()
	if not viewport:
		return false
	var camera := viewport.get_camera_3d()
	if camera == null:
		return false
	var screen_pos = camera.unproject_position(regiment.global_position)
	# Convert rect to battle viewport coordinates for comparison
	var vp_rect := Rect2(
		_convert_to_battle_viewport_pos(rect.position),
		_convert_to_battle_viewport_pos(rect.position + rect.size) - _convert_to_battle_viewport_pos(rect.position)
	)
	return vp_rect.has_point(screen_pos)


func select_regiment(regiment: Regiment):
	"""Public method to select a regiment from UI"""
	if not regiment or not regiment.is_player_controlled:
		return
	clear_selection()
	_add_to_selection(regiment)


func add_to_selection(regiment: Regiment):
	"""Public method to add a regiment to selection (shift+click from UI)"""
	if not regiment or not regiment.is_player_controlled:
		return
	_add_to_selection(regiment)


# Note: Move orders are now handled by FormationDragHandler
# which supports both simple right-click moves and drag-to-set-formation
func _issue_move_order(screen_pos: Vector2):
	"""Issue move order to selected regiments via right-click (legacy)"""
	if selected_regiments.is_empty():
		return

	var target = _raycast_ground(screen_pos)
	if target == Vector3.INF:
		return

	# Move all selected regiments to target
	for regiment in selected_regiments:
		if is_instance_valid(regiment):
			regiment.give_order(OrderType.Type.MOVE, target, false, false, true)


func _raycast_ground(screen_pos: Vector2) -> Vector3:
	"""Raycast to find ground position under mouse"""
	var viewport := _get_battle_viewport()
	if not viewport:
		return Vector3.INF
	var camera: Camera3D = viewport.get_camera_3d()
	if camera == null:
		return Vector3.INF
	var world_3d := viewport.get_world_3d()
	if not world_3d:
		return Vector3.INF

	var vp_pos := _convert_to_battle_viewport_pos(screen_pos)
	var ray_origin: Vector3 = camera.project_ray_origin(vp_pos)
	var ray_dir: Vector3 = camera.project_ray_normal(vp_pos)
	var ray_end: Vector3 = ray_origin + ray_dir * 1000

	var space: PhysicsDirectSpaceState3D = world_3d.direct_space_state
	var query: PhysicsRayQueryParameters3D = PhysicsRayQueryParameters3D.create(ray_origin, ray_end)
	query.collision_mask = 1  # Terrain layer

	var result: Dictionary = space.intersect_ray(query)
	if result:
		return result.position

	# Fallback: intersect ray with y=0 and then snap to actual terrain height.
	if ray_dir.y != 0:
		var t: float = -ray_origin.y / ray_dir.y
		if t > 0:
			var fallback_pos: Vector3 = ray_origin + ray_dir * t
			fallback_pos.y = TerrainHelperScript.get_height_at(get_tree(), fallback_pos)
			return fallback_pos

	return Vector3.INF


func _remove_from_selection(regiment: Regiment):
	"""Remove a regiment from selection"""
	var idx: int = selected_regiments.find(regiment)
	if idx >= 0:
		selected_regiments.remove_at(idx)
		# The ring was never cleared here (only in clear_selection), so a
		# ctrl-click-deselected regiment kept glowing on the field forever.
		if is_instance_valid(regiment) and regiment.has_method("set_selected_visual"):
			regiment.set_selected_visual(false)
		BattleSignals.regiment_deselected.emit(regiment)


func _select_all_of_type(regiment: Regiment):
	"""Select all units of the same type on screen"""
	if not regiment or not regiment.data:
		return

	clear_selection()
	var target_type: UnitType.Type = regiment.data.unit_type

	for reg in get_tree().get_nodes_in_group("player_regiments"):
		if reg is Regiment and reg.data and reg.data.unit_type == target_type:
			_add_to_selection(reg)


func _add_group_to_selection(id: int):
	"""Add a saved group to current selection without clearing"""
	if saved_groups.has(id):
		for r in saved_groups[id]["regiments"]:
			if is_instance_valid(r):
				_add_to_selection(r)


func _create_next_group():
	"""Create group in first empty slot (1-9)"""
	if selected_regiments.is_empty():
		return

	# Find first empty slot (1-9, skip 0)
	for i in range(1, 10):
		var group_is_empty: bool = not saved_groups.has(i) or saved_groups[i]["regiments"].is_empty()
		# Also check if all units in group are dead (effectively empty)
		if saved_groups.has(i):
			var any_valid: bool = false
			for r in saved_groups[i]["regiments"]:
				if is_instance_valid(r) and r.state != Regiment.State.DEAD:
					any_valid = true
					break
			if not any_valid:
				group_is_empty = true

		if group_is_empty:
			_save_group(i)
			if DebugFlags and DebugFlags.battle_setup:
				print("[SelectionManager] Created control group %d" % i)
			return

	# All full - find oldest/smallest group to overwrite
	push_warning("[SelectionManager] All 9 control groups are full - overwriting group 9")
	_save_group(9)


# === STANCE MANAGEMENT ===

func _set_stance_for_selected(stance: StanceType.Type):
	"""Set stance for all selected regiments"""
	for regiment in selected_regiments:
		if is_instance_valid(regiment):
			regiment.set_stance(stance)


var _guard_mode_active: bool = false

func _enter_guard_mode():
	"""Enter guard mode - next click on friendly unit sets guard target"""
	_guard_mode_active = true
	# TODO: Change cursor to guard cursor


func _check_guard_click(screen_pos: Vector2) -> bool:
	"""Check if we're in guard mode and handle guard target selection"""
	if not _guard_mode_active:
		return false

	var target: Regiment = _raycast_regiment(screen_pos)
	if target and target.is_player_controlled:
		for regiment in selected_regiments:
			if is_instance_valid(regiment) and regiment != target:
				regiment.set_stance(StanceType.Type.GUARD, target)

	_guard_mode_active = false
	return true


# === FORMATION MANAGEMENT ===

func _set_formation_for_selected(formation: FormationType.Type):
	"""Set formation for all selected regiments"""
	for regiment in selected_regiments:
		if is_instance_valid(regiment):
			regiment.set_formation(formation)


# === ABILITY MANAGEMENT ===

func _use_ability_hotkey(slot: int):
	"""Use ability in the given slot for selected units"""
	for regiment in selected_regiments:
		if not is_instance_valid(regiment) or not regiment.abilities:
			continue

		var abilities_list: Array = regiment.abilities.available_abilities
		if slot < abilities_list.size():
			var ability: AbilityType.Type = abilities_list[slot]
			var data: AbilityData = AbilityType.get_ability(ability)
			var target_mode: int = data.target_mode if data else AbilityType.TargetMode.SELF

			match target_mode:
				AbilityType.TargetMode.SELF, AbilityType.TargetMode.NONE:
					regiment.use_ability(ability)
				AbilityType.TargetMode.ENEMY:
					# Use current AI target or nearest enemy
					if regiment.ai_controller and regiment.ai_controller.current_target:
						regiment.use_ability(ability, regiment.ai_controller.current_target)
					else:
						var nearest: Regiment = regiment._find_nearest_enemy()
						if nearest:
							regiment.use_ability(ability, nearest)
				AbilityType.TargetMode.DIRECTION:
					# Use facing direction
					var forward: Vector3 = -regiment.global_transform.basis.z
					regiment.use_ability(ability, regiment.global_position + forward * 30.0)


# === RUN/WALK TOGGLE ===

func _toggle_run_for_selected() -> void:
	"""Toggle run/walk mode for selected regiments. If any are walking, set all to run. Otherwise, set all to walk."""
	if selected_regiments.is_empty():
		return

	# Check if any selected regiment is walking
	var any_walking: bool = false
	for regiment in selected_regiments:
		if not is_instance_valid(regiment) or not regiment.leader:
			continue
		if regiment.leader.move_mode == RegimentLeader.MoveMode.WALK:
			any_walking = true
			break

	# If any are walking, set all to run. Otherwise, set all to walk.
	# Don't override CHARGE mode.
	var new_mode: RegimentLeader.MoveMode = (
		RegimentLeader.MoveMode.RUN if any_walking
		else RegimentLeader.MoveMode.WALK
	)

	for regiment in selected_regiments:
		if not is_instance_valid(regiment) or not regiment.leader:
			continue
		# Don't interrupt charge mode
		if regiment.leader.move_mode != RegimentLeader.MoveMode.CHARGE:
			regiment.leader.set_move_mode(new_mode)

	# Emit signal for UI update
	BattleSignals.move_mode_changed.emit(new_mode)


# === RANGE DISPLAY ===

func _update_spell_range_display() -> void:
	"""Update spell range display for all selected regiments based on ALT key state."""
	for regiment in selected_regiments:
		if not is_instance_valid(regiment):
			continue
		if regiment.range_indicator:
			if regiment.range_indicator.has_method("show_spell_ranges"):
				regiment.range_indicator.show_spell_ranges(_show_spell_ranges)


# === CAMPAIGN MAP CHECK ===

func _is_campaign_map_active() -> bool:
	"""Check if we're on the campaign map - skip battle selection processing"""
	var tree := get_tree()
	if not tree:
		return false
	var current_scene := tree.current_scene
	return current_scene and current_scene.name == "CampaignMap"


# === CAMERA SHORTCUTS (QOL Phase 1) ===

var _last_focused_index: int = 0  # For cycling through multiple selections

func _camera_focus_selected() -> void:
	"""Focus camera on selected units. Cycles through if multiple selected."""
	if selected_regiments.is_empty():
		return
	var camera := _get_battle_camera()
	if not camera:
		return

	# Cycle through selected if multiple
	var target = selected_regiments[_last_focused_index % selected_regiments.size()]
	_last_focused_index += 1
	if camera.has_method("center_on_regiment"):
		camera.center_on_regiment(target)


func _camera_focus_general() -> void:
	"""Focus camera on the player's general (unit with aura)."""
	var general := _find_player_general()
	if general and is_instance_valid(general):
		var camera := _get_battle_camera()
		if camera and camera.has_method("center_on_regiment"):
			camera.center_on_regiment(general)


func _camera_focus_battle_center() -> void:
	"""Focus camera on the centroid of all units in battle."""
	var all_units: Array = (
		get_tree().get_nodes_in_group("player_regiments") +
		get_tree().get_nodes_in_group("enemy_regiments")
	)
	if all_units.is_empty():
		return

	var center := Vector3.ZERO
	var count: int = 0
	for u in all_units:
		if is_instance_valid(u) and u.state != Regiment.State.DEAD:
			center += u.global_position
			count += 1
	if count > 0:
		center /= count
		var camera := _get_battle_camera()
		if camera and camera.has_method("center_on_position"):
			camera.center_on_position(center)


func _camera_save_bookmark(slot: int) -> void:
	"""Save current camera position to a bookmark slot."""
	var camera := _get_battle_camera()
	if camera and camera.has_method("save_bookmark"):
		camera.save_bookmark(slot)


func _camera_recall_bookmark(slot: int) -> void:
	"""Recall a saved camera bookmark."""
	var camera := _get_battle_camera()
	if camera and camera.has_method("snap_to_bookmark"):
		camera.snap_to_bookmark(slot)


func _find_player_general() -> Node:
	"""Find the player's general (unit with aura)."""
	for r in get_tree().get_nodes_in_group("player_regiments"):
		if r.data and r.data.has_aura:
			return r
	return null


func _get_battle_camera() -> Camera3D:
	"""Get the battle camera from scene group."""
	var cameras := get_tree().get_nodes_in_group("battle_camera")
	return cameras[0] as Camera3D if cameras.size() > 0 else null


func _get_battle_viewport() -> Viewport:
	"""Get the viewport containing the battle camera.
	This supports both main viewport (battle scene) and SubViewport (unit zoo)."""
	var camera := _get_battle_camera()
	if camera:
		return camera.get_viewport()
	return get_viewport()


func _convert_to_battle_viewport_pos(screen_pos: Vector2) -> Vector2:
	"""Convert main window screen position to battle viewport position.
	Handles SubViewport offset when unit zoo uses embedded viewport."""
	var battle_vp := _get_battle_viewport()
	var main_vp := get_viewport()

	# If same viewport, no conversion needed
	if battle_vp == main_vp:
		return screen_pos

	# Find the SubViewportContainer that holds the battle viewport
	var container := _find_viewport_container(battle_vp)
	if container:
		# Convert to container-local coordinates
		var container_rect := container.get_global_rect()
		var local_pos := screen_pos - container_rect.position
		# Scale if container is stretched
		var scale_x := float(battle_vp.size.x) / container_rect.size.x if container_rect.size.x > 0 else 1.0
		var scale_y := float(battle_vp.size.y) / container_rect.size.y if container_rect.size.y > 0 else 1.0
		return Vector2(local_pos.x * scale_x, local_pos.y * scale_y)

	return screen_pos


func _find_viewport_container(viewport: Viewport) -> SubViewportContainer:
	"""Find the SubViewportContainer that holds a SubViewport."""
	if viewport is SubViewport:
		var parent := viewport.get_parent()
		if parent is SubViewportContainer:
			return parent
	return null


func _is_mouse_in_battle_viewport() -> bool:
	"""Check if mouse is within the battle viewport bounds."""
	var battle_vp := _get_battle_viewport()
	var main_vp := get_viewport()

	# If same viewport, always valid
	if battle_vp == main_vp:
		return true

	# Check if mouse is within the SubViewportContainer
	var container := _find_viewport_container(battle_vp)
	if container:
		var mouse_pos := main_vp.get_mouse_position()
		return container.get_global_rect().has_point(mouse_pos)

	return true


# === PAUSE TOGGLE (QOL Phase 2) ===

func _toggle_pause() -> void:
	"""Toggle battle pause state."""
	get_tree().paused = not get_tree().paused
	BattleSignals.battle_paused.emit(get_tree().paused)


# === HOVER PREVIEW (QOL Phase 5) ===

func _update_hover_state() -> void:
	"""Update which regiment the mouse is hovering over."""
	if _is_campaign_map_active():
		_set_hovered_regiment(null)
		return

	# Check if mouse is within battle viewport
	if not _is_mouse_in_battle_viewport():
		_set_hovered_regiment(null)
		return

	var mouse_pos: Vector2 = get_viewport().get_mouse_position()
	var regiment: Regiment = _raycast_regiment(mouse_pos)

	# Only trigger hover for units not already selected
	if regiment and regiment in selected_regiments:
		regiment = null

	_set_hovered_regiment(regiment)


func _set_hovered_regiment(regiment: Regiment) -> void:
	"""Set the currently hovered regiment, emitting signals on change."""
	if regiment == _hovered_regiment:
		return

	var old_hover: Regiment = _hovered_regiment
	_hovered_regiment = regiment

	# Emit signals for UI
	if old_hover and is_instance_valid(old_hover):
		BattleSignals.regiment_hover_exited.emit(old_hover)

	if regiment and is_instance_valid(regiment):
		BattleSignals.regiment_hover_entered.emit(regiment)


func get_hovered_regiment() -> Regiment:
	"""Get the currently hovered regiment (if any)."""
	return _hovered_regiment


# === CONTROL GROUP QUERIES (Phase 3) ===

func find_group_for(regiment: Regiment) -> int:
	"""Find which control group (if any) contains this regiment.
	Returns group ID (0-9) or -1 if not in any group."""
	for group_id: int in saved_groups.keys():
		var group_members: Array = saved_groups[group_id]["regiments"]
		if regiment in group_members:
			return group_id
	return -1


func get_regiments_by_group() -> Dictionary:
	"""Return all regiments bucketed by group ID.
	Returns: Dictionary { group_id: Array[Regiment], -1: Array[Regiment] for ungrouped }"""
	var result: Dictionary = {}
	var all_player_regiments: Array = get_tree().get_nodes_in_group("player_regiments")
	var assigned: Array = []

	# Collect grouped regiments (in order 1-9, then 0)
	for group_id in range(1, 10):
		if saved_groups.has(group_id):
			var valid_members: Array = []
			for r in saved_groups[group_id]["regiments"]:
				if is_instance_valid(r) and r.state != Regiment.State.DEAD:
					valid_members.append(r)
					assigned.append(r)
			if not valid_members.is_empty():
				result[group_id] = valid_members

	# Group 0 last
	if saved_groups.has(0):
		var valid_members: Array = []
		for r in saved_groups[0]["regiments"]:
			if is_instance_valid(r) and r.state != Regiment.State.DEAD:
				valid_members.append(r)
				assigned.append(r)
		if not valid_members.is_empty():
			result[0] = valid_members

	# Ungrouped regiments
	var ungrouped: Array = []
	for r in all_player_regiments:
		if is_instance_valid(r) and r not in assigned and r.state != Regiment.State.DEAD:
			ungrouped.append(r)
	if not ungrouped.is_empty():
		result[-1] = ungrouped

	return result


# === GROUP LOCK (Total War-style hold formation / split-fire) ===
# UI entry point: control_group_bar.gd's padlock swatch calls
# _toggle_group_lock(). The two query methods below
# (get_locked_move_targets / get_locked_attack_split) are the ready-to-call
# logic for applying lock behaviour to an order; wiring them into the actual
# order-issuance path is FLAGGED, not done here — see the note above each.

func is_group_locked(id: int) -> bool:
	return saved_groups.has(id) and saved_groups[id].get("locked", false)


func _toggle_group_lock(id: int) -> void:
	"""Flip a group's lock state. Locking captures each member's current XZ
	offset from the group centroid (_capture_lock_offsets); unlocking drops
	those offsets. No-op for an empty/unsaved slot."""
	if not saved_groups.has(id):
		return
	var group: Dictionary = saved_groups[id]
	var locked: bool = not group.get("locked", false)
	group["locked"] = locked
	if locked:
		_capture_lock_offsets(id)
	else:
		group["lock_offsets"] = {}
	BattleSignals.group_lock_changed.emit(id, locked)


func _capture_lock_offsets(id: int) -> void:
	"""Record each living member's XZ offset from the group's centroid at
	this instant. This is the formation shape a locked group holds on its
	next move order (get_locked_move_targets), not re-derived per order."""
	if not saved_groups.has(id):
		return
	var group: Dictionary = saved_groups[id]
	var valid: Array = []
	var centroid: Vector3 = Vector3.ZERO
	for r in group["regiments"]:
		if is_instance_valid(r):
			valid.append(r)
			centroid += r.global_position
	if valid.is_empty():
		group["lock_offsets"] = {}
		return
	centroid /= float(valid.size())
	var offsets: Dictionary = {}
	for r in valid:
		offsets[r] = r.global_position - centroid
	group["lock_offsets"] = offsets


## Locked-group MOVE order targets: re-applies the offsets captured at lock
## time around the new order's midpoint, so the group holds its formation
## shape instead of collapsing onto one point.
##
## NOT WIRED IN: the live move-order path is FormationDragHandler
## (battle_system/systems/formation_drag_handler.gd), which is outside this
## pass's owned files. That file's _issue_simple_move() (ground-move branch,
## ~:605-646) and _apply_formation() (~:649-711) both currently spread
## SelectionManager.selected_regiments with their own grid/line logic
## regardless of group lock. The hook a follow-up needs: before building
## move_group/target_positions, check
## `SelectionManager.find_group_for(selected_regiments[0])` (or compare the
## full selection against a saved group) and, if
## `SelectionManager.is_group_locked(gid)`, call
## `SelectionManager.get_locked_move_targets(gid, order_midpoint)` and use
## its Regiment->Vector3 map as the per-regiment target instead of the
## drag/spread formula.
func get_locked_move_targets(id: int, order_midpoint: Vector3) -> Dictionary:
	var result: Dictionary = {}
	if not saved_groups.has(id):
		return result
	var group: Dictionary = saved_groups[id]
	if not group.get("locked", false):
		return result
	var offsets: Dictionary = group.get("lock_offsets", {})
	for r in group["regiments"]:
		if not is_instance_valid(r):
			continue
		var offset: Vector3 = offsets.get(r, Vector3.ZERO)
		result[r] = order_midpoint + offset
	return result


## Locked-group ATTACK order split: distributes the group's regiments across
## `primary_target` and its nearest same-side neighbours (simple nearest-N,
## no new AI) instead of every regiment piling onto the one enemy that was
## clicked. Returns Regiment -> Regiment (assigned target).
##
## NOT WIRED IN: same foreign-file situation as get_locked_move_targets().
## The hook belongs in FormationDragHandler._issue_simple_move()'s
## `if enemy_target:` branch (~:597-603), which currently does
## `for regiment in SelectionManager.selected_regiments: _issue_attack_order(regiment, enemy_target)`
## — every regiment dogpiles enemy_target. A follow-up should check
## `SelectionManager.is_group_locked(gid)` for the group owning the
## selection and, if locked, call
## `SelectionManager.get_locked_attack_split(gid, enemy_target)` and issue
## each regiment's _issue_attack_order against ITS assigned target from the
## returned map instead of the single enemy_target.
func get_locked_attack_split(id: int, primary_target: Regiment) -> Dictionary:
	var result: Dictionary = {}
	if not saved_groups.has(id) or not is_instance_valid(primary_target):
		return result
	var group: Dictionary = saved_groups[id]
	if not group.get("locked", false):
		return result

	var my_regiments: Array = []
	for r in group["regiments"]:
		if is_instance_valid(r) and r.state != Regiment.State.DEAD:
			my_regiments.append(r)
	if my_regiments.is_empty():
		return result

	# Candidates: the clicked target plus its nearest same-side neighbours,
	# nearest-first, capped at however many of my regiments need a target.
	var same_side_group: String = "player_regiments" if primary_target.is_player_controlled else "enemy_regiments"
	var candidates: Array = [primary_target]
	var others: Array = []
	for r in get_tree().get_nodes_in_group(same_side_group):
		if r == primary_target or not is_instance_valid(r) or r.state == Regiment.State.DEAD:
			continue
		others.append(r)
	others.sort_custom(func(a, b):
		return primary_target.global_position.distance_squared_to(a.global_position) \
			< primary_target.global_position.distance_squared_to(b.global_position)
	)
	var extra_needed: int = mini(my_regiments.size(), others.size() + 1) - 1
	for i in extra_needed:
		candidates.append(others[i])

	# Round-robin my regiments across the candidate targets.
	for i in my_regiments.size():
		result[my_regiments[i]] = candidates[i % candidates.size()]
	return result
