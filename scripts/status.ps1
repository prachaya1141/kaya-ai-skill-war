# One-screen dashboard for the hub: every lane's branch, commits not yet in main, uncommitted files, last commit, app port.
#   powershell -ExecutionPolicy Bypass -File scripts\status.ps1
. (Join-Path $PSScriptRoot 'common.ps1')
$hub = Get-HubDir
Set-Location $hub
git fetch origin --quiet 2>$null
$rows = @()
$rows += [pscustomobject]@{ Lane = 'HUB'; Ahead = "$(git rev-list --count origin/main..main) unpushed"; Dirty = @(git status --porcelain --untracked-files=no).Count; Last = (git log -1 --format='%h %ar %s'); Port = 8088 }
foreach ($lane in (Get-ExistingLanes)) {
  $dir = Get-LaneDir $lane
  $port = ''
  $envFile = Join-Path $dir '.env'
  if (Test-Path $envFile) { $m = Select-String -Path $envFile -Pattern '^APP_PORT=(\d+)'; if ($m) { $port = $m.Matches[0].Groups[1].Value } }
  $rows += [pscustomobject]@{
    Lane  = $lane
    Ahead = "$(git rev-list --count main..lane/$lane) to merge"
    Dirty = @(git -C $dir status --porcelain --untracked-files=no).Count
    Last  = (git -C $dir log -1 --format='%h %ar %s')
    Port  = $port
  }
}
$rows | Format-Table -AutoSize -Wrap
