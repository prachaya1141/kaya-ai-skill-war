# HUB only: after BOTH machines pushed, bring hub + every lane worktree to origin/main, then print the hash.
# Both machines must print the same hash before the next wave (rehearsal: one machine forgot to pull -> 3-file conflict).
#   powershell -ExecutionPolicy Bypass -File scripts\sync.ps1
#   ... -Lanes A-ui     sync only one lane (a lane that finished early and was merged)
param([string[]]$Lanes)
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'common.ps1')
$Lanes = Split-Lanes $Lanes

$hub = Get-HubDir
Set-Location $hub
if (-not $Lanes) { $Lanes = @(Get-ExistingLanes) }

git fetch origin
git merge --ff-only origin/main
if ($LASTEXITCODE -ne 0) {
  Write-Host 'STOP: hub has merges that are not on origin yet. Run scripts\merge.ps1 (it pushes) first.' -ForegroundColor Red
  exit 1
}

$rows = @()
foreach ($lane in $Lanes) {
  $dir = Get-LaneDir $lane
  if (-not (Test-Path $dir)) { continue }
  $state = 'ok'
  if (git -C $dir status --porcelain --untracked-files=no) {
    $state = 'SKIPPED: uncommitted changes (commit them, merge, sync again)'
  } else {
    # a lane whose commits are all merged is an ancestor of main -> fast-forward always works
    git -C $dir merge --ff-only main 2>$null | Out-Null
    if ($LASTEXITCODE -ne 0) { $state = 'SKIPPED: lane has commits not in main (run merge.ps1 -Lanes ' + $lane + ')' }
  }
  $rows += [pscustomobject]@{ Lane = $lane; Head = (git -C $dir log -1 --format='%h %s'); State = $state }
}
$rows | Format-Table -AutoSize -Wrap

$h = (git rev-parse --short HEAD).Trim()
Write-Host "HUB main = $h   <- read this hash out loud; the other machine must print the same one" -ForegroundColor Green
git status -sb | Select-Object -First 1
Write-Host 'Next wave:  powershell -ExecutionPolicy Bypass -File scripts\panes.ps1 -Wave W<n>   (close the old Kiro window first)'
