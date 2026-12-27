#!/bin/bash
# Packages the game for Windows into Saved/StagedBuilds/Windows (Git Bash, editor closed). The first run takes longer, because all shaders are compiled.
cd "$(dirname "$0")/.."
project="$(cygpath -w "$PWD/Stratum.uproject")"
engine="$(cygpath -w "${UE_ROOT:-/e/Epic Games/UE_5.9}")"
log="Saved/Logs/package.log"
# Staging empties the whole folder first, also RayTracing in it. Files of a running game can't be deleted, so it would stop halfway
running="$(powershell.exe -NoProfile -Command "@(Get-Process Stratum* -ErrorAction SilentlyContinue | Where-Object { \$_.Path -like '*\\Saved\\StagedBuilds\\Windows\\*' }).Count" | tr -d '\r')"
[ "${running:-0}" = 0 ] || { echo "$running packaged games run in Saved/StagedBuilds/Windows, end them first"; exit 1; }
timeout "${LIMIT:-1500}" powershell.exe -NoProfile -ExecutionPolicy Bypass -Command \
	"& '$engine\\Engine\\Build\\BatchFiles\\RunUAT.bat' BuildCookRun \"-project=$project\" -platform=Win64 -clientconfig=${1:-Development} -build -cook -stage -pak -skipbuildeditor -nop4 -utf8output -unattended; exit \$LASTEXITCODE" > "$log" 2>&1
code=$?
echo "exit code $code"
grep -aE "(Error|ERROR): |BUILD (SUCCESSFUL|FAILED)|Success - |Failure - " "$log" | sort | uniq -c | sort -rn | head -20
[ $code = 0 ] && Tools/write_version.sh Saved/StagedBuilds/Windows development
exit $code
