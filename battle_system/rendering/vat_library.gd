class_name VatLibrary
extends RefCounted

## Loads a race's baked bone-matrix VAT (Vertex Animation Texture) per the
## contract in production/GLB_EXPORT_HANDOFF_2026-08-24.md §3-§4 and
## production/war_room/analysis/d1_godot_specialist.md §2.3: raw <race>_vat.bin
## + <race>_vat.json manifest, decoded via Image.create_from_data(FORMAT_RGBAH)
## + ImageTexture — bypasses the .import pipeline entirely (decree §I.3).
##
## TEXEL LAYOUT (cross-check this against tools/blender/units/bake_bone_vat.py):
##   width  = bone_count * 3   (3 texels per bone)
##   height = total baked frame count, every clip's frames concatenated
##   texel (bone*3 + 0, frame) = row 0 of that bone's object-space 3x4 skinning
##                                matrix at that frame: (m00, m01, m02, m03)
##   texel (bone*3 + 1, frame) = row 1: (m10, m11, m12, m13)
##   texel (bone*3 + 2, frame) = row 2: (m20, m21, m22, m23)
##   Row-major; .w of each row is that row's translation component. Bottom
##   matrix row (0,0,0,1) is implicit — the shader reconstructs it.
##   FORMAT IS PER-RACE, not fixed: the baker emits "godot_format" (the literal
##   Godot constant string, "Image.FORMAT_RGBAH" or "Image.FORMAT_RGBAF") and
##   "format" (long name, "RGBAHalf"/"RGBAFloat") on every manifest. Most races
##   bake RGBAHalf (8 bytes/texel); tegnar_cavalry bakes RGBAFloat (16
##   bytes/texel) — assuming RGBAH universally silently corrupts a float32 bin
##   (this was a real, shipped bug: a "2.4mm" bake error that was actually pure
##   half-precision quantization of data that was never half-precision).
##   A clip's manifest "row" is its first FRAME (a Y offset into this texture),
##   not a bone row — do not confuse the two "row" meanings.
##
## Absence of a race's files on disk is a clean "not delivered" state: is_loaded()
## returns false, no push_error, no push_warning. A malformed manifest, an
## unknown/missing format, or a byte-size mismatch against the manifest IS an
## error and is reported loudly.

const VAT_EXPORT_DIR := "res://assets/models/units/export/vat/"
const MAX_SHADER_CLIPS := 64
const LOCOMOTION_CLIP_NAMES: PackedStringArray = ["walk", "march", "run", "charge"]

## make_synthetic() always emits half-float data (it's a decode-math
## exerciser, not a format-support exerciser) — kept separate from the
## per-load `bytes_per_texel` field below so the two can never be confused.
const SYNTHETIC_BYTES_PER_TEXEL := 8

## godot_format string -> Image.Format, and format string -> Image.Format
## (fallback). The only two textures this library understands.
const GODOT_FORMAT_NAMES := {
	"Image.FORMAT_RGBAH": Image.FORMAT_RGBAH,
	"Image.FORMAT_RGBAF": Image.FORMAT_RGBAF,
}
const FORMAT_LONG_NAMES := {
	"RGBAHalf": Image.FORMAT_RGBAH,
	"RGBAFloat": Image.FORMAT_RGBAF,
}
const FORMAT_BYTES_PER_TEXEL := {
	Image.FORMAT_RGBAH: 8,
	Image.FORMAT_RGBAF: 16,
}

var race: String = ""
var texture: ImageTexture = null
var bone_count: int = 0
var width: int = 0
var height: int = 0
var fps: float = 15.0
var image_format: Image.Format = Image.FORMAT_RGBAH  ## the format actually loaded, per-instance
var bytes_per_texel: int = 8                          ## derived from image_format, not trusted from JSON

var _loaded: bool = false
var _clips: Dictionary = {}       # clip name -> {row:int, frames:int, fps:float, loop:bool, stride:float}
var _clip_names: Array = []       # sorted, stable order == the shader clip index

var _verb_cache: Dictionary = {}       # "verb|family" -> String (resolve_verb result)
var _verb_list_cache: Dictionary = {}  # "verb|family" -> Array[String] (clips_for_verb result)


func is_loaded() -> bool:
	return _loaded


## Try to load `<race>_vat.bin`/`.json` from the export dir. Returns false (not
## an error) if either file is simply missing — the race hasn't been baked yet.
func load_race(race_name: String) -> bool:
	race = race_name
	var bin_path: String = VAT_EXPORT_DIR + race_name + "_vat.bin"
	var json_path: String = VAT_EXPORT_DIR + race_name + "_vat.json"
	if not FileAccess.file_exists(bin_path) or not FileAccess.file_exists(json_path):
		return false

	var json_file: FileAccess = FileAccess.open(json_path, FileAccess.READ)
	if json_file == null:
		push_error("VatLibrary: failed to open manifest %s (%s)" % [json_path, error_string(FileAccess.get_open_error())])
		return false
	var json_text: String = json_file.get_as_text()
	json_file.close()

	var parsed: Variant = JSON.parse_string(json_text)
	if typeof(parsed) != TYPE_DICTIONARY:
		push_error("VatLibrary: manifest %s did not parse to a Dictionary" % json_path)
		return false

	var bin_file: FileAccess = FileAccess.open(bin_path, FileAccess.READ)
	if bin_file == null:
		push_error("VatLibrary: failed to open bin %s (%s)" % [bin_path, error_string(FileAccess.get_open_error())])
		return false
	var bin: PackedByteArray = bin_file.get_buffer(bin_file.get_length())
	bin_file.close()

	return load_from_data(bin, parsed as Dictionary)


## Populate this library from raw bytes + manifest dict already in memory —
## the shared path for both real loads and make_synthetic() output.
func load_from_data(bin: PackedByteArray, manifest: Dictionary) -> bool:
	var w: int = int(manifest.get("width", 0))
	var h: int = int(manifest.get("height", 0))
	if w <= 0 or h <= 0:
		push_error("VatLibrary: manifest missing/invalid width or height (%d x %d)" % [w, h])
		return false

	var fmt: Image.Format = _resolve_image_format(manifest)
	if fmt < 0:
		push_error(("VatLibrary: race '%s' manifest has no usable texel format -- " +
			"godot_format=%s format=%s (expected \"Image.FORMAT_RGBAH\"/\"Image.FORMAT_RGBAF\" " +
			"or \"RGBAHalf\"/\"RGBAFloat\")") % [race, str(manifest.get("godot_format", "<missing>")),
			str(manifest.get("format", "<missing>"))])
		return false
	var texel_bytes: int = FORMAT_BYTES_PER_TEXEL[fmt]

	var expected_bytes: int = w * h * texel_bytes
	if bin.size() != expected_bytes:
		push_error("VatLibrary: bin size %d does not match manifest %dx%d @ %d bytes/texel (expected %d bytes)" %
			[bin.size(), w, h, texel_bytes, expected_bytes])
		return false

	var img: Image = Image.create_from_data(w, h, false, fmt, bin)
	if img == null:
		push_error("VatLibrary: Image.create_from_data failed for a %dx%d buffer (format %d)" % [w, h, fmt])
		return false

	texture = ImageTexture.create_from_image(img)
	width = w
	height = h
	image_format = fmt
	bytes_per_texel = texel_bytes
	# Baker's key is "bones" (VAT_REPORT.json / GLB_EXPORT_HANDOFF §3); "bone_count"
	# is kept as a fallback for hand-authored/older manifests, then width/3 as a
	# last resort (only numerically correct because width == bone_count*3 always).
	if manifest.has("bones"):
		bone_count = int(manifest["bones"])
	else:
		bone_count = int(manifest.get("bone_count", w / 3))
	fps = float(manifest.get("fps", 15.0))

	_clips.clear()
	_clip_names.clear()
	_verb_cache.clear()
	_verb_list_cache.clear()
	var raw_clips: Dictionary = manifest.get("clips", {})
	var names: Array = raw_clips.keys()
	names.sort()
	if names.size() > MAX_SHADER_CLIPS:
		push_error(("VatLibrary: race '%s' has %d clips, shader supports %d — the %d overflow " +
			"clip(s) are REFUSED (not loaded, not resolvable, never silently aliased into the last " +
			"slot). Bake fewer clips or raise MAX_SHADER_CLIPS + the shader's clip_row/clip_len array size.") %
			[race, names.size(), MAX_SHADER_CLIPS, names.size() - MAX_SHADER_CLIPS])
		names = names.slice(0, MAX_SHADER_CLIPS)

	for clip_name in names:
		var c: Dictionary = raw_clips[clip_name]
		_clip_names.append(clip_name)
		_clips[clip_name] = {
			"row": int(c.get("row", 0)),
			"frames": int(c.get("frames", 1)),
			"fps": float(c.get("fps", fps)),
			"loop": bool(c.get("loop", false)),
			# Baker's key is "stride_m"; "stride" is kept as a fallback so
			# make_synthetic()'s hand-authored manifests (which use "stride")
			# keep working unchanged.
			"stride": float(c["stride_m"]) if (c.get("stride_m") != null) else float(c.get("stride", 0.0)),
			# Degrees, +CCW around +Z export space, first frame vs rest facing
			# (baker instrumented this because 31/41 human clips yaw the pelvis
			# 34-91 deg off rest at frame 0 — a clip switch visibly SNAPS
			# facing otherwise). 0.0 for a manifest that doesn't carry the
			# field (old bakes, make_synthetic()'s hand-authored data).
			"pelvis_yaw_deg": float(c.get("pelvis_yaw_deg", 0.0)),
		}

	_loaded = true
	return true


## Resolves the manifest's declared texel format. Keys on "godot_format" (the
## literal Godot constant string the baker emits) first; "format" (the long
## human-readable name) is the fallback for a manifest that only carries that
## field. Returns -1 (an invalid Image.Format) when NEITHER field is present
## or the value isn't one of the two textures this library understands —
## never silently assumes RGBAH (see the file header's tegnar_cavalry note).
static func _resolve_image_format(manifest: Dictionary) -> Image.Format:
	var godot_format: String = String(manifest.get("godot_format", ""))
	if GODOT_FORMAT_NAMES.has(godot_format):
		return GODOT_FORMAT_NAMES[godot_format]
	var format_name: String = String(manifest.get("format", ""))
	if FORMAT_LONG_NAMES.has(format_name):
		return FORMAT_LONG_NAMES[format_name]
	return -1 as Image.Format


func has_clip(clip_name: String) -> bool:
	return _clips.has(clip_name)


## Stable index into the shader's clip_row[]/clip_len[] arrays (also what goes
## into INSTANCE_CUSTOM.x). -1 if the clip doesn't exist or the race isn't loaded.
func get_clip_index(clip_name: String) -> int:
	return _clip_names.find(clip_name)


## Weapon-familied naming ruling (Blender window, this wave): manifest clips
## arrive race-prefixed and weapon-familied — UD_sword_walk, OR_shoulder_idle,
## TG_sabre_attack2, UD_sword_death3 (prefixes UD_/LZ_/OR_/GB_/TG_, humans
## keep HE_). A caller only knows the VERB ("walk", "death") and, optionally,
## which weapon FAMILY it wants ("sword"); it never knows the race prefix or
## the exact numbered variant. resolve_verb()/clips_for_verb() are the lookup
## these callers actually need; get_clip_index()/has_clip() stay exact-match
## primitives underneath.
##
## RESOLUTION ORDER (both functions share it):
##   1. Exact match — a clip literally named `verb` (e.g. a bare "walk" clip,
##      or a caller that already resolved a full name) always wins outright,
##      no family involved.
##   2. Otherwise, gather every clip whose name's FINAL underscore-segment
##      equals `verb`, or equals `verb` + exactly one trailing digit (so
##      "death" matches "*_death", "*_death2", "*_death3", ... but not
##      "*_death_front" — the old directional-suffix scheme is retired by
##      this naming ruling). Among those, PREFER the ones containing
##      "_"+family+"_" as a substring when `family` is non-empty and at
##      least one such clip exists; otherwise use the full match set.
##      Ties broken alphabetically (deterministic, no reliance on manifest
##      insertion order).
##   3. Empty (get_clip_index()'s -1 equivalent is "" for resolve_verb, []
##      for clips_for_verb) when nothing matches.
## Resolutions are cached per (verb, family) — this is a lookup callers can
## hit every animation-state change, not something to re-scan per call.

func resolve_verb(verb: String, family: String = "") -> String:
	if verb == "":
		return ""
	var key: String = verb + "|" + family
	if _verb_cache.has(key):
		return _verb_cache[key]
	var resolved: String = ""
	if has_clip(verb):
		resolved = verb
	else:
		var matches: Array[String] = clips_for_verb(verb, family)
		if not matches.is_empty():
			resolved = matches[0]
	_verb_cache[key] = resolved
	return resolved


## All clips matching step 2 of the resolution order above (family-preferred
## if any family match exists, else every verb match), alphabetical. Used for
## death-variant picking — resolve_verb() only ever returns one name.
func clips_for_verb(verb: String, family: String = "") -> Array[String]:
	if verb == "":
		return []
	var key: String = verb + "|" + family
	if _verb_list_cache.has(key):
		return _verb_list_cache[key]

	var all_matches: Array[String] = []
	for clip_name in _clip_names:
		if _matches_verb(String(clip_name), verb):
			all_matches.append(String(clip_name))
	all_matches.sort()

	var result: Array[String] = all_matches
	if family != "" and not all_matches.is_empty():
		var needle: String = "_" + family + "_"
		var family_matches: Array[String] = []
		for clip_name in all_matches:
			if clip_name.find(needle) >= 0:
				family_matches.append(clip_name)
		if not family_matches.is_empty():
			result = family_matches

	_verb_list_cache[key] = result
	return result


## True when clip_name's final "_"-segment is exactly `verb`, or `verb` plus
## one trailing digit (numbered variants: death, death2, death3, ...).
func _matches_verb(clip_name: String, verb: String) -> bool:
	var segments: PackedStringArray = clip_name.split("_")
	if segments.is_empty():
		return false
	var last: String = segments[segments.size() - 1]
	if last == verb:
		return true
	if last.length() == verb.length() + 1 and last.begins_with(verb):
		return last.substr(verb.length(), 1).is_valid_int()
	return false


func get_clip_row(clip_name: String) -> int:
	return int((_clips.get(clip_name, {}) as Dictionary).get("row", 0))


func get_clip_frames(clip_name: String) -> int:
	return int((_clips.get(clip_name, {}) as Dictionary).get("frames", 1))


func get_clip_fps(clip_name: String) -> float:
	return float((_clips.get(clip_name, {}) as Dictionary).get("fps", fps))


func get_clip_loop(clip_name: String) -> bool:
	return bool((_clips.get(clip_name, {}) as Dictionary).get("loop", false))


## Baked stride length in metres for a locomotion clip (anti-foot-slide law,
## GLB_EXPORT_HANDOFF §3). 0.0 for non-locomotion clips or if unset.
func get_clip_stride(clip_name: String) -> float:
	return float((_clips.get(clip_name, {}) as Dictionary).get("stride", 0.0))


## Degrees the pelvis is yawed off rest at this clip's first frame (export
## space, +CCW around +Z). Formation3D counter-rotates by this on every clip
## assignment so a switch doesn't visibly snap the mesh's facing. 0.0 when
## absent — an old bake or make_synthetic()'s data never carried the field,
## and 0.0 is a correct "no counter-rotation needed", not a missing-data lie.
func get_clip_pelvis_yaw(clip_name: String) -> float:
	return float((_clips.get(clip_name, {}) as Dictionary).get("pelvis_yaw_deg", 0.0))


## Segment-based, same rule as resolve_verb()/_matches_verb(): true when
## clip_name's final "_"-segment is one of LOCOMOTION_CLIP_NAMES, or one of
## them plus a single trailing digit. Real manifests are race-prefixed and
## weapon-familied (HE_sword_walk, UD_sword_run2, ...) — an exact-name check
## against the bare verb list never matched those; a bare "walk"/"march"/
## "run"/"charge" clip still passes trivially (its only segment IS the verb).
func is_locomotion_clip(clip_name: String) -> bool:
	for verb in LOCOMOTION_CLIP_NAMES:
		if _matches_verb(clip_name, verb):
			return true
	return false


## Bundles everything a ShaderMaterial needs for this race into one dict —
## Formation3D applies each key via set_shader_parameter(). Kept separate from
## the texture itself (callers set "bone_vat" separately) so this can be reused
## for a material that shares the texture (e.g. corpse pools, §III).
func build_shader_params() -> Dictionary:
	var clip_row_arr: PackedInt32Array = PackedInt32Array()
	var clip_len_arr: PackedInt32Array = PackedInt32Array()
	clip_row_arr.resize(MAX_SHADER_CLIPS)
	clip_len_arr.resize(MAX_SHADER_CLIPS)
	var loop_mask: int = 0
	var locomotion_mask: int = 0

	var count: int = mini(_clip_names.size(), MAX_SHADER_CLIPS)
	for i in range(count):
		var clip_name: String = _clip_names[i]
		var c: Dictionary = _clips[clip_name]
		clip_row_arr[i] = int(c["row"])
		clip_len_arr[i] = int(c["frames"])
		if bool(c["loop"]):
			loop_mask |= (1 << i)
		if is_locomotion_clip(clip_name):
			locomotion_mask |= (1 << i)

	return {
		"bone_vat_width": width,
		"bone_vat_height": height,
		"clip_fps": fps,
		"clip_row": clip_row_arr,
		"clip_len": clip_len_arr,
		"clip_loop_mask": loop_mask,
		"clip_locomotion_mask": locomotion_mask,
	}


## In-memory bin+manifest for exercising the full VAT pipeline before any race
## is baked — not just the decode math, but clip lookup, loop/locomotion masks
## and the corpse hand-off, since the vertical slice's phase timeline plays
## "idle", "walk", "attack" and a death clip. `frames` is PER CLIP; five clips
## are laid out back to back in one texture, height = 5 * frames. Identity
## matrices everywhere except a sine bob (Y translation) on one bone, so a
## skinned mesh visibly animates under the real shader path. idle/walk loop;
## attack/death do not (death's clamp IS the pose, exactly like a real
## corpse). walk carries a non-zero stride so Formation3D's anti-foot-slide
## rate scaling has something to divide by.
##
## Names deliberately exercise resolve_verb()'s naming ruling: HE_sword_idle,
## HE_sword_walk, HE_sword_attack, HE_sword_death, HE_sword_death2 are
## race-prefixed and weapon-familied like a real manifest — resolving verbs
## "idle"/"walk"/"attack"/"death" against them proves suffix-segment
## resolution and the family preference; the two death clips prove
## clips_for_verb() returns numbered variants, not just one. The bare "walk"
## clip proves step 1 (exact match) wins over the suffix-segment scan even
## though HE_sword_walk would also match.
static func make_synthetic(bones: int, frames: int) -> Dictionary:
	var bone_n: int = maxi(bones, 1)
	var frame_n: int = maxi(frames, 1)
	var width: int = bone_n * 3
	var clip_names: PackedStringArray = [
		"HE_sword_idle", "HE_sword_walk", "HE_sword_attack", "HE_sword_death", "HE_sword_death2", "walk",
	]
	var height: int = frame_n * clip_names.size()
	var bob_bone: int = 0 if bone_n < 2 else 1

	var bin: PackedByteArray = PackedByteArray()
	bin.resize(width * height * SYNTHETIC_BYTES_PER_TEXEL)

	for clip_slot in range(clip_names.size()):
		for local_f in range(frame_n):
			var f: int = clip_slot * frame_n + local_f
			var bob: float = sin(float(local_f) / float(frame_n) * TAU) * 0.15
			for b in range(bone_n):
				var ty: float = bob if b == bob_bone else 0.0
				var row0: Vector4 = Vector4(1.0, 0.0, 0.0, 0.0)
				var row1: Vector4 = Vector4(0.0, 1.0, 0.0, ty)
				var row2: Vector4 = Vector4(0.0, 0.0, 1.0, 0.0)
				var base_texel: int = f * width + b * 3
				_write_texel(bin, base_texel + 0, row0)
				_write_texel(bin, base_texel + 1, row1)
				_write_texel(bin, base_texel + 2, row2)

	# Rows line up with clip_names' index order 1:1 (the write loop above uses
	# the same clip_slot * frame_n formula) — indices: 0 HE_sword_idle,
	# 1 HE_sword_walk, 2 HE_sword_attack, 3 HE_sword_death, 4 HE_sword_death2,
	# 5 walk (bare, exact-match probe).
	var manifest: Dictionary = {
		"bone_count": bone_n,
		"width": width,
		"height": height,
		"fps": 15.0,
		"format": "RGBAHalf",
		"godot_format": "Image.FORMAT_RGBAH",
		"bytes_per_texel": SYNTHETIC_BYTES_PER_TEXEL,
		"clips": {
			"HE_sword_idle": {"row": 0 * frame_n, "frames": frame_n, "fps": 15.0, "loop": true, "stride": 0.0},
			"HE_sword_walk": {"row": 1 * frame_n, "frames": frame_n, "fps": 15.0, "loop": true, "stride": 1.4},
			"HE_sword_attack": {"row": 2 * frame_n, "frames": frame_n, "fps": 15.0, "loop": false, "stride": 0.0},
			"HE_sword_death": {"row": 3 * frame_n, "frames": frame_n, "fps": 15.0, "loop": false, "stride": 0.0},
			"HE_sword_death2": {"row": 4 * frame_n, "frames": frame_n, "fps": 15.0, "loop": false, "stride": 0.0},
			"walk": {"row": 5 * frame_n, "frames": frame_n, "fps": 15.0, "loop": true, "stride": 1.4},
		},
	}
	return {"bin": bin, "manifest": manifest}


static func _write_texel(bin: PackedByteArray, texel_index: int, r: Vector4) -> void:
	var byte_offset: int = texel_index * SYNTHETIC_BYTES_PER_TEXEL
	bin.encode_half(byte_offset + 0, r.x)
	bin.encode_half(byte_offset + 2, r.y)
	bin.encode_half(byte_offset + 4, r.z)
	bin.encode_half(byte_offset + 6, r.w)
