# HUB only: merge every finished lane branch into main, build, smoke test, push.
# Run in the hub folder after the lanes print "LANE DONE".
#   powershell -ExecutionPolicy Bypass -File scripts\merge.ps1
#   ... -Lanes A-ui            merge only these lanes (early merge of a lane that finished first)
#   ... -NoPush                stop before push
#   ... -SkipBuild             skip docker build + smoke (only for doc-only merges)
#   ... -Force                 push even if smoke test fails (build must still pass)
param(
  [string[]]$Lanes,
  [switch]$NoPush,
  [switch]$SkipBuild,
  [switch]$Force
)
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'common.ps1')
$Lanes = Split-Lanes $Lanes

$hub = Get-HubDir
Set-Location $hub
if (-not $Lanes) { $Lanes = @(Get-ExistingLanes) }

function Stop-Merge([string]$msg) {
  Write-Host "`nSTOP: $msg" -ForegroundColor Red
  Write-Host "Fix in the HUB Kiro pane, e.g.:" -ForegroundColor Yellow
  Write-Host "  HUB: there is a merge conflict. Read git status, keep both sides per contract.md, never delete another lane's work, then build and git commit." -ForegroundColor Yellow
  Write-Host "Then run merge.ps1 again (already-merged lanes are skipped)." -ForegroundColor Yellow
  exit 1
}

if ((git rev-parse --abbrev-ref HEAD).Trim() -ne 'main') { Stop-Merge 'hub is not on branch main' }
if (git diff --name-only --diff-filter=U) { Stop-Merge 'unresolved conflict in hub' }
if (git status --porcelain --untracked-files=no) { Stop-Merge 'hub has uncommitted changes (commit or discard them first)' }

Write-Host '== fetch origin/main' -ForegroundColor Cyan
git fetch origin
git merge --no-edit origin/main
if ($LASTEXITCODE -ne 0) { Stop-Merge 'conflict while merging origin/main (other machine)' }

$merged = @()
foreach ($lane in $Lanes) {
  $branch = "lane/$lane"
  git show-ref --verify --quiet "refs/heads/$branch"
  if ($LASTEXITCODE -ne 0) { Write-Host "skip $lane (no branch)"; continue }
  $ahead = [int](git rev-list --count "main..$branch")
  $dir = Get-LaneDir $lane
  $dirty = $false
  if (Test-Path $dir) { $dirty = [bool](git -C $dir status --porcelain --untracked-files=no) }
  if ($dirty) { Write-Host "WARN $lane has uncommitted changes - they are NOT included (ask the lane to commit)" -ForegroundColor Yellow }
  if ($ahead -eq 0) { Write-Host "skip $lane (nothing new)"; continue }
  Write-Host "== merge $branch ($ahead commits)" -ForegroundColor Cyan
  git merge --no-ff --no-edit $branch -m "merge $branch"
  if ($LASTEXITCODE -ne 0) { Stop-Merge "conflict while merging $branch" }
  $merged += $lane
}

$handoffs = Get-OpenHandoffs $hub
if ($handoffs) { Write-Host "`nHandoff files with requests (read them, tell the target lane):" -ForegroundColor Cyan; $handoffs | ForEach-Object { "  docs\handoff\" + $_.Name } }

if (-not $SkipBuild) {
  Write-Host '== docker compose build (rehearsal: a bad merge passed git silently, only the build caught it)' -ForegroundColor Cyan
  docker compose build
  if ($LASTEXITCODE -ne 0) { Stop-Merge 'docker compose build failed - do NOT push' }
  docker compose up -d
  if (-not (Wait-App 8088 120)) { Stop-Merge 'app did not answer /api/version on :8088 (docker compose logs app --tail 100)' }
  if (Test-Path 'tests\smoke_pages.mjs') {
    if (-not (Test-Path 'tests\node_modules')) { Push-Location tests; npm install --silent; Pop-Location }
    node tests\smoke_pages.mjs
    if ($LASTEXITCODE -ne 0 -and -not $Force) { Stop-Merge 'smoke_pages.mjs failed (use -Force to push anyway)' }
  }
}

if ($NoPush) { Write-Host "`nMerged: $($merged -join ', ')  (not pushed)"; exit 0 }

for ($try = 1; $try -le 3; $try++) {
  git push origin main
  if ($LASTEXITCODE -eq 0) { break }
  Write-Host "push rejected (other machine pushed first) - merging origin/main again, try $try" -ForegroundColor Yellow
  git fetch origin
  git merge --no-edit origin/main
  if ($LASTEXITCODE -ne 0) { Stop-Merge 'conflict while merging origin/main' }
  if (-not $SkipBuild) { docker compose build; if ($LASTEXITCODE -ne 0) { Stop-Merge 'build failed after merging origin/main' } }
  if ($try -eq 3) { Stop-Merge 'push failed 3 times' }
}
Write-Host "`nMerged: $($merged -join ', ')" -ForegroundColor Green
Write-Host ("main = " + (git log -1 --oneline)) -ForegroundColor Green
Write-Host 'When BOTH machines have pushed: run scripts\sync.ps1 on both and compare the hash out loud.'
