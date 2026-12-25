#!/bin/bash
# Compiles a target (Git Bash): Tools/build.sh [StratumEditor|Stratum]. Close the editor before building StratumEditor. Prints errors, warnings and the result.
cd "$(dirname "$0")/.."
project="$(cygpath -w "$PWD/Stratum.uproject")"
engine="$(cygpath -w "${UE_ROOT:-/e/Epic Games/UE_5.9}")"
timeout "${LIMIT:-570}" powershell.exe -NoProfile -ExecutionPolicy Bypass -Command \
	"& '$engine\\Engine\\Build\\BatchFiles\\Build.bat' ${1:-StratumEditor} Win64 Development \"-project=$project\" -waitmutex" > "Saved/Logs/Build_${1:-StratumEditor}.log" 2>&1
# Own files are listed as well, because errors inside engine templates name the caller only in a note
grep -aE "error|warning|Result|Total execution|fatal|Stratum.Source.*\([0-9]+" "Saved/Logs/Build_${1:-StratumEditor}.log" | awk '!seen[$0]++' | cut -c1-420 | head -60
