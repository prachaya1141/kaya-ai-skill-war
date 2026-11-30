#!/usr/bin/env bash
# macOS/Linux version of pane.ps1: start one Kiro CLI chat for one lane.
#   scripts/pane.sh A-core W1        [--ask] [--no-agent] [--model X]
#   scripts/pane.sh HUB W0
set -euo pipefail
LANE="${1:?usage: pane.sh <lane|HUB> <wave>}"; WAVE="${2:?wave}"; shift 2
ASK=0; NOAGENT=0; MODEL=""
while [ $# -gt 0 ]; do
  case "$1" in --ask) ASK=1 ;; --no-agent) NOAGENT=1 ;; --model) MODEL="$2"; shift ;; esac
  shift
done
HUB="$(git worktree list --porcelain | head -1 | sed 's/^worktree //')"
if [ "$LANE" = "HUB" ]; then DIR="$HUB"; else DIR="$(dirname "$HUB")/$(basename "$HUB")-$LANE"; fi
[ -d "$DIR" ] || { echo "No folder for lane $LANE ($DIR). Run scripts/lanes.sh first." >&2; exit 1; }
cd "$DIR"
printf '\033]2;%s %s\007' "$LANE" "$WAVE"
if [ "$LANE" != "HUB" ] && [ -f LANE.md ]; then
  sed -i '' -E "s|^- Wave: .*|- Wave: $WAVE|; s|docs/lanes/W[^/]*/|docs/lanes/$WAVE/|g" LANE.md
fi
PROMPT=""
if [ "$LANE" = "HUB" ]; then
  [ -f "docs/lanes/$WAVE/HUB.md" ] && PROMPT="You are the HUB (main branch). Do every item in docs/lanes/$WAVE/HUB.md. Reply in Thai."
elif [ -f "docs/lanes/$WAVE/$LANE.md" ]; then
  PROMPT="Lane $LANE, wave $WAVE: read LANE.md, then do every item in docs/lanes/$WAVE/$LANE.md. Edit only the files that docs/lanes/$WAVE/README.md gives to $LANE. Reply in Thai. Finish with /check and the LANE DONE line."
else
  echo "No task file docs/lanes/$WAVE/$LANE.md - lane idle. Opening an empty chat."
fi
ARGS=(chat --trust-workspace)
[ "$ASK" = 0 ] && ARGS+=(--trust-all-tools)
[ "$NOAGENT" = 0 ] && ARGS+=(--agent khaya)
[ -n "$MODEL" ] && ARGS+=(--model "$MODEL")
[ -n "$PROMPT" ] && ARGS+=("$PROMPT")
echo "[$LANE $WAVE] $DIR"
kiro-cli "${ARGS[@]}"
echo; echo "Kiro exited. Next wave: scripts/pane.sh $LANE W<n>"
