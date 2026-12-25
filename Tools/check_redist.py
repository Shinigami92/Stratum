"""Fails if a packaged game contains engine plugins marked NoRedist, which Epic does not allow to give away.

    python Tools/check_redist.py [manifest]      default: the package of Tools/package.sh
"""
import json, os, pathlib, re, sys

ENGINE = os.environ.get('UE_ROOT', 'E:/Epic Games/UE_5.9')
if re.match(r'^/[a-z]/', ENGINE):		# path as Git Bash writes it
    ENGINE = f'{ENGINE[1]}:{ENGINE[2:]}'
manifest = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else 'Saved/StagedBuilds/Windows/Manifest_UFSFiles_Win64.txt')
plugins = sorted(set(re.findall(r'Engine/Plugins/\S*?\.uplugin', manifest.read_text(encoding='utf-8', errors='replace'))))
if not plugins:
    sys.exit(f'no plugins found in {manifest}, is it the right file?')
bad = []
for plugin in plugins:
    text = (pathlib.Path(ENGINE) / plugin).read_text(encoding='utf-8-sig')
    if json.loads(re.sub(r',(\s*[\]}])', r'\1', text)).get('NoRedist'):
        bad.append(plugin)
print(f'{len(plugins)} engine plugins in the package, {len(bad)} must not be given away')
print('\n'.join('  ' + b for b in bad))
sys.exit(1 if bad else 0)
