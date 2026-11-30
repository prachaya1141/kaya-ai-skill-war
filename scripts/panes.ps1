# Open one Windows Terminal window: HUB pane on the left, one Kiro pane per lane in a grid on the right.
# Each lane pane starts Kiro with that lane's task for the wave.
#   powershell -ExecutionPolicy Bypass -File scripts\panes.ps1 -Wave W1
#   powershell -ExecutionPolicy Bypass -File scripts\panes.ps1 -Wave W2 -Lanes A-core,A-ui    (only some lanes)
#   -Ide      open one Kiro IDE window per worktree instead of terminal panes (paste the printed prompt)
#   -Windows  open separate PowerShell windows instead of Windows Terminal panes
#   -DryRun   print the command only
#   -NoHub    lanes only (no HUB pane). Single laptop: run twice with -NoHub -> two tabs of 4 lanes in the same window
#             panes.ps1 -Wave W2 -NoHub -Lanes A-core,A-ui,A-ai,A-flow
#             panes.ps1 -Wave W2 -NoHub -Lanes B-route,B-dash,B-drop,B-admin
param(
  [Parameter(Mandatory = $true)][string]$Wave,
  [string[]]$Lanes,
  [string]$Model,
  [switch]$NoHub,
  [switch]$NoAgent,
  [switch]$Ask,
  [switch]$Ide,
  [switch]$Windows,
  [switch]$DryRun
)
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'common.ps1')
$Lanes = Split-Lanes $Lanes

$hub = Get-HubDir
if (-not $Lanes) { $Lanes = @(Get-ExistingLanes) }
if (-not $Lanes) { throw 'No lane worktrees found. Run scripts\lanes.ps1 -Machine A|B first.' }

if ($Ide) {
  foreach ($l in $Lanes) {
    $d = Get-LaneDir $l
    Set-LaneWave $d $Wave
    Write-Host "Kiro IDE: $d"
    Write-Host "  paste: Lane $l, wave ${Wave}: read LANE.md, then do every item in docs/lanes/$Wave/$l.md"
    if (-not $DryRun) { Start-Process kiro -ArgumentList "`"$d`"" }
  }
  return
}

function Get-PaneCmd([string]$Lane) {
  $script = Join-Path $hub 'scripts\pane.ps1'
  $extra = ''
  if ($Model) { $extra += " -Model $Model" }
  if ($NoAgent) { $extra += ' -NoAgent' }
  if ($Ask) { $extra += ' -Ask' }
  return "powershell -NoExit -ExecutionPolicy Bypass -File `"$script`" -Lane $Lane -Wave $Wave$extra"
}
function Get-PaneDir([string]$Lane) { if ($Lane -eq 'HUB') { return $hub } else { return (Get-LaneDir $Lane) } }

if ($Windows) {
  $all = @(); if (-not $NoHub) { $all += 'HUB' }; $all += $Lanes
  foreach ($l in $all) {
    $c = Get-PaneCmd $l
    if ($DryRun) { $c } else { Start-Process powershell -WorkingDirectory (Get-PaneDir $l) -ArgumentList ($c -replace '^powershell ', '') }
  }
  return
}

# Layout: [HUB |] col1 | col2 ...  each column holds 2 lanes (top/bottom).
# Pane ids follow creation order: (HUB=0,) column heads next, so we split each head with focus-pane -t <id>.
$parts = @()
$nextId = 0
if (-not $NoHub) { $parts += "new-tab --title HUB -d `"$hub`" $(Get-PaneCmd 'HUB')"; $nextId = 1 }
$heads = @(); for ($k = 0; $k -lt $Lanes.Count; $k += 2) { $heads += $k }
$cols = $heads.Count
$headIds = @()
for ($c = 0; $c -lt $cols; $c++) {
  $lane = $Lanes[$heads[$c]]
  $target = "--title $lane -d `"$(Get-PaneDir $lane)`" $(Get-PaneCmd $lane)"
  if ($NoHub -and $c -eq 0) {
    $parts += "new-tab $target"
  } else {
    if (-not $NoHub -and $c -eq 0) { $size = 0.65 } else { $size = [Math]::Round(($cols - $c) / ($cols - $c + 1), 2) }
    $parts += "split-pane -V -s $size $target"
  }
  $headIds += $nextId
  $nextId++
}
for ($c = 0; $c -lt $cols; $c++) {
  $j = $heads[$c] + 1
  if ($j -lt $Lanes.Count) {
    $lane = $Lanes[$j]
    $parts += "focus-pane -t $($headIds[$c])"
    $parts += "split-pane -H --title $lane -d `"$(Get-PaneDir $lane)`" $(Get-PaneCmd $lane)"
  }
}
$argLine = "-w khaya-$Wave " + ($parts -join ' ; ')
if ($DryRun) { "wt $argLine"; return }
Start-Process wt -ArgumentList $argLine
