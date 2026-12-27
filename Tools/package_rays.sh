#!/bin/bash
# Packages the second build, the one with ray tracing for the flat screen, into Saved/StagedBuilds/Windows/RayTracing (Git Bash, editor closed). Run Tools/package.sh first: it compiles the program,
# which is the same for both, and it empties the folder around this one. Stratum.exe finds the second build there and starts it from the menu, see Source/Stratum/Core/StratumRayTracing.h.
# An installed engine can't compile a target with settings of its own. So this makes a second project in Saved/RaysProject: folders that point to the ones of this project, and a copy of
# Config with Config/Custom/RayTracing on top. All shaders are compiled again, so the first run takes long.
#   Tools/package_rays.sh [Development|Shipping] [folder it goes to]
cd "$(dirname "$0")/.."
kind="${1:-Development}"
cook="-cook"; [ "$kind" = Shipping ] && cook="-skipcook -nodebuginfo"          # Tools/release.sh takes what was cooked before, as for the first build
game="${2:-$PWD/Saved/StagedBuilds/Windows}"
engine="$(cygpath -w "${UE_ROOT:-/e/Epic Games/UE_5.9}")"
twin="$PWD/Saved/RaysProject"
stage="$PWD/Saved/StagedRays"
log="Saved/Logs/package_rays.log"
[ -f "$game/Stratum.exe" ] || { echo "run Tools/package.sh first"; exit 1; }

mkdir -p "$twin/Config" "$stage"
cp Stratum.uproject "$twin/"
cp Config/*.ini "$twin/Config/"
{ echo; cat Config/Custom/RayTracing/DefaultEngine.ini; } >> "$twin/Config/DefaultEngine.ini"          # what comes later wins
for folder in Content Source Plugins Build Binaries; do
	if [ -d "$folder" ] && [ ! -e "$twin/$folder" ]; then
		powershell.exe -NoProfile -Command "New-Item -ItemType Junction -Path '$(cygpath -w "$twin/$folder")' -Target '$(cygpath -w "$PWD/$folder")'" > /dev/null || exit 1
	fi
done

timeout "${LIMIT:-3500}" powershell.exe -NoProfile -ExecutionPolicy Bypass -Command \
	"& '$engine\\Engine\\Build\\BatchFiles\\RunUAT.bat' BuildCookRun \"-project=$(cygpath -w "$twin/Stratum.uproject")\" -target=Stratum -platform=Win64 -clientconfig=$kind -skipbuild $cook -stage -pak -skipbuildeditor -nop4 -utf8output -unattended \"-stagingdirectory=$(cygpath -w "$stage")\"; exit \$LASTEXITCODE" > "$log" 2>&1
code=$?
echo "exit code $code"
grep -aE "(Error|ERROR): |BUILD (SUCCESSFUL|FAILED)|Success - |Failure - " "$log" | sort | uniq -c | sort -rn | head -20
[ $code = 0 ] && [ -d "$stage/Windows/Stratum" ] || exit 1
# Only what this script has put there itself
if [ -d "$game/RayTracing" ]; then mv "$game/RayTracing" "$PWD/Saved/StagedRays_old_$(date +%s)"; fi
mv "$stage/Windows" "$game/RayTracing"
Tools/write_version.sh "$game/RayTracing" "${VERSION:-development}"
ls "$game/RayTracing"
