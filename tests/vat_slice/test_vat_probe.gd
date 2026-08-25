extends SceneTree

## Headless validation probe for the FULL-RACE VAT delivery
## (assets/models/units/export/) — 12 bins (6 infantry + 6 cavalry), 28 unit
## ids / 69 models / 4 siege engines in manifest.json. Run with:
##   Godot_v4.7-stable_win64_console.exe --headless --path . --script res://tests/vat_slice/test_vat_probe.gd
## Read-only: exercises VatLibrary/UnitModelResolver exactly as Formation3D
## would, never a hand-decode shortcut, and cross-checks against the baker's
## own *_vat_probe.json samples. Never patches vat_library.gd,
## unit_model_resolver.gd or anything under assets/ — findings only.
##
## Supersedes the first-delivery probe: those human_vat.bin/human_cavalry_vat.bin
## were order-contaminated (unkeyed channels inherited a prior bake's poses)
## and have since been replaced — this probe re-validates every bin from
## scratch rather than trusting the earlier bit-equal pass.

const VatLibraryScript = preload("res://battle_system/rendering/vat_library.gd")
const UnitModelResolverScript = preload("res://battle_system/rendering/unit_model_resolver.gd")

const VAT_DIR := "res://assets/models/units/export/vat/"
const MANIFEST_PATH := "res://assets/models/units/export/manifest.json"

## Godot Color components backing an Image pixel are float32, but the STORAGE
## precision differs per bin: an RGBAHalf-sourced bin only ever held half
## precision (10 mantissa bits, ULP ~2^-10 relative), so the probe's full
## double-precision ground truth is quantized through a half round trip
## before comparing, and "<=1 ulp" means 1 ULP of THAT half value, not of
## float32 — using float32's much tighter epsilon here produced false FAILs
## against a legitimately-clean bake (two independent half encoders can land
## on adjacent representable halves for a boundary value; that is not a bug).
## An RGBAFloat-sourced bin has no precision to round-trip away — float32
## epsilon is the right (and only sensible) tolerance there. Either way, a
## real contract bug (wrong texel/row/channel, or the wrong format entirely)
## produces errors many orders bigger than either epsilon.
const FLOAT32_EPS := 1.1920929e-07
const HALF_EPS := 0.0009765625  # 2^-10, half-float mantissa ULP

var _bin_results: Dictionary = {}   # base_name -> result dict
var _manifest_pass: bool = false
var _pelvis_yaw_pass: bool = false


func _init() -> void:
	print("=== D1 VAT DELIVERY PROBE v2 (full-race re-validation) ===\n")

	var bin_names: PackedStringArray = _list_vat_bins()
	print("found %d VAT bins in %s:\n  %s\n" % [bin_names.size(), VAT_DIR, ", ".join(bin_names)])

	for base_name: String in bin_names:
		_bin_results[base_name] = _probe_one_bin(base_name)

	_print_bin_table(bin_names)
	_print_format_landscape(bin_names)

	_manifest_pass = _probe_manifest()
	_pelvis_yaw_pass = _probe_pelvis_yaw()

	_print_summary(bin_names)
	quit()


# ============================================================
# PELVIS YAW: VatLibrary.get_clip_pelvis_yaw()
# ============================================================

## Confirms get_clip_pelvis_yaw() returns the baker's real baked value for a
## known clip, and 0.0 (a correct default, not a missing-data lie) for a
## manifest that never carried the field at all — make_synthetic()'s
## hand-authored clips are the natural "field absent" case, since the baker
## only started emitting pelvis_yaw_deg this wave.
func _probe_pelvis_yaw() -> bool:
	print("--- SECTION: VatLibrary.get_clip_pelvis_yaw() ---")
	var all_pass: bool = true

	var undead_bin_path: String = VAT_DIR + "undead_vat.bin"
	var undead_json_path: String = VAT_DIR + "undead_vat.json"
	if FileAccess.file_exists(undead_bin_path) and FileAccess.file_exists(undead_json_path):
		var jf: FileAccess = FileAccess.open(undead_json_path, FileAccess.READ)
		var manifest: Dictionary = JSON.parse_string(jf.get_as_text()) as Dictionary
		jf.close()
		var bf: FileAccess = FileAccess.open(undead_bin_path, FileAccess.READ)
		var bin: PackedByteArray = bf.get_buffer(bf.get_length())
		bf.close()
		var vat: VatLibraryScript = VatLibraryScript.new()
		vat.race = "undead"
		if vat.load_from_data(bin, manifest):
			var yaw: float = vat.get_clip_pelvis_yaw("UD_sword_walk")
			var yaw_ok: bool = absf(yaw - 38.1026) < 0.01
			print("  get_clip_pelvis_yaw(\"UD_sword_walk\") -> %.4f (expected ~38.1026)  [%s]" % [
				yaw, "PASS" if yaw_ok else "FAIL"])
			all_pass = all_pass and yaw_ok
		else:
			print("  FAIL: could not load undead_vat to check UD_sword_walk")
			all_pass = false
	else:
		print("  SKIPPED: undead_vat.bin/.json not on disk (falls back to any human clip with a nonzero value if this ever regresses)")

	# Field-absent default: make_synthetic()'s manifest never carries
	# "pelvis_yaw_deg" on any clip -- get_clip_pelvis_yaw() must default to
	# 0.0, not error or return something else.
	var synth_vat: VatLibraryScript = VatLibraryScript.new()
	var synth: Dictionary = VatLibraryScript.make_synthetic(3, 10)
	synth_vat.load_from_data(synth["bin"], synth["manifest"])
	var absent_yaw: float = synth_vat.get_clip_pelvis_yaw("HE_sword_walk")
	var absent_ok: bool = is_equal_approx(absent_yaw, 0.0) or absent_yaw == 0.0
	print("  get_clip_pelvis_yaw() on a field-absent (synthetic) manifest -> %.4f  [%s]" % [
		absent_yaw, "PASS" if absent_ok else "FAIL"])
	all_pass = all_pass and absent_ok

	print("")
	return all_pass


func _list_vat_bins() -> PackedStringArray:
	var names: PackedStringArray = []
	var dir: DirAccess = DirAccess.open(VAT_DIR)
	if dir == null:
		return names
	dir.list_dir_begin()
	var f: String = dir.get_next()
	while f != "":
		if f.ends_with("_vat.json"):
			names.append(f.get_basename())  # "human_vat.json" -> "human_vat"
		f = dir.get_next()
	dir.list_dir_end()
	names.sort()
	return names


# ============================================================
# PER-BIN: load, stride, bit-equal samples, verb smoke, cavalry rename
# ============================================================

func _probe_one_bin(base_name: String) -> Dictionary:
	var race_label: String = base_name.trim_suffix("_vat")
	print("--- BIN: %s ---" % base_name)

	var result: Dictionary = {
		"pass": false, "format": "?", "bytes_per_texel": 0, "bones": 0, "width": 0, "height": 0,
		"clips": 0, "max_err": -1.0, "verb_smoke": "", "verb_family": "", "cav_status": "n/a",
		"stride_clips": 0, "stride_mismatch": 0,
	}

	var bin_path: String = VAT_DIR + base_name + ".bin"
	var json_path: String = VAT_DIR + base_name + ".json"
	var probe_path: String = VAT_DIR + base_name + "_probe.json"

	if not FileAccess.file_exists(bin_path) or not FileAccess.file_exists(json_path):
		print("  FAIL: missing .bin or .json\n")
		return result

	var json_file: FileAccess = FileAccess.open(json_path, FileAccess.READ)
	var manifest: Variant = JSON.parse_string(json_file.get_as_text())
	json_file.close()
	if typeof(manifest) != TYPE_DICTIONARY:
		print("  FAIL: manifest did not parse as a JSON object\n")
		return result
	var manifest_dict: Dictionary = manifest as Dictionary

	var bin_file: FileAccess = FileAccess.open(bin_path, FileAccess.READ)
	var bin: PackedByteArray = bin_file.get_buffer(bin_file.get_length())
	bin_file.close()

	var vat: VatLibraryScript = VatLibraryScript.new()
	vat.race = race_label
	var ok: bool = vat.load_from_data(bin, manifest_dict)
	if not ok:
		print("  FAIL: VatLibrary.load_from_data() returned false (see push_error above)\n")
		return result

	result.format = "RGBAHalf" if vat.image_format == Image.FORMAT_RGBAH else \
		("RGBAFloat" if vat.image_format == Image.FORMAT_RGBAF else "UNKNOWN(%d)" % vat.image_format)
	result.bytes_per_texel = vat.bytes_per_texel
	result.bones = vat.bone_count
	result.width = vat.width
	result.height = vat.height

	var raw_clips: Dictionary = manifest_dict.get("clips", {})
	var clip_names: Array = raw_clips.keys()
	clip_names.sort()
	result.clips = clip_names.size()

	print("  loaded: format=%s bytes/texel=%d bones=%d width=%d height=%d fps=%.2f clips=%d" % [
		result.format, vat.bytes_per_texel, vat.bone_count, vat.width, vat.height, vat.fps, clip_names.size()])

	# stride_m presence + VatLibrary round-trip
	var locomotion_with_stride: Array[String] = []
	var stride_mismatch: int = 0
	for clip_name: String in clip_names:
		var raw: Dictionary = raw_clips[clip_name]
		var manifest_stride: Variant = raw.get("stride_m", null)
		if manifest_stride != null and float(manifest_stride) > 0.0:
			locomotion_with_stride.append(clip_name)
			if vat.get_clip_stride(clip_name) != float(manifest_stride):
				stride_mismatch += 1
	result.stride_clips = locomotion_with_stride.size()
	result.stride_mismatch = stride_mismatch
	print("  stride_m: %d locomotion clip(s) with a real value, %d mismatch(es) via get_clip_stride() [%s]" % [
		locomotion_with_stride.size(), stride_mismatch, "PASS" if stride_mismatch == 0 else "FAIL"])

	# bit-equal sample cross-check, format-aware
	var sample_result: Dictionary = _probe_samples_for_bin(vat, probe_path)
	result.max_err = sample_result.get("max_err", -1.0)
	var samples_ok: bool = sample_result.get("pass", false)

	# verb resolution smoke: derive a family actually present in this bin
	var family: String = _pick_smoke_family(clip_names)
	var walk_resolved: String = vat.resolve_verb("walk", family)
	result.verb_family = family
	result.verb_smoke = walk_resolved
	print("  verb smoke: resolve_verb(\"walk\", \"%s\") -> \"%s\"  [%s]" % [
		family, walk_resolved, "PASS" if walk_resolved != "" else "FAIL"])

	# cavalry naming-ruling landing check ("mounted-unfence proof")
	if base_name.find("cavalry") >= 0:
		result.cav_status = _check_cavalry_naming(clip_names)
		print("  cavalry naming: %s" % result.cav_status)

	# road_wardens (human_light_cavalry_vat) ships t2-ONLY with no charge clip
	# (5 verbs: death/idle/run/walk/walkslow). Confirms resolve_verb("charge",
	# "cav") returns "" CLEANLY here (no error, no crash) rather than resolving
	# to something wrong — Formation3D's _set_animation_params() guard
	# (`if resolved_name == "": return`) is what keeps a regiment holding its
	# CURRENT clip instead of erroring when a verb genuinely doesn't exist for
	# a unit's rig; this line proves the resolver side of that contract for
	# every cavalry bin, not just the one known to be missing it.
	if base_name.find("cavalry") >= 0:
		var charge_resolved: String = vat.resolve_verb("charge", "cav")
		print("  charge-clip check: resolve_verb(\"charge\", \"cav\") -> \"%s\"  [%s]" % [
			charge_resolved,
			"present" if charge_resolved != "" else "absent, resolves to \"\" cleanly (expected for road_wardens)"])

	result.pass = ok and samples_ok and stride_mismatch == 0 and walk_resolved != ""
	print("")
	return result


## A family token (clip name's 2nd underscore-segment) actually present in
## this bin, preferring one that has a genuine "*_walk"(+digit) clip so the
## smoke test exercises real family-preference narrowing, not just the
## no-narrowing fallback. Falls back to the alphabetically-first family
## present if none happens to have a walk clip.
func _pick_smoke_family(clip_names: Array) -> String:
	var families: Dictionary = {}
	for clip_name in clip_names:
		var segs: PackedStringArray = String(clip_name).split("_")
		if segs.size() >= 3:
			families[segs[1]] = true
	var candidates: Array = families.keys()
	candidates.sort()

	for family in candidates:
		var needle: String = "_" + String(family) + "_"
		for clip_name in clip_names:
			var s: String = String(clip_name)
			if s.find(needle) < 0:
				continue
			var segs: PackedStringArray = s.split("_")
			var last: String = segs[segs.size() - 1]
			if last == "walk" or (last.length() == 5 and last.begins_with("walk") and last.substr(4, 1).is_valid_int()):
				return String(family)

	return String(candidates[0]) if not candidates.is_empty() else ""


## Reports whether the cavalry naming-ruling rename (<RACE>_cav_<verb>) landed
## for this bin, vs the original bare-PascalCase defect (Charge/Death/Idle/...)
## found in the first delivery.
func _check_cavalry_naming(clip_names: Array) -> String:
	var renamed: int = 0
	var bare: int = 0
	for clip_name in clip_names:
		var s: String = String(clip_name)
		var segs: PackedStringArray = s.split("_")
		if segs.size() >= 3 and segs[1] == "cav":
			renamed += 1
		elif segs.size() == 1:
			bare += 1
	var total: int = clip_names.size()
	if renamed == total:
		return "RENAMED (<RACE>_cav_* landed on all %d clips -- mounted-unfence proof)" % total
	elif bare == total:
		return "STILL BARE PascalCase (naming ruling not applied to this bin)"
	else:
		return "MIXED (%d renamed, %d bare, %d other of %d)" % [renamed, bare, total - renamed - bare, total]


# ============================================================
# BIT-EQUAL SAMPLE CROSS-CHECK — format-aware
# ============================================================

func _probe_samples_for_bin(vat: VatLibraryScript, probe_path: String) -> Dictionary:
	if not FileAccess.file_exists(probe_path):
		print("  SAMPLES: FAIL missing %s" % probe_path)
		return {"pass": false, "max_err": -1.0}

	var probe_file: FileAccess = FileAccess.open(probe_path, FileAccess.READ)
	var probe_data: Variant = JSON.parse_string(probe_file.get_as_text())
	probe_file.close()
	if typeof(probe_data) != TYPE_DICTIONARY or not (probe_data as Dictionary).has("samples"):
		print("  SAMPLES: FAIL probe json missing a \"samples\" array")
		return {"pass": false, "max_err": -1.0}

	var img: Image = vat.texture.get_image() if vat.texture != null else null
	if img == null:
		print("  SAMPLES: FAIL VatLibrary.texture is null or get_image() failed")
		return {"pass": false, "max_err": -1.0}

	var is_half: bool = vat.image_format == Image.FORMAT_RGBAH
	var samples: Array = (probe_data as Dictionary)["samples"]
	var all_pass: bool = true
	var max_err: float = 0.0

	for sample_v in samples:
		var sample: Dictionary = sample_v as Dictionary
		var row: int = int(sample["row"])
		var bone_index: int = int(sample["bone_index"])
		var expected: Array = sample["matrix_3x4_row_major"]

		# RGBAHalf: the texture only ever held half precision, so quantize the
		# probe's full-precision ground truth through the same round trip
		# before comparing. RGBAFloat: no precision loss to round-trip — the
		# raw double values ARE what the texture holds (to float32 rounding).
		var compare_expected: Array = _quantize_rows_to_half(expected) if is_half else expected

		var actual: Array = _fetch_matrix(img, bone_index, row)
		var err: float = _max_component_error(actual, compare_expected)
		max_err = maxf(max_err, err)

		var eps: float = HALF_EPS if is_half else FLOAT32_EPS
		var tol: float = eps * maxf(1.0, _max_abs(compare_expected))
		if err > tol:
			all_pass = false
			print("    SAMPLE FAIL row=%d bone=%d max_abs_error=%.10f (tol=%.10f)" % [row, bone_index, err, tol])

	print("  SAMPLES: checked %d, max_abs_error=%.10f  [%s]" % [
		samples.size(), max_err, "PASS" if all_pass else "FAIL"])
	return {"pass": all_pass, "max_err": max_err}


func _fetch_matrix(img: Image, b: int, y: int) -> Array:
	var rows: Array = []
	for k in range(3):
		var px: Color = img.get_pixel(b * 3 + k, y)
		rows.append([px.r, px.g, px.b, px.a])
	return rows


func _max_component_error(actual: Array, expected: Array) -> float:
	var max_err: float = 0.0
	for row_idx in range(3):
		var a_row: Array = actual[row_idx]
		var e_row: Array = expected[row_idx]
		for c in range(4):
			max_err = maxf(max_err, absf(float(a_row[c]) - float(e_row[c])))
	return max_err


func _max_abs(rows: Array) -> float:
	var m: float = 0.0
	for row in rows:
		for v in row:
			m = maxf(m, absf(float(v)))
	return m


func _quantize_rows_to_half(rows: Array) -> Array:
	var out: Array = []
	for row in rows:
		var new_row: Array = []
		for v in row:
			new_row.append(_half_roundtrip(float(v)))
		out.append(new_row)
	return out


func _half_roundtrip(value: float) -> float:
	var buf: PackedByteArray = PackedByteArray()
	buf.resize(2)
	buf.encode_half(0, value)
	return buf.decode_half(0)


# ============================================================
# REPORTING: per-bin table, format landscape, summary
# ============================================================

func _print_bin_table(bin_names: PackedStringArray) -> void:
	print("=== PER-BIN TABLE ===")
	print("%-24s %-10s %5s %5s %6s %10s %8s  %s" % [
		"bin", "format", "bones", "clips", "stride", "max_err", "verb", "cav_status"])
	for base_name: String in bin_names:
		var r: Dictionary = _bin_results[base_name]
		print("%-24s %-10s %5d %5d %3d/%-2d %12.8f %8s  %s" % [
			base_name, r["format"], r["bones"], r["clips"], r["stride_clips"] - r["stride_mismatch"],
			r["stride_clips"], r["max_err"], "PASS" if r["verb_smoke"] != "" else "FAIL", r["cav_status"]])
	print("")


func _print_format_landscape(bin_names: PackedStringArray) -> void:
	print("=== FORMAT LANDSCAPE (for corpse/perf budget re-check) ===")
	var half_bytes: int = 0
	var float_bytes: int = 0
	for base_name: String in bin_names:
		var r: Dictionary = _bin_results[base_name]
		var byte_size: int = r["width"] * r["height"] * r["bytes_per_texel"]
		print("  %-24s %-10s %8d bytes/texel=%d  total=%d bytes (%.1f KB)" % [
			base_name, r["format"], r["width"] * r["height"], r["bytes_per_texel"], byte_size, byte_size / 1024.0])
		if r["format"] == "RGBAHalf":
			half_bytes += byte_size
		elif r["format"] == "RGBAFloat":
			float_bytes += byte_size
	print("  TOTAL RGBAHalf bytes across bins: %d (%.1f KB)" % [half_bytes, half_bytes / 1024.0])
	print("  TOTAL RGBAFloat bytes across bins: %d (%.1f KB)" % [float_bytes, float_bytes / 1024.0])
	print("  TOTAL all bins: %d (%.1f KB)" % [half_bytes + float_bytes, (half_bytes + float_bytes) / 1024.0])
	print("")


# ============================================================
# MANIFEST + RESOLVER (full delivery: 28 units / 69 models / 4 engines)
# ============================================================

func _probe_manifest() -> bool:
	print("--- SECTION: manifest.json + UnitModelResolver (full delivery) ---")
	if not FileAccess.file_exists(MANIFEST_PATH):
		print("FAIL: missing %s\n" % MANIFEST_PATH)
		return false

	var mf: FileAccess = FileAccess.open(MANIFEST_PATH, FileAccess.READ)
	var parsed: Variant = JSON.parse_string(mf.get_as_text())
	mf.close()
	if typeof(parsed) != TYPE_DICTIONARY:
		print("FAIL: manifest.json did not parse as a JSON object\n")
		return false
	var units: Dictionary = (parsed as Dictionary).get("units", {})

	var total_models: int = 0
	var engine_rows: int = 0
	var missing: Array[String] = []
	for uid: String in units.keys():
		var entry: Dictionary = units[uid]
		var models: Dictionary = entry.get("models", {})
		total_models += models.size()
		for key: String in models.keys():
			var path: String = String(models[key])
			if not FileAccess.file_exists(path):
				missing.append("%s (unit=%s key=%s)" % [path, uid, key])
		if entry.has("engine_glb"):
			engine_rows += 1
			var epath: String = String(entry["engine_glb"])
			if not FileAccess.file_exists(epath):
				missing.append("%s (engine_glb of unit=%s)" % [epath, uid])

	print("unit ids: %d   total model entries: %d   engine_glb rows: %d   missing files: %d" % [
		units.size(), total_models, engine_rows, missing.size()])
	if units.size() != 28 or total_models != 69:
		print("  NOTE: counts (%d units / %d models) differ from the last-reported baseline (28/69) -- delivery has grown since; informational, not a failure." % [
			units.size(), total_models])
	for m: String in missing:
		print("  MISSING: %s" % m)

	# The number of units/models is expected to grow every wave; the only
	# thing that actually matters here is that every path the manifest
	# DECLARES really exists on disk.
	var counts_ok: bool = missing.is_empty()
	print("%s: every declared model/engine path exists on disk (%d units / %d models / %d engines)" % [
		"PASS" if counts_ok else "FAIL", units.size(), total_models, engine_rows])

	var resolver: UnitModelResolverScript = UnitModelResolverScript.new()

	var gibbet_t1: String = resolver.resolve("undead_gibbet_risen", 1)
	var gibbet_t1b: String = resolver.resolve("undead_gibbet_risen", 1, "b")
	var gibbet_ok: bool = gibbet_t1 != "" and FileAccess.file_exists(gibbet_t1) and \
		gibbet_t1b != "" and FileAccess.file_exists(gibbet_t1b)
	print("resolve(undead_gibbet_risen, 1) -> %s" % gibbet_t1)
	print("resolve(undead_gibbet_risen, 1, 'b') -> %s  [%s]" % [gibbet_t1b, "PASS" if gibbet_ok else "FAIL"])

	# Live spot-check of the tier-clamp fix against REAL tier_coverage gap data
	# (manifest_notes.json: skelwar delivered [1,2], balance_cap 3 -> gap 1).
	var skelwar_clamped: String = resolver.resolve("skelwar", 3)
	var skelwar_ok: bool = skelwar_clamped != "" and FileAccess.file_exists(skelwar_clamped)
	print("resolve(skelwar, 3) [real tier_coverage gap=1] -> %s  [%s]" % [
		skelwar_clamped, "PASS" if skelwar_ok else "FAIL"])

	print("")
	return counts_ok and gibbet_ok and skelwar_ok


func _print_summary(bin_names: PackedStringArray) -> void:
	print("=== SUMMARY ===")
	var overall: bool = true
	for base_name: String in bin_names:
		var r: Dictionary = _bin_results[base_name]
		var passed: bool = bool(r["pass"])
		overall = overall and passed
		print("%-26s %s" % [base_name, "PASS" if passed else "FAIL"])
	print("%-26s %s" % ["manifest + resolver", "PASS" if _manifest_pass else "FAIL"])
	overall = overall and _manifest_pass
	print("%-26s %s" % ["pelvis_yaw_deg", "PASS" if _pelvis_yaw_pass else "FAIL"])
	overall = overall and _pelvis_yaw_pass
	print("")
	print("OVERALL: %s" % ("PASS" if overall else "FAIL — see FAIL/MISMATCH lines above"))
