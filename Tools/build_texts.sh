#!/bin/bash
# Collects the texts of the game and builds the languages (Git Bash). Needed after a text was added or changed. The editor has to be closed.
# Translate in Content/Localization/Game/<language>/Game.po between two runs: the first one adds the new texts, the second one takes the translation over.
# Prints every text that has no translation, and fails if there is one.
cd "$(dirname "$0")/.."
root="$(cygpath -m "$PWD")"
timeout 300 "${UE_ROOT:-/e/Epic Games/UE_5.9}/Engine/Binaries/Win64/UnrealEditor-Cmd.exe" "$root/Stratum.uproject" -run=GatherText -config="Config/Localization/Game.ini" \
	-unattended -nosplash -nosound -nullrhi -log=Texts.log > /dev/null 2>&1
code=$?
echo "exit code $code"
grep -E "(Error|Warning): " Saved/Logs/Texts.log | grep -E "Text|Local|Gather|Internat" | cut -c1-300 | head -30
python - <<'PY'
import glob, re, sys


def tidy(path):
    # Where a text stands in the code, and when this ran, would change the file every time.
    text = open(path, encoding='utf-8-sig', newline='').read().replace('\r\n', '\n')
    text = re.sub(r'^(#\. SourceLocation:.*|#: .*|"(POT-Creation|PO-Revision)-Date: .*)\n', '', text, flags=re.M)
    open(path, 'w', encoding='utf-8', newline='\n').write(text)


bad = 0
for path in sorted(glob.glob('Content/Localization/Game/*/Game.po')):
    language = path.replace('\\', '/').split('/')[-2]
    if language == 'en':
        continue
    tidy(path)
    entries = re.findall(r'msgctxt "([^"]*)"\nmsgid ((?:"(?:[^"\\]|\\.)*"\n)+)msgstr ((?:"(?:[^"\\]|\\.)*"\n?)+)', open(path, encoding='utf-8-sig', newline='').read().replace('\r\n', '\n'))
    join = lambda text: ''.join(re.findall(r'"((?:[^"\\]|\\.)*)"', text))
    for key, source, translated in entries:
        source, translated = join(source), join(translated)
        # What is filled in later has to be there in every language.
        if not translated or sorted(re.findall(r'\{\w+\}', source)) != sorted(re.findall(r'\{\w+\}', translated)):
            bad += 1
            print(f'{language}: {key}: {"no translation" if not translated else "other places to fill in"}: {source[:90]}')
    print(f'{language}: {len(entries)} texts, {bad} to do')
sys.exit(1 if bad else 0)
PY
missing=$?
exit $((code || missing))
