#!/bin/bash
# Records what can be heard at places of L_Strata and prints how loud and how bright it is (Git Bash). Runs in real time, about 20 seconds per place, four games at once.
#   Tools/run_sound_check.sh [label] [place+place]      places are the loops in Tools/sound_checks_strata.txt, written by Tools/make_sound_checks.py
# Plays quietly through the speakers, or the headset if that is the output of the PC. VOLUME=1 is the full volume. Recordings: Saved/BouncedWavFiles/<label>_<place>
cd "$(dirname "$0")/.."
root="$(cygpath -m "$PWD")"
source Tools/windows.sh
label="${1:-Sound}"; only="${2:-all}"; file="${FILE:-Tools/sound_checks_strata.txt}"
play() {
	name="${label}_$2"
	MSYS_NO_PATHCONV=1 timeout 240 "${UE_ROOT:-/e/Epic Games/UE_5.9}/Engine/Binaries/Win64/UnrealEditor-Cmd.exe" "$root/Stratum.uproject" "/Game/Stratum/Maps/${MAP:-L_Strata}" -game -nohmd -windowed -WinX="${WINX:-2600}" -WinY="${WINY:-60}" \
		-ResX=640 -ResY=360 -ForceRes -StratumPawn=Flat -StratumRoute="$name" -StratumRoutePart="$1" -StratumRouteFile="$file" -StratumStart="$3" -StratumNoSave -StratumNoEnding -unattended -nosplash \
		"-ini:GameUserSettings:[/Script/Stratum.StratumUserSettings]:FlatVolumes=(Master=${VOLUME:-0.3})" "-ini:Engine:[Audio]:UnfocusedVolumeMultiplier=1.0" -log="$name.log" > /dev/null 2>&1
	code=$?
	echo "$(grep -hE "FAIL|RESULT" "Saved/RouteTests/$name.txt" | tr '\n' ' ') exit code $code"
	grep -E "LogAudio.*(Error|Warning)|LogStratum: Warning" "Saved/Logs/$name.log" | cut -c1-200 | sort | uniq -c | head -5
}
part=0; place=; folders=()
while read -r -a w; do
	[ "${w[0]} ${w[1]}" = "# loop" ] && place="${w[2]}"
	[ "${w[0]} ${w[1]}" = "# from" ] && sphere="${w[2]}"
	[ "${w[0]}" = part ] || continue
	part=$((part + 1))
	[ "$only" = all ] || [[ "+$only+" == *"+$place+"* ]] || continue
	while [ "$(jobs -rp | wc -l)" -ge "${JOBS:-4}" ]; do wait -n; done
	next_window
	play "$part" "$place" "$sphere" < /dev/null &
	window_taken $!
	folders+=("Saved/BouncedWavFiles/${label}_$place")
done < <(tr -d '\r' < "$file")
wait
python Tools/measure_sound.py "${VOLUME:-0.3}" "${folders[@]}"
