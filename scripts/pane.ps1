# Start one Kiro CLI chat for one lane and hand it the lane's task file for the wave.
#   powershell -ExecutionPolicy Bypass -File scripts\pane.ps1 -Lane A-core -Wave W2
#   -Lane HUB   opens a plain Kiro chat in the hub (for merge conflicts / bug fixes), no task
#   -NoAgent    fall back to the default agent if the khaya agent fails to load
#   -Ask        do not pass --trust-all-tools (Kiro asks before each command)
param(
  [Parameter(Mandatory = $true)][string]$Lane,
  [Parameter(Mandatory = $true)][string]$Wave,
  [string]$Model,
  [switch]$NoAgent,
  [switch]$Ask
)
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'common.ps1')

if ($Lane -eq 'HUB') { $dir = Get-HubDir } else { $dir = Get-LaneDir $Lane }
if (-not (Test-Path $dir)) { throw "No folder for lane $Lane ($dir). Run scripts\lanes.ps1 first." }
Set-Location $dir
$Host.UI.RawUI.WindowTitle = "$Lane $Wave"
if ($Lane -ne 'HUB') { Set-LaneWave $dir $Wave }

$task = "docs/lanes/$Wave/$Lane.md"
$prompt = $null
if ($Lane -eq 'HUB') {
  $hubTask = "docs/lanes/$Wave/HUB.md"
  if (Test-Path $hubTask) { $prompt = "You are the HUB (main branch). Do every item in $hubTask. Reply in Thai." }
} elseif (Test-Path $task) {
  $prompt = "Lane $Lane, wave ${Wave}: read LANE.md, then do every item in $task. Edit only the files that docs/lanes/$Wave/README.md gives to $Lane. Reply in Thai. Finish with /check and the LANE DONE line."
} else {
  Write-Host "No task file $task - lane $Lane is idle this wave. Opening an empty chat." -ForegroundColor Yellow
}

$kiroArgs = @('chat', '--trust-workspace')
if (-not $Ask) { $kiroArgs += '--trust-all-tools' }
if (-not $NoAgent) { $kiroArgs += @('--agent', 'khaya') }
if ($Model) { $kiroArgs += @('--model', $Model) }
if ($prompt) { $kiroArgs += $prompt }

Write-Host "[$Lane $Wave] $dir" -ForegroundColor Cyan
Write-Host ("kiro-cli " + ($kiroArgs -join ' ')) -ForegroundColor DarkGray
& kiro-cli @kiroArgs
Write-Host "`nKiro exited. Next wave:  .\scripts\pane.ps1 -Lane $Lane -Wave W<n>" -ForegroundColor Yellow
