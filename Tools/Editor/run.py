"""Runs the scripts named with -Scripts=a+b in this folder, without opening the editor window:

    UnrealEditor-Cmd.exe Stratum.uproject -ExecutePythonScript=<this file> -Scripts=build_kit_demo+build_demo -unattended -nosplash -nosound
"""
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
        unreal.log(f'REBUILD {name}: {runpy.run_path(root + name + ".py")["RESULT"]}'[:4000])
    except Exception:
        unreal.log_error(f'REBUILD {name} FAILED\n' + traceback.format_exc()[-2500:])
        break
