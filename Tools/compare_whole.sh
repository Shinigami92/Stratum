#!/bin/bash
# Compares the pictures of a whole run with those of the single walks by brightness (Git Bash): Tools/compare_whole.sh <label of the whole run> <label of the single walks>
# 1.00 is the same. Far from it: look at both pictures. Walks only notice collision, so a world that is drawn wrongly passes them.
# The lamp in the hand makes crane to board brighter, that is right.
cd "$(dirname "$0")/.."
# Names that several places use end up in one file in a whole run, so they can't be compared
twice="$(ls Saved/RouteTests/"$2"_Flat_*/*.png | grep -v "_Flat_whole/" | sed 's#.*/##' | sort | uniq -d)"
order="cell rim power crane descent weights wheel board line drain cistern spiral fans seam builders dawn mist stacks chain blinds rise ring"
for place in $order; do
	for single in Saved/RouteTests/"$2_Flat_$place"/*.png; do
		name="$(basename "$single")"
		whole="Saved/RouteTests/$1_Flat_whole/$name"
		[ -e "$whole" ] && ! grep -qxF "$name" <<< "$twice" && echo "$place ${name%.png} $single $whole"
	done
done | xargs -P 5 -L 1 bash -c 'echo "$0 $1 $(magick "$2" "$3" -alpha off -resize 96x54! -colorspace Gray -format "%[fx:1000*mean] " info:)"' | sort |
	awk -v order="$order" '{ low = $3 < 0.5 ? 0.5 : $3; out[$1] = out[$1] sprintf(" %s:%.2f", substr($2, 1, 5), $4 / low) }
		END { n = split(order, p, " "); for (i = 1; i <= n; ++i) if (p[i] in out) print p[i] out[p[i]] }'
