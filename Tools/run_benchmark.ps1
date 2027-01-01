<#
Runs the renderer benchmark (Source/Stratum/Dev/StratumBenchmark.h) once and prints the results.
Renderer settings are passed on the command line, so the project config stays as it is.

    Tools\run_benchmark.ps1 -Option A -View Flat
    Tools\run_benchmark.ps1 -Option B -View Stereo -Cmds "sg.GlobalIlluminationQuality 1" -Label B_Stereo_LowGI
    Tools\run_benchmark.ps1 -Option Rays -View Flat -Map L_Strata -Width 2560 -Height 1440       the second build, with Config/Custom/RayTracing

Stereo renders both eyes without a headset at the size SteamVR requested for the Steam Frame, 3040x3040 per eye.
Close the editor and other programs that use the GPU first.
#>
param(
    [Parameter(Mandatory)][ValidateSet("A", "B", "Rays")][string]$Option,
    [Parameter(Mandatory)][ValidateSet("Flat", "Stereo")][string]$View,
    [string]$Cmds = "",
    [string]$Set = "",              # renderer settings that only count at the start, over those of the option: "r.Nanite.ForceEnableMeshes=0,r.RayTracing=False"
    [string]$Label = "",
    # Map in /Game/Stratum/Maps
    [string]$Map = "L_Shaft",
    [int]$Width = 0,
    [int]$Height = 0,
    # UE renders below the screen resolution on large displays by default. 0 keeps that behavior.
    [int]$ScreenPercentage = 100,
    # Multiplies the LOD distance set in AStratumInstancedMesh. No effect on Nanite. Has to be set before the map loads.
    [double]$LODScale = 1,
    # Measure only the views whose name starts with this, for example 02 or 04+11
    [string]$OnlyView = "",
    # Measure every view again without some actors, to see what they cost: Haze_Mist+Grown_Below,Grown_Hanging are two more per view
    [string]$Hide = "",
    # Label of a light sphere: the state of the world is as if the player had come this far, blinds open for example
    [string]$Start = "",
    # Picture settings of the menu, all others as they are at the first start: "(Shadows=Low,Particles=Medium,bDust=False,Distance=Low)". "Light and reflections" (RayDetail) is none of them and would be ignored: give its values from StratumGraphics::SetRays with -Cmds
    [string]$Picture = "",
    # Turn all cameras by this many degrees
    [int]$Yaw = 0,
    # With the lamp of the player in every view. Needed for everything that changes what throws shadows
    [switch]$Lamp,
    # Label of a mover that goes to its end first. The views 620 to 631 need Carrier_Rise, without it they look into an empty hall
    [string]$Send = "",
    # Write the GPU time of every pass to the log
    [switch]$Profile,
    # The first run of an option compiles shaders and can need more
    [int]$TimeoutSeconds = 300
)

$Root = Split-Path $PSScriptRoot
$EngineRoot = if ($env:UE_ROOT) { $env:UE_ROOT } else { "E:\Epic Games\UE_5.9" }
$Editor = "$EngineRoot\Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
if (-not $Label) { $Label = "${Option}_$View" }
if (-not $Width) { $Width = if ($View -eq "Stereo") { 6080 } else { 3840 } }
if (-not $Height) { $Height = if ($View -eq "Stereo") { 3040 } else { 2160 } }

# The benchmark runs with the flat body, which sets its own edge smoothing. VR uses the value from the config
if ($View -eq "Stereo") { $Cmds = (@("r.MSAACount 2", $Cmds) | Where-Object { $_ }) -join "," }

if ($Option -eq "Rays" -and $View -eq "Stereo") { throw "Ray tracing is only for the flat screen" }
$Renderer = [ordered]@{ "vr.InstancedStereo" = "True" }
if ($Option -eq "Rays") {
    # Everything comes from its own config
} elseif ($Option -eq "A") {
    $Renderer["r.ForwardShading"] = "True"
    $Renderer["r.AntiAliasingMethod"] = "3"
    $Renderer["r.MSAACount"] = "2"
    $Renderer["r.DynamicGlobalIlluminationMethod"] = "0"
    $Renderer["r.ReflectionMethod"] = "0"
    $Renderer["r.Shadow.Virtual.Enable"] = "0"
    $Renderer["r.RayTracing"] = "False"
} else {
    $Renderer["r.ForwardShading"] = "False"
    $Renderer["r.AntiAliasingMethod"] = "4"
    $Renderer["r.DynamicGlobalIlluminationMethod"] = "1"
    $Renderer["r.ReflectionMethod"] = "1"
    $Renderer["r.Shadow.Virtual.Enable"] = "1"
    $Renderer["r.RayTracing"] = "True"
    $Renderer["r.DefaultFeature.AmbientOcclusion"] = "True"
    $Renderer["r.Nanite.ForceEnableMeshes"] = "1"
}
foreach ($Pair in ($Set -split "," | Where-Object { $_ })) { $Renderer[$Pair.Split("=")[0].Trim()] = $Pair.Split("=")[1].Trim() }
$Overrides = ($Renderer.GetEnumerator() | ForEach-Object { "[/Script/Engine.RendererSettings]:$($_.Key)=$($_.Value)" }) -join ","

$Csv = "$Root\Saved\Benchmarks\$Label.csv"
$Log = "$Root\Saved\Logs\Bench_$Label.log"
$Started = Get-Date

$Arguments = @(
    "`"$Root\Stratum.uproject`"", "/Game/Stratum/Maps/$Map", "-game", "-windowed", "-ForceRes", "-WinX=2600", "-WinY=60", "-ResX=$Width", "-ResY=$Height",
    "-StratumBench=$Label", "-StratumPawn=Flat", "-ini:Engine:$Overrides", "-log=Bench_$Label.log", "-nosound", "-unattended", "-nosplash"
)
$Variables = @("[ConsoleVariables]:foliage.LODDistanceScale=$($LODScale.ToString([cultureinfo]::InvariantCulture))")
if ($View -eq "Stereo") {
    $Arguments += "-emulatestereo"
    $Variables += "[ConsoleVariables]:r.StereoEmulationFOV=100"
} else {
    $Arguments += "-nohmd"
}
$Arguments += "-ini:Engine:$($Variables -join ',')"
if ($Option -eq "Rays") { $Arguments += "-CustomConfig=RayTracing" }
if ($OnlyView) { $Arguments += "-StratumBenchView=$OnlyView" }
if ($Start) { $Arguments += "-StratumStart=$Start" }
if ($Hide) { $Arguments += "-StratumBenchHide=$Hide" }
if ($Lamp) { $Arguments += "-StratumBenchLamp" }
if ($Send) { $Arguments += "-StratumBenchSend=$Send" }
if ($Profile) { $Arguments += "-StratumBenchProfile" }
if ($Picture) { $Arguments += "-StratumPicture=$Picture" }
if ($Yaw) { $Arguments += "-StratumBenchYaw=$Yaw" }
# Quality is always set explicitly. UE saves it on exit, so the settings file is restored after the run.
$AllCmds = @("sg.ShadowQuality 3", "sg.GlobalIlluminationQuality 3", "sg.ReflectionQuality 3", "r.ScreenPercentage $ScreenPercentage")
# The benchmark uses the flat pawn, so this repeats what AStratumVRCharacter sets
if ($View -eq "Stereo" -and $Option -eq "A") { $AllCmds += "r.VRS.Enable 1", "r.VRS.ContrastAdaptiveShading 0", "xr.VRS.FoveationLevel 2" }
$AllCmds += @($Cmds | Where-Object { $_ })
$Arguments += "-ExecCmds=`"$($AllCmds -join ', ')`""

$Settings = "$Root\Saved\Config\WindowsEditor\GameUserSettings.ini"
$SavedSettings = if (Test-Path $Settings) { [IO.File]::ReadAllBytes($Settings) }

$Process = Start-Process -FilePath $Editor -ArgumentList $Arguments -PassThru -WindowStyle Hidden
$Finished = $Process.WaitForExit($TimeoutSeconds * 1000)
if (-not $Finished) { Stop-Process -Id $Process.Id; $Process.WaitForExit() }
if ($SavedSettings) { [IO.File]::WriteAllBytes($Settings, $SavedSettings) }
if (-not $Finished) {
    Write-Output "TIMEOUT after $TimeoutSeconds s, see $Log"
    exit 1
}
if (-not (Test-Path $Csv) -or (Get-Item $Csv).LastWriteTime -lt $Started) {
    Write-Output "No results, see $Log"
    exit 1
}
Write-Output "$Label (${Width}x$Height at $ScreenPercentage%), $([int]((Get-Date) - $Started).TotalSeconds) s"
Get-Content $Csv
