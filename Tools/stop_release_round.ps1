# Ends what Tools/release_round.sh has started, and nothing else: its scripts, the packaging and the test games. Nothing of a round is lost that could not be made again.
#   powershell -ExecutionPolicy Bypass -File Tools/stop_release_round.ps1
$root = [regex]::Escape((Split-Path $PSScriptRoot))
$all = Get-CimInstance Win32_Process
$me = @(); $p = $PID
while ($p -and $me -notcontains $p) { $me += $p; $p = ($all | Where-Object ProcessId -eq $p).ParentProcessId }
$scripts = 'release_round\.sh|packaged_tests\.py|Tools/(build|package|package_rays|release)\.sh'
for ($i = 0; $i -lt 4; $i++) {          # again, for what was just being started
	$mine = Get-CimInstance Win32_Process | Where-Object { $me -notcontains $_.ProcessId -and (
		($_.Name -match '^(bash|sh|python|nice|timeout)' -and $_.CommandLine -match $scripts) -or
		($_.Name -match '^(powershell|cmd|dotnet)' -and $_.CommandLine -match 'BuildCookRun|Build\.bat|UnrealBuildTool' -and $_.CommandLine -match $root) -or
		($_.Name -eq 'UnrealEditor-Cmd.exe' -and $_.CommandLine -match $root -and $_.CommandLine -match '-run=Cook') -or
		($_.Name -eq 'UnrealPak.exe' -and $_.CommandLine -match $root) -or
		($_.Name -like 'Stratum*' -and $_.ExecutablePath -match "$root\\Saved\\Round\\")) }
	if (-not $mine) { break }
	$mine | ForEach-Object { '{0} {1}' -f $_.ProcessId, $_.Name; Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
	Start-Sleep -Milliseconds 700
}
'Nothing of the round runs any more. What it has made so far: Saved/Round, and Saved/Release if it got that far'
