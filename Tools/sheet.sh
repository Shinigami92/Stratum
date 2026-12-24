#!/bin/bash
# Puts pictures of a folder on one sheet (Git Bash): Tools/sheet.sh <folder> <out.png> [columns] [width] [height] [skip] [take]
cd "$(dirname "$0")/.."
powershell.exe -NoProfile -ExecutionPolicy Bypass -File Tools/contact_sheet.ps1 -Dir "$1" -Out "$(cygpath -w "$PWD/$2")" -Cols "${3:-3}" -W "${4:-640}" -H "${5:-360}" -Skip "${6:-0}" -Take "${7:-12}"
