#!/bin/bash
# Kits first, then places, then walks them (Git Bash). The editor has to be closed.
#   Tools/build_some.sh <label> kit+kit place+place      label - builds without walking, kits - for none
# WALK=place+place walks others than the built ones. Everything is compiled once before, so one broken script does not cost a whole run.
cd "$(dirname "$0")/.."
label="$1"; kits="$2"; places="$3"
for name in $([ "$kits" != - ] && echo "${kits//+/ }") $(for p in ${places//+/ }; do echo "place_$p"; done); do
	python -m py_compile "Tools/Editor/$name.py" && grep -q "RESULT" "Tools/Editor/$name.py" || { echo "BROKEN or not finished: $name"; exit 1; }
done
if [ "$kits" != - ]; then
	LIMIT=1500 Tools/run_scripts.sh "$kits" > Saved/kits.log 2>&1
	grep -E "exit code|Traceback|Error|REBUILD" Saved/kits.log | grep -v 8000 | cut -c1-160
fi
built="$(LIMIT=1500 Tools/strata.sh "$places" | grep -v 8000 | cut -c1-600)"; echo "$built"
grep -q "NOT BUILT" <<< "$built" && { echo "BROKEN, nothing is walked"; exit 1; }
[ "$label" = - ] && exit
LIMIT=700 JOBS="${JOBS:-3}" Tools/run_strata.sh "$label" "${WALK:-$places}" > "Saved/$label.txt" 2>&1
grep "FAIL\|RESULT\|no new" "Saved/$label.txt" | cut -c1-230 | head -60
walked="${WALK:-$places}"; for p in ${walked//+/ }; do Tools/sheet.sh "Saved/RouteTests/${label}_Flat_$p" "Saved/Sheets/${p}_$label.png" 3 640 360 0 27 > /dev/null 2>&1; done
