# Collect the Kiro session list (JSON) of the hub and every lane worktree on THIS machine into kiro-logs/.
# Run in the hub at ~13:20 on each machine, then commit + push kiro-logs/ with the repo.
#   powershell -ExecutionPolicy Bypass -File scripts\kiro-log.ps1
# NOTE: if the organisers announce their own export method for the "Kiro Activity Log (JSON)", use theirs as well.
# Only folders of this repo are read (no other projects on the machine).
. (Join-Path $PSScriptRoot 'common.ps1')
$hub = Get-HubDir
$out = Join-Path $hub 'kiro-logs'
New-Item -ItemType Directory -Force $out | Out-Null
$machine = $env:COMPUTERNAME
$dirs = @(@{ Lane = 'HUB'; Dir = $hub })
foreach ($l in (Get-ExistingLanes)) { $dirs += @{ Lane = $l; Dir = (Get-LaneDir $l) } }

$all = @()
foreach ($d in $dirs) {
  if (-not (Test-Path $d.Dir)) { continue }
  Push-Location $d.Dir
  $json = kiro-cli chat --list-sessions -f json 2>$null
  Pop-Location
  $file = Join-Path $out ("{0}-{1}.json" -f $machine, $d.Lane)
  if ($json) {
    [IO.File]::WriteAllText($file, ($json -join "`n"))
    $count = 0
    try { $parsed = ($json -join "`n") | ConvertFrom-Json; foreach ($e in @($parsed)) { $count += @($e.sessions).Count } } catch { }
    $all += [pscustomobject]@{ Machine = $machine; Lane = $d.Lane; Sessions = $count; File = (Split-Path $file -Leaf) }
  } else {
    $all += [pscustomobject]@{ Machine = $machine; Lane = $d.Lane; Sessions = 'ERROR'; File = '' }
  }
}
$all | Format-Table -AutoSize
$all | ConvertTo-Json | Set-Content (Join-Path $out ("{0}-summary.json" -f $machine))
Write-Host "Saved to $out. Commit and push: git add kiro-logs; git commit -m 'Kiro activity log'; git push" -ForegroundColor Green
