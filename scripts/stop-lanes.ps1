# Stop the app containers of every lane worktree (frees RAM/CPU; data/ is kept). The hub app on :8088 keeps running.
# Use before the demo, or on a single laptop when RAM gets tight. A lane starts its app again with docker compose up -d.
#   powershell -ExecutionPolicy Bypass -File scripts\stop-lanes.ps1
#   ... -Lanes B-admin,B-drop     stop only these
param([string[]]$Lanes)
. (Join-Path $PSScriptRoot 'common.ps1')
$Lanes = Split-Lanes $Lanes
if (-not $Lanes) { $Lanes = @(Get-ExistingLanes) }
foreach ($l in $Lanes) {
  $dir = Get-LaneDir $l
  if (-not (Test-Path (Join-Path $dir 'docker-compose.yml'))) { continue }
  Write-Host "stop $l" -ForegroundColor Cyan
  Push-Location $dir
  docker compose stop
  Pop-Location
}
