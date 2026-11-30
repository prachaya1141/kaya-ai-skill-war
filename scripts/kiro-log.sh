#!/usr/bin/env bash
# macOS/Linux version of kiro-log.ps1: save the Kiro session list (JSON) of the hub and every lane worktree
# on THIS machine into kiro-logs/. Run in the hub at ~13:20, then commit + push kiro-logs/.
#   bash scripts/kiro-log.sh
# If the organisers announce their own export method for the Kiro Activity Log, use theirs as well.
set -uo pipefail
HUB="$(git worktree list --porcelain | head -1 | sed 's/^worktree //')"
OUT="$HUB/kiro-logs"; mkdir -p "$OUT"
MACHINE="$(scutil --get ComputerName 2>/dev/null || hostname -s)"; MACHINE="${MACHINE// /-}"
DIRS="HUB=$HUB"
for l in A-core A-ui A-ai A-flow B-route B-dash B-drop B-admin; do
  d="$(dirname "$HUB")/$(basename "$HUB")-$l"; [ -d "$d" ] && DIRS="$DIRS $l=$d"
done
SUMMARY="["
for pair in $DIRS; do
  lane="${pair%%=*}"; dir="${pair#*=}"; file="$OUT/$MACHINE-$lane.json"
  if (cd "$dir" && kiro-cli chat --list-sessions -f json) > "$file" 2>/dev/null && [ -s "$file" ]; then
    n=$(python3 -c "import json,sys;print(sum(len(e.get('sessions',[])) for e in json.load(open(sys.argv[1]))))" "$file" 2>/dev/null || echo "?")
  else
    n="ERROR"
  fi
  printf '%-8s sessions %-6s %s\n' "$lane" "$n" "$(basename "$file")"
  SUMMARY="$SUMMARY{\"machine\":\"$MACHINE\",\"lane\":\"$lane\",\"sessions\":\"$n\",\"file\":\"$(basename "$file")\"},"
done
echo "${SUMMARY%,}]" > "$OUT/$MACHINE-summary.json"
echo "Saved to $OUT. Commit and push: git add kiro-logs && git commit -m 'Kiro activity log' && git push"
