#!/usr/bin/env bash
# Installs the local pre-commit gate. Run once: tools/install_hooks.sh
#
# The hook is LOCAL (.git/hooks is not tracked), so this script is the tracked
# way to reproduce it on another machine.
#
# Escape hatch: `git commit --no-verify` skips it. That exists on purpose — a
# gate you cannot bypass gets deleted the first time it is wrong at 2am. But
# every bypass is a decision, not a default.

set -euo pipefail
cd "$(dirname "$0")/.."

mkdir -p .git/hooks
cat > .git/hooks/pre-commit <<'HOOK'
#!/usr/bin/env bash
# Dark Shadows commit gate — see tools/run_checks.sh
# Skip with: git commit --no-verify
if [ -n "${SKIP_CHECKS:-}" ]; then
  echo "[pre-commit] SKIP_CHECKS set — gate bypassed"
  exit 0
fi
exec "$(git rev-parse --show-toplevel)/tools/run_checks.sh"
HOOK

chmod +x .git/hooks/pre-commit
echo "installed .git/hooks/pre-commit -> tools/run_checks.sh (~70s per commit)"
echo "bypass with: git commit --no-verify   or   SKIP_CHECKS=1 git commit"
