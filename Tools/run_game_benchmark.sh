#!/bin/bash
# The benchmark of the menu, played the way a player gets it (Git Bash, editor closed), then the game ends. About a minute and a half.
#   Tools/run_game_benchmark.sh <label> [more arguments]
# PAWN (Flat, or VR without a headset: the same flight, but it counts like in one), RESX and RESY (2560x1440), RAYS=1 with ray tracing, STAGE=Saved/StagedBuilds/Windows for a packaged game.
# CHECK=1 tests the way of a player instead: stops the flight, starts it again from the page, waits for the result and goes back to the game. Pictures in Saved/MenuTest.
# Prints the table that also lies in Saved/Benchmarks/Game_<time>.csv. Uses the settings of the menu, and its page shows this result afterwards.
cd "$(dirname "$0")/.."
root="$(cygpath -m "$PWD")"
label="GameBench_${1:-1}"; shift
if [ -n "$STAGE" ]; then
	program=("$STAGE/Stratum/Binaries/Win64/Stratum.exe"); logs="$STAGE/Stratum/Saved/Logs"
else
	program=("${UE_ROOT:-/e/Epic Games/UE_5.9}/Engine/Binaries/Win64/UnrealEditor-Cmd.exe" "$root/Stratum.uproject"); logs="Saved/Logs"
	set -- -game ${RAYS:+-CustomConfig=RayTracing} "$@"
fi
map=/Game/Stratum/Maps/L_Benchmark; end=(-StratumBenchmarkQuit)
[ -z "$CHECK" ] || end=(-StratumMenuTest -StratumMenuTestQuit -StratumNoSave)
[ -z "$CHECK" ] || [ -n "$STAGE" ] || map="$map?From=/Game/Stratum/Maps/L_Test"      # only the world is in the package
MSYS_NO_PATHCONV=1 timeout "${LIMIT:-400}" "${program[@]}" "$map" -nohmd -windowed -WinX="${WINX:-2600}" -WinY="${WINY:-60}" -ResX="${RESX:-2560}" -ResY="${RESY:-1440}" -ForceRes \
	-StratumPawn="${PAWN:-Flat}" "${end[@]}" -log="$label.log" -nosound -unattended -nosplash "$@" > /dev/null 2>&1
echo "exit code $?"
grep -hE "Benchmark:|MenuTest: |Error:|Fatal|Ensure|LogStratum: Warning" "$logs/$label.log" | sed 's/^\[[^]]*\]\[[^]]*\]//; s/LogStratum: Display: Benchmark: //' | awk '!seen[$0]++' | cut -c1-240 | head -30
