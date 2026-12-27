#!/bin/bash
# Builds L_Strata, the 2-hour world, or parts of it (Git Bash). The editor has to be closed.
#   Tools/strata.sh all                  everything, in the order of the way
#   Tools/strata.sh weights+wheel        only these places, then the connections between all places
#   Tools/strata.sh finish               only the connections, spheres and the route
#   MAP=L_Try Tools/strata.sh weights    into a map of its own, without connections. For trying out
# The kits come first, see docs/spoilers/WORLD_ROUTE.md. All results: Saved/Build_<script>.txt
cd "$(dirname "$0")/.."
what="${1:-all}"; shift
while [ $# -gt 0 ] && [ "${1#-}" = "$1" ]; do what="$what+$1"; shift; done		# places with spaces between them work too
there="$(cd Tools/Editor && python -c "
import os, strata
print('+'.join('place_' + n for n in strata.PLACES if os.path.exists(f'place_{n}.py')))")"
case "$what" in
	all) scripts="build_strata_base+$there" ;;
	finish) scripts="" ;;
	*) scripts="place_${what//+/+place_}" ;;
esac
if [ -n "$MAP" ]; then
	scripts="build_strata_base+$scripts"; set -- "-PlaceMap=$MAP" "$@"
else
	scripts="${scripts:+$scripts+}strata_finish"
fi
LIMIT="${LIMIT:-1500}" LINES_MAX=200 Tools/run_scripts.sh "$scripts" "$@" > Saved/strata_build.log
grep -vE "REBUILD [a-z_]+: " Saved/strata_build.log
python - "$scripts" <<'P'
import ast, pathlib, sys
for name in sys.argv[1].split('+'):
    path = pathlib.Path(f'Saved/Build_{name}.txt')
    if f'REBUILD {name}: ' not in pathlib.Path('Saved/strata_build.log').read_text(encoding='utf-8', errors='replace'):
        print(f'{name}: NOT BUILT')
        continue
    r = ast.literal_eval(path.read_text(encoding='utf-8'))
    print(f"{name}: {len(r.get('problems', []))} problems, " + ', '.join(f'{k} {v}' for k, v in r.items() if k in ('actors', 'stale', 'route_lines', 'triangles_lod0', 'joints', 'meters', 'labels not there yet')))
    for text in r.get('problems', [])[:30] + [str(v) for v in r.get('coplanar_faces_left', [])[:8]]:
        print('   ', text[:300])
P
