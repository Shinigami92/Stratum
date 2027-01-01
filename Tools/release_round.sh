#!/bin/bash
# Makes the download of a release and tests it shortly (Git Bash, editor closed): Tools/release_round.sh <version>, for example 0.2.2
# The whole way to a release, with what comes before and after this script, is in docs/RELEASE.md.
#   Compiles, packages, makes the zip file, unpacks it and plays what needs this PC: both .bat files, a few places with pictures, ray tracing, saves of older versions.
#   It never publishes anything: at the end it prints the commands for it. All other tests are played on GitHub's machines, with the zip file itself (.github/workflows/test-release.yml).
# Everything runs with a low priority, so the PC stays usable. To stop it at any time: powershell -ExecutionPolicy Bypass -File Tools/stop_release_round.ps1
# Results: Saved/Round/<version>_<time>. If anything fails, the download goes to Saved/trash, so that nobody publishes it by accident.
[ "$ROUND_IS_NICE" ] || ROUND_IS_NICE=1 exec nice -n 8 "$BASH" "$0" "$@"
cd "$(dirname "$0")/.."
version="${1:?Tools/release_round.sh <version>}"
round="Saved/Round/${version}_$(date +%m%d_%H%M)"
zip="Saved/Release/Stratum-$version.zip"
notes="Saved/Release/notes-$version.md"
began="$(date +%s)"

stop() { echo "$*"; exit 1; }
say() { printf '%3d min  %s\n' $((($(date +%s) - began) / 60)) "$*" | tee -a "$round/summary.txt"; }
not_ready() {
	say "NOT READY: $*"
	trash="Saved/trash/release_${version}_$(date +%m%d_%H%M)"
	mkdir -p "$trash"
	for made in "$zip" "Saved/Release/$version"; do [ -e "$made" ] && mv "$made" "$trash/"; done
	exit 1
}

[[ "$version" =~ ^[0-9]+\.[0-9]+\.[0-9]+ ]] || stop "a version looks like 0.2.2"
if [ -e "$zip" ] || [ -e "Saved/Release/$version" ]; then stop "Saved/Release already has $version, move it to Saved/trash or take another number"; fi
[ -z "$(git status --porcelain -- Source Config Content Stratum.uproject)" ] || stop "commit Source, Config and Content first: the commit is written into the game"
running="$(tasklist | grep -iE '^(UnrealEditor|Stratum)' | awk '{print $1}' | sort -u | tr '\n' ' ')"
[ -z "$running" ] || stop "end these first: $running"
mkdir -p "$round"
commit="$(git rev-parse HEAD)"
say "$version from $(git log -1 --format='%h %s')"

# Tests that need a graphics card and long. They belong to the change, see the table in CONTRIBUTING.md. Here it only says which ones to think of
last="$(git describe --tags --abbrev=0 --match 'v*' 2>/dev/null)"
changed="$(git diff --name-only "${last:-HEAD}" HEAD)"
hint() { if grep -qE "$1" <<< "$changed"; then say "changed since $last, was it tested? $2"; fi; }
hint '^Source/Stratum/UI/|^Content/Localization/' "the menu: Tools/run_menu_test.sh, also with CULTURE=de"
hint '^Source/Stratum/(Player|Interaction|Mechanisms|World)/' "hands, controls, mechanisms: RENDER=0 Tools/test_level.sh"
hint '^Content/Stratum/|^Config/' "costs to draw: the benchmark for players against the hardest spots, see docs/DESIGN.md"

Tools/build.sh > "$round/build.log" 2>&1
grep -q "Result: Succeeded" "$round/build.log" || not_ready "the editor target does not compile, see $round/build.log"
say "compiled"
{ Tools/package.sh && Tools/package_rays.sh; } > "$round/package.log" 2>&1 || not_ready "packaging, see $round/package.log"
say "packaged"
Tools/release.sh "$version" > "$round/release.log" 2>&1 || not_ready "the download, see $round/release.log"
say "$(grep GiB "$round/release.log" | tail -1 | tr -d '\r')"
grep -q "^$version $commit" "Saved/Release/$version/Windows/Stratum/version.txt" || not_ready "the download is not from $commit"

# As a player gets it. Python and not tar, which is another program in every shell
python -c "import sys, zipfile; zipfile.ZipFile(sys.argv[1]).extractall(sys.argv[2])" "$zip" "$round/zip" || not_ready "unpacking the download"
[ "$(tr -d '\r' < "$round/zip/Stratum-$version/Stratum in VR.bat" | tail -1)" = 'start "" "%~dp0Stratum.exe" -vr %*' ] || not_ready "the file that starts VR"
python Tools/packaged_tests.py "$round/zip/Stratum-$version" "$round/player" zip "${JOBS:-4}" Saved/Release/saves > "$round/zip.log" 2>&1
code=$?
while read -r line; do say "$line"; done < <(grep -E ' ok$|only passed|^FAILED|^warning| tests in |threads,' "$round/zip.log" | tr -d '\r')
[ $code = 0 ] || not_ready "the unpacked download, see $round/zip.log"

hash="$(sha256sum "$zip" | cut -d' ' -f1)"
mkdir -p "Saved/Release/saves/$version" && cp "$round/player/made/"*.sav "Saved/Release/saves/$version/"        # the next version has to load them
if [ -f "$notes" ]; then
	text="$(grep -v "^SHA-256 of \`Stratum-$version.zip\`" "$notes")"
	printf '%s\n\nSHA-256 of `Stratum-%s.zip`: `%s`\n' "$text" "$version" "$hash" > "$notes"
else
	say "there are no notes yet: $notes. Write them, with this line at the end: SHA-256 of \`Stratum-$version.zip\`: \`$hash\`"
fi
here="$(cygpath -m "$PWD")"
say "READY for the tests on GitHub: $zip, $hash"
cat <<T

For the user, one after the other. First the commit, then the download as a draft that nobody else can see, then the tests:
  git push
  gh release create v$version "$here/$zip" --draft --target $commit --title "Stratum $version" --notes-file "$here/$notes"
  gh workflow run test-release.yml -f tag=v$version
Only when those tests are green:
  gh release edit v$version --draft=false --latest
T
