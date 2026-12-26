# Where the windows of several games at the same time go: beside each other on the second screen, so that one can watch all of them. For the other scripts: `source Tools/windows.sh`
# Before a game starts: `next_window`, sets WINX and WINY. Right after `... &`: `window_taken $!`. From the fifth game on they overlap a little.
# FIRST_X, FIRST_Y: the corner of the first one. WINX or WINY from outside: everything goes there, as before.
[ -n "$WINX$WINY" ] && window_fixed=1
window_games=()

next_window() {
	local n=0
	[ "$window_fixed" = 1 ] && return
	while [ -n "${window_games[n]}" ] && kill -0 "${window_games[n]}" 2>/dev/null; do n=$((n + 1)); done
	window=$n
	WINX=$((${FIRST_X:-2620} + n % 2 * 1000 + n / 4 * 60)); WINY=$((${FIRST_Y:-60} + n / 2 % 2 * 620 + n / 4 * 60))
}

window_taken() {
	[ "$window_fixed" = 1 ] || window_games[window]=$1
}
