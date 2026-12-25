#!/bin/bash
# Records what can be heard at places of the demo and prints how loud and how bright it is (Git Bash). Runs in real time, about 1 minute.
# Plays quietly through the speakers. VOLUME=1 is the full volume. Recordings: Saved/BouncedWavFiles
cd "$(dirname "$0")/.."
root="$(cygpath -m "$PWD")"
play() {
	MSYS_NO_PATHCONV=1 timeout 200 "${UE_ROOT:-/e/Epic Games/UE_5.9}/Engine/Binaries/Win64/UnrealEditor-Cmd.exe" "$root/Stratum.uproject" /Game/Stratum/Maps/L_Demo -game -nohmd -windowed -WinX="${WINX:-2600}" -WinY="${WINY:-60}" \
		-ResX=640 -ResY=360 -ForceRes -StratumPawn=Flat -StratumRoute="Sound_$1" -StratumRoutePart="$1" -StratumRouteFile=Tools/sound_checks.txt -StratumNoSave -unattended -nosplash \
		"-ini:GameUserSettings:[/Script/Stratum.StratumUserSettings]:MasterVolume=${VOLUME:-0.3}" "-ini:Engine:[Audio]:UnfocusedVolumeMultiplier=1.0" -log="Sound_$1.log" > /dev/null 2>&1
	echo "exit code $?"
	grep -E "FAIL|RESULT" "Saved/RouteTests/Sound_$1.txt"
	grep -E "LogAudio.*(Error|Warning)|LogStratum: Warning" "Saved/Logs/Sound_$1.log" | cut -c1-200 | sort | uniq -c | head
}
play 1 & play 2 & wait
python Tools/measure_sound.py "${VOLUME:-0.3}" Saved/BouncedWavFiles/Sound_1 Saved/BouncedWavFiles/Sound_2
