"""Bakes the reflections of maps and changes nothing else. Needed once after cloning, because git does not keep *_BuiltData files (up to 176 MB each).

    Tools/run_scripts.sh build_reflections                          what is in the package: L_Strata and L_Benchmark
    Tools/run_scripts.sh build_reflections -Maps=L_World+L_Demo     others
"""
import re

import unreal

found = re.search(r'-Maps=(\S+)', unreal.SystemLibrary.get_command_line())
problems = []
maps = found.group(1).split('+') if found else ['L_Strata', 'L_Benchmark']
for name in maps:
    if not unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level(f'/Game/Stratum/Maps/{name}'):
        problems.append(f'{name} could not be opened')
    elif not unreal.StratumEditorTools.build_reflections():
        problems.append(f'{name}: reflections could not be built')
    else:
        unreal.EditorAssetLibrary.save_directory('/Game/Stratum/Maps', only_if_is_dirty=True)
RESULT = {'problems': problems, 'maps': maps}
