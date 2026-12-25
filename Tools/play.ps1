<#
Plays the packaged game (Tools/package.sh) with the saves and recordings of the project. VR needs SteamVR to be running.

    powershell -ExecutionPolicy Bypass -File "D:\shinigami\Documents\Unreal Projects\Stratum\Tools\play.ps1"
    ... play.ps1 -Flat                      on the screen
    ... play.ps1 -New                       from the beginning
    ... play.ps1 -Start Sphere_Dawn         from this light sphere, saves nothing
#>
param([switch]$Flat, [switch]$New, [string]$Start = "", [string[]]$More = @())

$Root = Split-Path $PSScriptRoot
$Game = "$Root\Saved\StagedBuilds\Windows\Stratum\Binaries\Win64\Stratum.exe"
if (-not (Test-Path $Game)) { throw "There is no packaged game, run Tools/package.sh first" }
# Two backslashes at the end, or the last one escapes the quote
$Arguments = @("-userdir=`"$Root\\`"")
if ($Flat) { $Arguments += "-nohmd" } else { $Arguments += "-vr" }
if ($New) { $Arguments += "-StratumNewGame" }
if ($Start) { $Arguments += "-StratumStart=$Start" }
Start-Process -FilePath $Game -ArgumentList ($Arguments + $More)
