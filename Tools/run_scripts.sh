#!/bin/bash
# Runs editor scripts from Tools/Editor headless: Tools/run_scripts.sh build_kit_demo+build_demo [more editor arguments]
# Git Bash. The editor has to be closed. Prints the results and all errors.
cd "$(dirname "$0")/.."
root="$(cygpath -m "$PWD")"
scripts="$1"; shift
# A kit writes its materials from scratch. After that they have to learn again how to read the light that bounces
[[ "$scripts" =~ build_(kit|surfaces|textures|effects) && "$scripts" != *build_bounce* ]] && scripts="$scripts+build_bounce"
log="Rebuild_${scripts//+/_}.log"     # one per call, so independent scripts can run at the same time
[ ${#log} -gt 120 ] && log="${log:0:100}_${#log}.log"     # Windows allows 260 characters for the whole path
# Whoever sits at the PC keeps the main monitor
powershell.exe -NoProfile -ExecutionPolicy Bypass -File Tools/second_screen.ps1 -Seconds 60 > /dev/null 2>&1 &
timeout "${LIMIT:-600}" "${UE_ROOT:-/e/Epic Games/UE_5.9}/Engine/Binaries/Win64/UnrealEditor-Cmd.exe" "$root/Stratum.uproject" \
	-ExecutePythonScript="$root/Tools/Editor/run.py" -Scripts="$scripts" "$@" -unattended -nosplash -nosound -log="$log" > /dev/null 2>&1
echo "exit code $?"
grep -E "REBUILD|Error:|Traceback|File \"|^    |Warning: .*(Python|Stratum)" "Saved/Logs/$log" | grep -vE "LogAutomationTest|CrashGUID" | cut -c1-3000 | head -${LINES_MAX:-60}
