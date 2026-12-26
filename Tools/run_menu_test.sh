#!/bin/bash
# Goes through every page of the menu with both pawns, changes every option and puts it back (Git Bash). Pictures: Saved/MenuTest.
# Needs the input assets from Tools/Editor/create_input.py and the test level (Tools/test_level.sh build), which has dust and particles to turn off. The flat one also switches the resolution and waits until it goes back.
cd "$(dirname "$0")/.."
root="$(cygpath -m "$PWD")"
source Tools/windows.sh
for pawn in Flat VR; do
	next_window
	MSYS_NO_PATHCONV=1 timeout 420 "${UE_ROOT:-/e/Epic Games/UE_5.9}/Engine/Binaries/Win64/UnrealEditor-Cmd.exe" "$root/Stratum.uproject" /Game/Stratum/Maps/L_Test -game -nohmd -windowed -WinX="${WINX:-2600}" -WinY="${WINY:-60}" -ResX=960 -ResY=540 -ForceRes \
		-StratumPawn=$pawn -StratumNoSave -StratumMenuTest -StratumMenuTestQuit -UseFixedTimeStep -FPS=60 -nosound -unattended -nosplash "-log=Menu_$pawn.log" > /dev/null 2>&1 &
	window_taken $!
done
wait
for pawn in Flat VR; do echo "== $pawn"; grep -hE "MenuTest.*(FAILED|finished|closed by itself)" "Saved/Logs/Menu_$pawn.log"; done
