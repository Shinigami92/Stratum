#!/bin/bash
# Tells a packaged game which version and commit it is, for its recordings: Tools/write_version.sh <folder with Stratum.exe> <version>. Called by package.sh and release.sh.
cd "$(dirname "$0")/.."
commit="$(git rev-parse HEAD 2>/dev/null || echo "unknown commit")"
# Baking the reflections saves the map again, that doesn't count
[ -n "$(git status --porcelain -- Source Config Content Stratum.uproject ':!Content/Stratum/Maps/L_Strata.umap' 2>/dev/null)" ] && commit="$commit with changes"
echo "$2 $commit" > "$1/Stratum/version.txt"
