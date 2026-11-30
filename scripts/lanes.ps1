# Create one git worktree + branch + .env + LANE.md per lane. Run from the HUB folder (the main clone, branch main).
#   powershell -ExecutionPolicy Bypass -File scripts\lanes.ps1 -Machine A
#   powershell -ExecutionPolicy Bypass -File scripts\lanes.ps1 -Machine B -Lanes B-route,B-drop   (fewer lanes)
#   powershell -ExecutionPolicy Bypass -File scripts\lanes.ps1 -Machine All                      (single laptop: all 8 lanes, ports 8091-8098)
# Safe to re-run: existing worktrees are kept, only .env port lines and LANE.md are refreshed.
param(
  [Parameter(Mandatory = $true)][ValidateSet('A', 'B', 'All')][string]$Machine,
  [string[]]$Lanes,
  [int]$BasePort = 8091
)
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'common.ps1')
$Lanes = Split-Lanes $Lanes

$hub = Get-HubDir
if (-not $Lanes) { $Lanes = Get-DefaultLanes $Machine }
Set-Location $hub

$branchNow = (git rev-parse --abbrev-ref HEAD).Trim()
if ($branchNow -ne 'main') { throw "Run lanes.ps1 in the hub folder on branch main (now: $branchNow)" }

# hub .env (port 8088, real AI)
if (-not (Test-Path '.env')) {
  if (Test-Path '.env.example') { Copy-Item '.env.example' '.env' } else { New-Item -ItemType File '.env' | Out-Null }
}
Set-EnvLine '.env' 'APP_PORT' '8088'
Set-EnvLine '.env' 'VITE_PORT' '5173'
Set-EnvLine '.env' 'COMPOSE_PROJECT_NAME' ("khaya-hub-" + $Machine.ToLower())
Set-EnvLine '.env' 'QUICK_LOGIN' '1'   # ?as=<user> quick login; machine B may run this before .env.example exists

$i = 0
foreach ($lane in $Lanes) {
  $dir = Get-LaneDir $lane
  $branch = "lane/$lane"
  $port = $BasePort + $i
  $vport = 5181 + $i
  $i++

  if (-not (Test-Path $dir)) {
    git show-ref --verify --quiet "refs/heads/$branch"
    if ($LASTEXITCODE -eq 0) { git worktree add $dir $branch } else { git worktree add -b $branch $dir main }
    if ($LASTEXITCODE -ne 0) { throw "git worktree add failed for $lane" }
  }

  $envFile = Join-Path $dir '.env'
  if (-not (Test-Path $envFile)) { Copy-Item (Join-Path $hub '.env') $envFile }
  Set-EnvLine $envFile 'APP_PORT' "$port"
  Set-EnvLine $envFile 'VITE_PORT' "$vport"
  Set-EnvLine $envFile 'COMPOSE_PROJECT_NAME' ("khaya-" + $lane.ToLower())
  Set-EnvLine $envFile 'QUICK_LOGIN' '1'
  # Only the AI lane talks to the real model; other lanes use mock so 8 apps do not queue on one GPU / one API key.
  if ($lane -eq 'A-ai') { Set-EnvLine $envFile 'AI_PROVIDER' '' } else { Set-EnvLine $envFile 'AI_PROVIDER' 'mock' }

  Write-LaneFile $dir $lane $Machine $branch $port $vport 'W?'
  "{0,-8} {1,-40} port {2}" -f $lane, $dir, $port
}
"`nWorktrees:"
git worktree list
