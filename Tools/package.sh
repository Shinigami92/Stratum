#!/bin/bash
# Packages the game for Windows into Saved/StagedBuilds/Windows (Git Bash, editor closed). The first run takes longer, because all shaders are compiled.
cd "$(dirname "$0")/.."
project="$(cygpath -w "$PWD/Stratum.uproject")"
log="Saved/Logs/package.log"
timeout "${LIMIT:-1500}" powershell.exe -NoProfile -ExecutionPolicy Bypass -Command \
	"& 'E:\\Epic Games\\UE_5.9\\Engine\\Build\\BatchFiles\\RunUAT.bat' BuildCookRun \"-project=$project\" -platform=Win64 -clientconfig=${1:-Development} -build -cook -stage -pak -skipbuildeditor -nop4 -utf8output -unattended; exit \$LASTEXITCODE" > "$log" 2>&1
echo "exit code $?"
grep -aE "(Error|ERROR): |BUILD (SUCCESSFUL|FAILED)|Success - |Failure - " "$log" | sort | uniq -c | sort -rn | head -20
