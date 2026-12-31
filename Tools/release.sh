#!/bin/bash
# Makes the download for players (Git Bash, editor closed), after Tools/package.sh: Tools/release.sh <version>, for example 0.1.0
# A Shipping build of the content that package.sh has cooked, without debug files, with one file to start on the screen and one for VR.
# Result: Saved/Release/Stratum-<version>.zip and Stratum-<version>-ray-tracing.zip. GitHub allows less than 2 GiB per file of a release.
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

# Ray tracing has a file of its own: both together have 1.99 GiB in 0.2.0, just below the limit of GitHub, and not everybody has a card for it. Its folder belongs beside Stratum.exe
python - "$(cygpath -m "$stage")" "$(cygpath -m "$zip")" "Stratum-$version" <<'P'
import pathlib, sys, zipfile
stage, target, top = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]), sys.argv[3]
files = sorted(p for p in stage.rglob('*') if p.is_file() and p.suffix != '.pdb' and not p.name.startswith('Manifest_'))
rays = [f for f in files if f.relative_to(stage).parts[0] == 'RayTracing']
large = False
for path, some, folder in ((target, [f for f in files if f not in set(rays)], f'{top}/'), (target.with_name(f'{top}-ray-tracing.zip'), rays, '')):
    if not some:
        continue
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for f in some:
            # The content is compressed already
            z.write(f, f'{folder}{f.relative_to(stage).as_posix()}', zipfile.ZIP_STORED if f.suffix in ('.ucas', '.pak') else None)
    size = path.stat().st_size / 2**30
    large |= size >= 2
    print(f'{path.name}: {len(some)} files, {size:.2f} GiB')
sys.exit(large)
P
