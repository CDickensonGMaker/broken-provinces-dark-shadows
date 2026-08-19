#!/usr/bin/env bash
# run_checks.sh — the commit gate for Broken Provinces: Dark Shadows.
#
#   tools/run_checks.sh          fast gate  (~70s)  — before every commit
#   tools/run_checks.sh --full   everything (~4min) — before a play session
#
# WHY THIS EXISTS
# The probes in tools/ are good and FAST. Nothing ran them, and the project
# accumulated fifteen defects of one shape: code that is correct, complete, and
# never called. Every one was catchable here in seconds.
#
# DESIGN NOTE — every check is a POSITIVE assertion.
# The first draft failed a check when output matched a "bad" pattern. That is
# unsafe: a probe that crashes, hangs, or changes its output format prints no
# bad pattern and therefore silently PASSES. A gate that cannot fail is worse
# than no gate. So each check must now find PROOF OF SUCCESS in the output;
# absence of proof is failure.
#
# Exit code is non-zero if any check fails — safe as a git hook.

set -uo pipefail
cd "$(dirname "$0")/.." || exit 2

GODOT="${GODOT:-/c/Users/caleb/_tools/godot47/Godot_v4.7-stable_win64_console.exe}"
[ -x "$GODOT" ] || { echo "run_checks: godot not found at $GODOT (override with GODOT=...)"; exit 2; }

FULL=0
[ "${1:-}" = "--full" ] && FULL=1

FAILED=()
started=$(date +%s)

# require <name> <must-appear-regex> <command...>
# Fails if the regex is NOT found, or if the command exits non-zero.
require() {
  local name="$1" proof="$2"; shift 2
  printf '  %-34s' "$name"
  local out code
  out=$("$@" 2>&1); code=$?
  if [ $code -ne 0 ]; then
    echo "FAIL (exit $code)"
    FAILED+=("$name")
    echo "$out" | grep -E '^\s+!|SCRIPT ERROR|ERROR' | head -8 | sed 's/^/      /'
    return
  fi
  # HERE-STRING, not a pipe. `set -o pipefail` plus `grep -q` is a trap: grep
  # exits the instant it matches, which SIGPIPEs the upstream echo, and pipefail
  # then reports the whole pipeline as failed — so the check said "no match"
  # EXACTLY WHEN IT MATCHED. Every green run was meaningless. Noted so nobody
  # reintroduces it.
  if grep -qE "$proof" <<< "$out"; then
    echo "ok"
  else
    echo "FAIL (no proof of success)"
    FAILED+=("$name")
    echo "      expected output matching: $proof"
    grep -E 'FAIL|DEFECT|PROBE-ERROR|SCRIPT ERROR' <<< "$out" | head -4 | sed 's/^/      /'
  fi
}

echo "== Dark Shadows checks =="

# The orphan detector exits 1 on failure, so exit code alone is sufficient —
# but we still demand its PASS line so a silent early quit cannot slip through.
require "wiring (orphan detector)" \
  '\[wiring\] PASS' \
  "$GODOT" --headless --path . --script tools/wiring_check.gd

require "trait content" \
  'still-missing count: 0|dangling conflict references: 0' \
  "$GODOT" --headless --path . --script tools/trait_audit.gd

require "campaign loop" \
  'CAMPAIGN LOOP: 0 failure\(s\)' \
  "$GODOT" --headless --path . tools/campaign_loop_probe.tscn

# The combat probe exits 0 by design (it is a measuring instrument, not a test),
# so we assert it reached its own verdict line without a harness error.
require "combat 5v5" \
  'regiments alive at end' \
  "$GODOT" --headless --path . tools/combat_integrity_probe.tscn -- sizes=5 time_scale=4

if [ $FULL -eq 1 ]; then
  require "all 33 battle maps" \
    '33 map\(s\) checked, 0 failure\(s\)' \
    "$GODOT" --headless --path . tools/battle_map_boot_probe.tscn
  require "combat 20v20 + 40v40" \
    'regiments alive at end' \
    "$GODOT" --headless --path . tools/combat_integrity_probe.tscn -- sizes=20,40
fi

elapsed=$(( $(date +%s) - started ))
echo
if [ ${#FAILED[@]} -eq 0 ]; then
  echo "PASS (${elapsed}s)"
  exit 0
fi
echo "FAILED (${elapsed}s): ${FAILED[*]}"
exit 1
