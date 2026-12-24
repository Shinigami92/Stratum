#!/bin/bash
# Opens the settings menu with both pawns, changes every option and puts it back (Git Bash). Pictures: Saved/MenuTest.
cd "$(dirname "$0")/.."
root="$(cygpath -m "$PWD")"
for pawn in Flat VR; do
	MSYS_NO_PATHCONV=1 timeout 200 "/e/Epic Games/UE_5.9/Engine/Binaries/Win64/UnrealEditor-Cmd.exe" "$root/Stratum.uproject" /Game/Stratum/Maps/L_Demo -game -nohmd -windowed -ResX=960 -ResY=540 -ForceRes \
		-StratumPawn=$pawn -StratumNoSave -StratumMenuTest -StratumMenuTestQuit -UseFixedTimeStep -FPS=60 -nosound -unattended -nosplash "-log=Menu_$pawn.log" > /dev/null 2>&1 &
done
wait
for pawn in Flat VR; do echo "== $pawn"; grep -hE "MenuTest.*(FAILED|finished|closed by itself)" "Saved/Logs/Menu_$pawn.log"; done
