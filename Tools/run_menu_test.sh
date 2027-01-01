#!/bin/bash
# Goes through every page of the menu with both pawns, changes every option and puts it back (Git Bash). Pictures: Saved/MenuTest. PAWNS, RESX and RESY as in run_route.sh.
# Each pawn runs in PARTS games beside each other, and each of them takes some of the pages. CULTURE=de shows it in German, with pictures in Saved/MenuTest/de. More arguments go to the engine.
# Needs the input assets from Tools/Editor/create_input.py and the test level (Tools/test_level.sh build), which has dust and particles to turn off. The flat one also switches the resolution and waits until it goes back.
cd "$(dirname "$0")/.."
root="$(cygpath -m "$PWD")"
source Tools/windows.sh
PARTS="${PARTS:-3}"
for pawn in ${PAWNS:-Flat VR}; do for ((part = 0; part < PARTS; part++)); do
	next_window
	MSYS_NO_PATHCONV=1 timeout "${LIMIT:-420}" "${UE_ROOT:-/e/Epic Games/UE_5.9}/Engine/Binaries/Win64/UnrealEditor-Cmd.exe" "$root/Stratum.uproject" /Game/Stratum/Maps/L_Test -game -nohmd -windowed -WinX="${WINX:-2600}" -WinY="${WINY:-60}" -ResX="${RESX:-960}" -ResY="${RESY:-540}" -ForceRes \
		-StratumPawn=$pawn -StratumNoSave -StratumMenuTest -StratumMenuTestQuit -StratumMenuPart=$part -StratumMenuParts=$PARTS -UseFixedTimeStep -FPS=60 -nosound -unattended -nosplash "-culture=${CULTURE:-en}" "-log=Menu_${pawn}_$part.log" "$@" > /dev/null 2>&1 &
	window_taken $!
done; done
wait
for pawn in ${PAWNS:-Flat VR}; do for ((part = 0; part < PARTS; part++)); do
	echo "== $pawn $part"; grep -hE "MenuTest.*(FAILED|finished|closed by itself)" "Saved/Logs/Menu_${pawn}_$part.log" || echo "FAILED, it never came to an end"
done; done
