#!/usr/bin/env bash
# macOS/Linux version of panes.ps1: one tmux session, HUB pane + one Kiro pane per lane (tiled).
#   scripts/panes.sh W1                      all existing lane worktrees + HUB shell
#   scripts/panes.sh W2 A-core,A-ui          only some lanes
#   NOHUB=1 scripts/panes.sh W2              lanes only
#   EXTRA="--ask" scripts/panes.sh W1        extra flags for pane.sh
# Attach later with: tmux attach -t khaya-W1
set -euo pipefail
WAVE="${1:?usage: panes.sh W<n> [lane,lane]}"
HUB="$(git worktree list --porcelain | head -1 | sed 's/^worktree //')"
LANES="${2:-}"; LANES="${LANES//,/ }"
if [ -z "$LANES" ]; then
  for l in A-core A-ui A-ai A-flow B-route B-dash B-drop B-admin; do
    [ -d "$(dirname "$HUB")/$(basename "$HUB")-$l" ] && LANES="$LANES $l"
  done
fi
[ -n "${LANES// /}" ] || { echo "No lane worktrees. Run scripts/lanes.sh first." >&2; exit 1; }
S="khaya-$WAVE"
tmux kill-session -t "$S" 2>/dev/null || true
cmd() { echo "bash '$HUB/scripts/pane.sh' $1 $WAVE ${EXTRA:-}; exec \$SHELL"; }
dir_of() { if [ "$1" = HUB ]; then echo "$HUB"; else echo "$(dirname "$HUB")/$(basename "$HUB")-$1"; fi; }
first=1
ALL="$LANES"; [ -z "${NOHUB:-}" ] && ALL="HUB $LANES"
for l in $ALL; do
  if [ "$first" = 1 ]; then
    tmux new-session -d -s "$S" -x 250 -y 60 -c "$(dir_of "$l")" "$(cmd "$l")"; first=0
  else
    tmux split-window -t "$S" -c "$(dir_of "$l")" "$(cmd "$l")"; tmux select-layout -t "$S" tiled >/dev/null
  fi
done
tmux set-option -t "$S" mouse on >/dev/null
tmux select-layout -t "$S" tiled >/dev/null
echo "tmux session: $S  ->  tmux attach -t $S"
