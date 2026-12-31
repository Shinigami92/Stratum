#!/bin/bash
# Builds all kits of L_Strata from nothing, in the order in which they need each other (Git Bash). The editor has to be closed. Then come the places: Tools/strata.sh all
#   Tools/build_kits.sh                    everything, about an hour
#   Tools/build_kits.sh build_kit_dawn     from this kit on, for example after it has failed
# Prints failures only and stops at the first one. All results: Saved/Build_<kit>.txt, the last run of the editor: Saved/build_kits.log
# The order is checked first, in about 20 seconds: python Tools/kit_order.py. CHECK=0 leaves it out
cd "$(dirname "$0")/.."
# Every line is one run of the editor, about ten minutes. LIMIT: seconds after which one is given up
runs=(
	build_textures+build_kit+build_kit_demo+build_surfaces+build_effects+build_sounds
	build_kit_things+build_kit_contact+build_kit_splash+build_kit_loose+build_kit_round+build_kit_growth+build_kit_lamps+build_kit_maglev+build_kit_far+build_kit_controls
	build_kit_builders+build_kit_player+build_kit_giant+build_kit_planet+build_kit_streams
	build_kit_shaft_look+build_kit_rim+build_kit_power+build_kit_crane+build_kit_shaft2+build_kit_shaft3+build_kit_riser+build_kit_fine+build_kit_descent+build_kit_thread+build_kit_cell+build_kit_cord+build_kit_home+build_kit_name+build_kit_weights
	build_kit_wheel+build_kit_wheel_views+build_kit_works+build_kit_works_look+build_kit_walls_shaft+build_kit_walls_iron+build_kit_walls_water+build_kit_walls_sand+build_kit_board+build_kit_outside+build_kit_line
	build_kit_pipes+build_kit_cistern+build_kit_basin+build_kit_drain+build_kit_fans+build_kit_deep+build_kit_seam
	build_kit_dawn+build_kit_stacks+build_kit_mist+build_kit_spiral+build_kit_cable+build_kit_chain
	build_kit_center+build_kit_rise+build_kit_ring+build_kit_outlines
)
from="$1"
if [ -n "$from" ] && ! printf '+%s+\n' "${runs[@]}" | grep -qF "+$from+"; then echo "$from is not in the list"; exit 1; fi
if [ "$CHECK" != 0 ]; then
	order="$(python Tools/kit_order.py)" || { echo "$order"; echo "STOPPED, nothing is built"; exit 1; }
fi
# One of each script that makes sounds, see docs/spoilers/WORLD_ROUTE.md
for name in Drip Fan_Loop Music_Ring; do
	[ -f "Saved/SoundSource/$name.wav" ] || { echo "STOPPED, Saved/SoundSource/$name.wav is missing. Run Tools/make_sounds.py, make_sounds_strata.py and make_music.py first"; exit 1; }
done

for run in "${runs[@]}"; do
	if [ -n "$from" ]; then
		all="+$run+"
		[[ "$all" = *"+$from+"* ]] || continue
		run="$from+${all#*"+$from+"}"; run="${run%+}"; from=
	fi
	LIMIT="${LIMIT:-1800}" LINES_MAX=400 Tools/run_scripts.sh "$run" > Saved/build_kits.log 2>&1
	python - "$run" <<'P' || exit 1
import ast, pathlib, sys
log = pathlib.Path('Saved/build_kits.log').read_text(encoding='utf-8', errors='replace')
for name in sys.argv[1].split('+'):
    if f'REBUILD {name}: ' not in log:
        at = log.find(f'REBUILD {name} FAILED')
        print(log[at:at + 2500] if at >= 0 else 'out of time, see LIMIT' if 'exit code 124' in log else log[-2500:])
        print(f'STOPPED, {name} is NOT BUILT. When it is repaired: Tools/build_kits.sh {name}')
        sys.exit(1)
    result = ast.literal_eval(pathlib.Path(f'Saved/Build_{name}.txt').read_text(encoding='utf-8'))
    problems = result.get('problems', []) if isinstance(result, dict) else []
    for text in problems:
        print(f'{name}: {text[:300]}')
    # build_kit_walls_water.py makes this one later. Everything else is a material that is broken now
    if any(text != 'surface_lib.py wants M_Plaster_Wall, nobody builds it' for text in problems):
        print(f'STOPPED, {name} has problems. When it is repaired: Tools/build_kits.sh {name}')
        sys.exit(1)
P
done
echo "All kits are built"
