#!/bin/bash
# Packages the second build, the one with ray tracing for the flat screen, into Saved/StagedBuilds/Windows/RayTracing (Git Bash, editor closed). Run Tools/package.sh first: it empties the folder around it.
# Same project, other settings: Config/Custom/RayTracing. Stratum.exe finds it there and starts it from the menu, see Source/Stratum/Core/StratumRayTracing.h. All shaders are compiled again, so the first run takes long.
#   Tools/package_rays.sh [Development|Shipping]
cd "$(dirname "$0")/.."
project="$(cygpath -w "$PWD/Stratum.uproject")"
engine="$(cygpath -w "${UE_ROOT:-/e/Epic Games/UE_5.9}")"
game="$PWD/Saved/StagedBuilds/Windows"
stage="$PWD/Saved/StagedRays"
log="Saved/Logs/package_rays.log"
[ -f "$game/Stratum.exe" ] || { echo "run Tools/package.sh first"; exit 1; }
timeout "${LIMIT:-3500}" powershell.exe -NoProfile -ExecutionPolicy Bypass -Command \
	"& '$engine\\Engine\\Build\\BatchFiles\\RunUAT.bat' BuildCookRun \"-project=$project\" -target=StratumRayTracing -platform=Win64 -clientconfig=${1:-Development} -build -cook -stage -pak -skipbuildeditor -nop4 -utf8output -unattended \"-CookOutputDir=$(cygpath -w "$PWD/Saved/CookedRays/Windows")\" \"-AdditionalCookerOptions=-CustomConfig=RayTracing\" \"-stagingdirectory=$(cygpath -w "$stage")\"; exit \$LASTEXITCODE" > "$log" 2>&1
code=$?
echo "exit code $code"
grep -aE "(Error|ERROR): |BUILD (SUCCESSFUL|FAILED)|Success - |Failure - " "$log" | sort | uniq -c | sort -rn | head -20
[ $code = 0 ] && [ -d "$stage/Windows/Stratum" ] || exit 1
# Only what this script has put there itself
if [ -d "$game/RayTracing" ]; then mv "$game/RayTracing" "$PWD/Saved/StagedRays_old_$(date +%s)"; fi
mv "$stage/Windows" "$game/RayTracing"
Tools/write_version.sh "$game/RayTracing" development
ls "$game/RayTracing"
