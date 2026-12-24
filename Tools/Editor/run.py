"""Runs the scripts named with -Scripts=a+b in this folder, without opening the editor window:

    UnrealEditor-Cmd.exe Stratum.uproject -ExecutePythonScript=<this file> -Scripts=build_kit_demo+build_demo -unattended -nosplash -nosound
"""
import pprint
import re
import runpy
import sys
import traceback

import unreal

root = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()) + 'Tools/Editor/'
sys.path.insert(0, root)
names = re.search(r'-Scripts=(\S+)', unreal.SystemLibrary.get_command_line()).group(1)
for name in names.split('+'):
    try:
        result = runpy.run_path(root + name + '.py')['RESULT']
        unreal.log(f'REBUILD {name}: {result}'[:4000])
        with open(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()) + f'Build_{name}.txt', 'w', encoding='utf-8') as f:
            f.write(pprint.pformat(result, width=180))       # all of it, the log line ends early
    except Exception:
        unreal.log_error(f'REBUILD {name} FAILED\n' + traceback.format_exc()[-2500:])
        break
