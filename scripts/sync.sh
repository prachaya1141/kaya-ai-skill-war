#!/usr/bin/env bash
# macOS/Linux version of sync.ps1: bring every lane worktree up to date with main (fast-forward only).
#   scripts/sync.sh                 all existing lanes
#   scripts/sync.sh A-core,A-ui     only some lanes
set -uo pipefail
HUB="$(git worktree list --porcelain | head -1 | sed 's/^worktree //')"
LANES="${1:-}"; LANES="${LANES//,/ }"
if [ -z "$LANES" ]; then
  for l in A-core A-ui A-ai A-flow B-route B-dash B-drop B-admin; do
    [ -d "$(dirname "$HUB")/$(basename "$HUB")-$l" ] && LANES="$LANES $l"
  done
fi
echo "hub main: $(git -C "$HUB" log --oneline -1)"
rc=0
for l in $LANES; do
  d="$(dirname "$HUB")/$(basename "$HUB")-$l"
  if git -C "$d" merge --ff-only -q main 2>/tmp/sync-$l.err; then
    printf '%-8s ok  %s\n' "$l" "$(git -C "$d" log --oneline -1)"
  else
    printf '%-8s FAIL (see /tmp/sync-%s.err)\n' "$l" "$l"; rc=1
  fi
done
exit $rc
