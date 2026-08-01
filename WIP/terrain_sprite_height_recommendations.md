# Terrain & Sprite Height: SotHR vs BP RTS

## How Shadow of the Horned Rat "Cheated"

SotHR (1995) had significant technical limitations that actually **simplified** the terrain problem:

### 1. Fixed Isometric Camera
- **No rotation** - Camera was locked at a fixed angle (~45° isometric)
- **No zoom** - Fixed distance from the action
- **Benefit:** Positioning errors are less noticeable from one angle

### 2. Pre-Rendered Terrain
- Terrain wasn't true 3D - it was **pre-rendered 2D images** with height data
- The "3D" effect came from layering sprites at different Y positions
- **Benefit:** No complex terrain mesh, just a heightmap lookup table

### 3. Simple Height Model
```
Sprite Y Position = Terrain Height + Sprite Half-Height
```
- No smoothing needed because camera angle hid jitter
- Sprites didn't need to follow terrain normals (no tilting)

### 4. Limited Terrain Variation
- Mostly flat battlefields with gentle hills
- Terrain changes were gradual (no cliffs, minimal slopes)
- **Benefit:** Height changes were small, so snapping wasn't jarring

### 5. Low Frame Rate / Resolution
- 320x200 or 640x480 resolution
- ~15-20 FPS typical
- **Benefit:** Small positioning errors weren't visible at low fidelity

---

## What BP RTS Currently Does (The Problem)

### RegimentLeader Height Snap
```gdscript
# regiment_leader.gd:288-293
func _apply_terrain_height():
    var terrain := _get_terrain()
    if terrain:
        var terrain_height = terrain.get_height_at(global_position)
        global_position.y = terrain_height  # DIRECT SNAP - no smoothing!
```

### SpriteFormation Height Snap
```gdscript
# sprite_formation.gd:1332-1333
if absf(_soldier_positions[i].y - local_y) > 0.01:
    _soldier_positions[i].y = local_y  # DIRECT SNAP - no smoothing!
```

### Problems This Causes
1. **Jittering** - Units visibly "pop" when crossing terrain height changes
2. **Unnatural movement** - Looks robotic, not fluid
3. **Visible at any camera angle** - BP RTS has free camera rotation/zoom
4. **Formation breaks** - Soldiers at different heights look disconnected

---

## Recommended Fixes

### Fix 1: Smooth Height Interpolation for RegimentLeader

```gdscript
# Add to regiment_leader.gd

# Height smoothing
var _target_height: float = 0.0
var _current_height: float = 0.0
const HEIGHT_LERP_SPEED: float = 12.0  # Higher = snappier, lower = smoother
const HEIGHT_SNAP_THRESHOLD: float = 3.0  # Instant snap if difference > this

func _apply_terrain_height():
    var terrain := _get_terrain()
    if not terrain:
        return

    var terrain_height: float = terrain.get_height_at(global_position)
    _target_height = terrain_height

    # Snap instantly if very far off (teleport, spawn, large jump)
    if absf(_current_height - _target_height) > HEIGHT_SNAP_THRESHOLD:
        _current_height = _target_height
    else:
        # Smooth lerp toward target height
        var delta: float = get_process_delta_time()
        _current_height = lerpf(_current_height, _target_height, HEIGHT_LERP_SPEED * delta)

    global_position.y = _current_height
```

### Fix 2: Velocity-Aware Height Smoothing

Faster movement should have quicker height adjustment:

```gdscript
func _apply_terrain_height():
    var terrain := _get_terrain()
    if not terrain:
        return

    var terrain_height: float = terrain.get_height_at(global_position)
    _target_height = terrain_height

    var delta: float = get_process_delta_time()

    # Faster movement = faster height adjustment
    var speed: float = current_velocity.length()
    var speed_factor: float = clampf(speed / 5.0, 0.5, 2.0)  # 0.5x to 2x based on speed

    var lerp_speed: float = HEIGHT_LERP_SPEED * speed_factor

    # Snap if too far
    if absf(_current_height - _target_height) > HEIGHT_SNAP_THRESHOLD:
        _current_height = _target_height
    else:
        _current_height = lerpf(_current_height, _target_height, lerp_speed * delta)

    global_position.y = _current_height
```

### Fix 3: Smooth Per-Soldier Heights in SpriteFormation

```gdscript
# Add to sprite_formation.gd

# Per-soldier height tracking
var _soldier_target_heights: PackedFloat32Array
var _soldier_current_heights: PackedFloat32Array
const SOLDIER_HEIGHT_LERP: float = 15.0

func _ready():
    # ... existing code ...
    _soldier_target_heights.resize(max_soldiers)
    _soldier_current_heights.resize(max_soldiers)
    _soldier_target_heights.fill(0.0)
    _soldier_current_heights.fill(0.0)


func _update_soldier_terrain_positions():
    var terrain := TerrainHelperScript.get_terrain(get_tree())
    if not terrain:
        return

    var delta: float = get_process_delta_time()

    for i in max_soldiers:
        if _soldier_alive[i] > 0.5 and _soldier_dead[i] < 0.5:
            var world_pos: Vector3 = global_position + _soldier_positions[i]
            var terrain_height: float = terrain.get_height_at(world_pos)
            var target_y: float = terrain_height - global_position.y + sprite_scale.y * 0.5 + height_offset

            _soldier_target_heights[i] = target_y

            # Smooth interpolation
            _soldier_current_heights[i] = lerpf(
                _soldier_current_heights[i],
                _soldier_target_heights[i],
                SOLDIER_HEIGHT_LERP * delta
            )

            _soldier_positions[i].y = _soldier_current_heights[i]

            var xform := Transform3D()
            xform.origin = _soldier_positions[i]
            _multimesh.set_instance_transform(i, xform)
```

### Fix 4: Height Caching (Performance Optimization)

Don't query terrain every frame for every soldier:

```gdscript
# In sprite_formation.gd

const TERRAIN_CACHE_INTERVAL: float = 0.1  # Update terrain heights 10x/sec
var _terrain_cache_timer: float = 0.0
var _cached_terrain_heights: PackedFloat32Array

func _process(delta: float):
    # ... existing code ...

    # Update terrain heights at reduced rate
    _terrain_cache_timer += delta
    if _terrain_cache_timer >= TERRAIN_CACHE_INTERVAL:
        _terrain_cache_timer = 0.0
        _update_cached_terrain_heights()

    # Smooth interpolation runs every frame
    _interpolate_soldier_heights(delta)


func _update_cached_terrain_heights():
    var terrain := TerrainHelperScript.get_terrain(get_tree())
    if not terrain:
        return

    for i in max_soldiers:
        if _soldier_alive[i] > 0.5:
            var world_pos: Vector3 = global_position + _soldier_positions[i]
            _cached_terrain_heights[i] = terrain.get_height_at(world_pos)


func _interpolate_soldier_heights(delta: float):
    for i in max_soldiers:
        if _soldier_alive[i] > 0.5 and _soldier_dead[i] < 0.5:
            var target_y: float = _cached_terrain_heights[i] - global_position.y + sprite_scale.y * 0.5 + height_offset
            _soldier_current_heights[i] = lerpf(
                _soldier_current_heights[i],
                target_y,
                SOLDIER_HEIGHT_LERP * delta
            )
            # Update multimesh...
```

---

## Optional Enhancement: Formation Tilt on Slopes

Make formations visually "lean into" slopes:

```gdscript
# In regiment.gd or sprite_formation.gd

func _calculate_formation_tilt() -> Basis:
    var terrain := TerrainHelperScript.get_terrain(get_tree())
    if not terrain:
        return Basis.IDENTITY

    # Sample terrain at formation corners
    var pos: Vector3 = global_position
    var sample_dist: float = 3.0

    var h_forward: float = terrain.get_height_at(pos + facing * sample_dist)
    var h_back: float = terrain.get_height_at(pos - facing * sample_dist)
    var h_left: float = terrain.get_height_at(pos - facing.cross(Vector3.UP) * sample_dist)
    var h_right: float = terrain.get_height_at(pos + facing.cross(Vector3.UP) * sample_dist)

    # Calculate slope angles
    var pitch: float = atan2(h_forward - h_back, sample_dist * 2.0)
    var roll: float = atan2(h_right - h_left, sample_dist * 2.0)

    # Clamp to reasonable angles (max ~15 degrees)
    pitch = clampf(pitch, -0.26, 0.26)
    roll = clampf(roll, -0.26, 0.26)

    # Create tilted basis
    return Basis.from_euler(Vector3(pitch, 0, roll))
```

---

## Camera Considerations

SotHR's fixed camera hid many issues. With BP RTS's free camera:

### Problem: Low angles expose height errors
When camera is close to ground level, height snapping is very visible.

### Solutions:
1. **More aggressive smoothing** at low camera angles
2. **Minimum camera angle** (don't allow looking straight across terrain)
3. **Distance-based LOD** - Less precise positioning for distant units

```gdscript
# In battle_camera.gd or wherever camera is managed

func get_height_smoothing_factor() -> float:
    # More smoothing when camera is low
    var pitch: float = rotation.x  # 0 = looking down, -PI/2 = looking horizontal
    var horizontal_factor: float = absf(pitch) / (PI / 2)  # 0 = horizontal, 1 = top-down

    # Low angle = more smoothing (higher lerp multiplier)
    return lerpf(2.0, 1.0, horizontal_factor)
```

---

## Summary: Minimum Changes for Seamless Travel

### Must Have (Priority 1)
1. **RegimentLeader smooth height lerp** - Replace direct snap with `lerpf()`
2. **SpriteFormation smooth height lerp** - Same treatment for per-soldier heights

### Should Have (Priority 2)
3. **Velocity-aware smoothing** - Faster = snappier response
4. **Height snap threshold** - Instant snap for large differences (>3 units)

### Nice to Have (Priority 3)
5. **Height caching** - Query terrain 10x/sec, interpolate every frame
6. **Formation tilt** - Cosmetic, formations lean into slopes

### Estimated Changes
| File | Changes |
|------|---------|
| `regiment_leader.gd` | Add `_target_height`, `_current_height`, modify `_apply_terrain_height()` |
| `sprite_formation.gd` | Add height arrays, split terrain query from interpolation |

---

*The key insight: SotHR's fixed camera and low fidelity hid the problem. BP RTS with free camera and high resolution needs explicit smoothing.*
