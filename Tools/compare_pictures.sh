#!/bin/bash
# Which pictures of two rounds differ most, and a sheet of them as pairs, before on the left (Git Bash):
#   Tools/compare_pictures.sh <label before> <label after> <sheet.png> [place+place or all] [least difference in %, 1.5] [how many pairs, 16]
# Dust and other things that move always differ a little, about 0.3.
cd "$(dirname "$0")/.."
before="$1"; after="$2"; sheet="$3"; places="${4:-all}"; least="${5:-1.5}"; most="${6:-16}"
list="$(mktemp)"
for dir in Saved/RouteTests/"$before"_*/; do
	place="$(basename "$dir")"; place="${place#"$before"_}"
	[ "$places" = all ] || [[ "+$places+" == *"+${place#*_}+"* ]] || continue
	for one in "$dir"*.png; do
		other="Saved/RouteTests/${after}_$place/$(basename "$one")"
		[ -e "$one" ] && [ -e "$other" ] && echo "$place/$(basename "$one" .png) $one $other"
	done
done | xargs -P 8 -L 1 bash -c 'echo "$(magick "$1" "$2" -alpha off -resize 480x270! -compose difference -composite -colorspace Gray -format "%[fx:100*mean]" info:) $0 $1 $2"' | sort -rn > "$list"
echo "$(wc -l < "$list") pairs, $(awk -v l="$least" '$1 >= l' "$list" | wc -l) differ by $least % or more"
awk -v l="$least" '$1 >= l { printf "%6.2f %s\n", $1, $2 }' "$list" | head -40
pairs=(); while read -r value name one other; do pairs+=(-label "$name $(printf %.1f "$value")" "$one" -label after "$other"); done < <(awk -v l="$least" '$1 >= l' "$list" | head -"$most")
[ ${#pairs[@]} -gt 0 ] && magick montage "${pairs[@]}" -tile 4x -geometry 480x270+3+3 -background '#222' -fill white "$sheet" && echo "$sheet"
