<#
Plays the packaged game (Tools/package.sh) with the saves and recordings of the project. VR needs SteamVR to be running.

    powershell -ExecutionPolicy Bypass -File Tools\play.ps1
    ... play.ps1 -Flat                      on the screen
    ... play.ps1 -Rays                      on the screen, with ray tracing. The menu remembers it, there it can be switched off again
    ... play.ps1 -New                       from the beginning
    ... play.ps1 -Start Sphere_Dawn         from this light sphere, saves nothing
    ... play.ps1 -Guest Friend_1            for somebody else: own save, own recordings and the settings of a first start, all in Saved/Guests/Friend_1. The same name again goes on there
    ... play.ps1 -Exposure -0.5             how bright the whole game is, to compare: 0 is the look until 2026-12-27, -0.75 is today's. Works in the headset too
    ... play.ps1 -Test                      the test level L_Test, see docs/spoilers/TEST_PLACES.md. It is not in the package, so the engine plays it from the project
#>
param([switch]$Flat, [switch]$Rays, [switch]$New, [string]$Start = "", [ValidatePattern("^\w*$")][string]$Guest = "", [switch]$Test, [ValidatePattern("^-?[\d.]*$")][string]$Exposure = "", [string[]]$More = @())

$Root = Split-Path $PSScriptRoot
if ($Exposure) { $More += "-dpcvars=stratum.Exposure=$Exposure" }
if ($Test) {
	$Engine = if ($env:UE_ROOT) { $env:UE_ROOT } else { "E:\Epic Games\UE_5.9" }
	$Mode = if ($Flat) { "-nohmd" } else { "-vr" }
	Start-Process -FilePath "$Engine\Engine\Binaries\Win64\UnrealEditor.exe" -ArgumentList (@("`"$Root\Stratum.uproject`"", "/Game/Stratum/Maps/L_Test", "-game", $Mode, "-StratumNewGame") + $More)
	return
}
$Build = "$Root\Saved\StagedBuilds\Windows"
if ($Rays) { $Build += "\RayTracing"; $Flat = $true }
$Game = "$Build\Stratum\Binaries\Win64\Stratum.exe"
if (-not (Test-Path $Game)) { throw "There is no packaged game, run Tools/package.sh first, and Tools/package_rays.sh for ray tracing" }
$Folder = $Root
if ($Guest) {
	$Folder = "$Root\Saved\Guests\$Guest"
	New-Item -ItemType Directory -Force -Path $Folder | Out-Null
}
# Two backslashes at the end, or the last one escapes the quote
$Arguments = @("-userdir=`"$Folder\\`"")
if ($Flat) { $Arguments += "-nohmd" } else { $Arguments += "-vr" }
if ($New) { $Arguments += "-StratumNewGame" }
if ($Start) { $Arguments += "-StratumStart=$Start" }
Start-Process -FilePath $Game -ArgumentList ($Arguments + $More)
