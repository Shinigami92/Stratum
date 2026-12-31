#!/bin/bash
# Makes the download for players (Git Bash, editor closed), after Tools/package.sh: Tools/release.sh <version>, for example 0.1.0
# A Shipping build of the content that package.sh has cooked, without debug files, with one file to start on the screen and one for VR.
# Result: Saved/Release/Stratum-<version>.zip, with the second build for ray tracing in it. GitHub allows less than 2 GiB per file of a release.
cd "$(dirname "$0")/.."
version="${1:?Tools/release.sh <version>}"
project="$(cygpath -w "$PWD/Stratum.uproject")"
engine="$(cygpath -w "${UE_ROOT:-/e/Epic Games/UE_5.9}")"
out="$PWD/Saved/Release/$version"
stage="$out/Windows"
zip="$PWD/Saved/Release/Stratum-$version.zip"
if [ -e "$out" ] || [ -e "$zip" ]; then echo "Saved/Release already has $version, move it away or take another number"; exit 1; fi
[ -d Saved/Cooked/Windows ] || { echo "run Tools/package.sh first"; exit 1; }
mkdir -p "$out"
timeout "${LIMIT:-1500}" powershell.exe -NoProfile -ExecutionPolicy Bypass -Command \
	"& '$engine\\Engine\\Build\\BatchFiles\\RunUAT.bat' BuildCookRun \"-project=$project\" -platform=Win64 -clientconfig=Shipping -build -skipcook -stage -pak -prereqs -nodebuginfo -skipbuildeditor -nop4 -utf8output -unattended \"-stagingdirectory=$(cygpath -w "$out")\"; exit \$LASTEXITCODE" > Saved/Logs/release.log 2>&1
code=$?
grep -aE "(Error|ERROR): |BUILD (SUCCESSFUL|FAILED)" Saved/Logs/release.log | sort | uniq -c | sort -rn | head -20
if [ $code != 0 ] || [ ! -f "$stage/Stratum.exe" ]; then echo "packaging failed, exit code $code"; exit 1; fi

# The second build, if Tools/package_rays.sh has cooked it. Stratum.exe starts it from the menu, both use the same settings and saves
if [ -d Saved/RaysProject/Saved/Cooked/Windows ]; then
	VERSION="$version" Tools/package_rays.sh Shipping "$stage" || exit 1
	python Tools/check_redist.py "$stage/RayTracing/Manifest_UFSFiles_Win64.txt" || exit 1
else
	echo "without ray tracing, see Tools/package_rays.sh"
fi

# Plugins that Epic does not allow to give away. They belong into Stratum.uproject with "TargetAllowList": ["Editor"]
python Tools/check_redist.py "$stage/Manifest_UFSFiles_Win64.txt" || exit 1

# Without -nohmd the game would start SteamVR for everybody who has it
printf '@echo off\r\nstart "" "%%~dp0Stratum.exe" -nohmd %%*\r\n' > "$stage/Stratum on screen.bat"
printf '@echo off\r\nstart "" "%%~dp0Stratum.exe" -vr %%*\r\n' > "$stage/Stratum in VR.bat"
cp LICENSE.md "$stage/LICENSE.txt"
Tools/write_version.sh "$stage" "$version"

# One file for everything, so nobody has to put folders together
python - "$(cygpath -m "$stage")" "$(cygpath -m "$zip")" "Stratum-$version" <<'P'
import pathlib, sys, zipfile
stage, target, top = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]), sys.argv[3]
files = sorted(p for p in stage.rglob('*') if p.is_file() and p.suffix != '.pdb' and not p.name.startswith('Manifest_'))
with zipfile.ZipFile(target, 'w', zipfile.ZIP_DEFLATED, compresslevel=6) as z:
    for f in files:
        # The content is compressed already
        z.write(f, f'{top}/{f.relative_to(stage).as_posix()}', zipfile.ZIP_STORED if f.suffix in ('.ucas', '.pak') else None)
    rays = sum(i.compress_size for i in z.infolist() if i.filename.startswith(f'{top}/RayTracing/'))
size = target.stat().st_size
print(f'{target.name}: {len(files)} files, {size / 2**30:.2f} GiB, {rays / 2**30:.2f} of it for ray tracing')
if size >= 2**31:
    sys.exit('GitHub does not take a file of 2 GiB or more')
P
