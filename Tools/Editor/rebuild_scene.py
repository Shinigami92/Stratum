"""Runs build_kit.py and build_shaft.py without opening the editor window, see docs/spoilers/BACKLOG.md."""
import runpy, traceback, unreal
root = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()) + 'Tools/Editor/'
for name in ('build_kit', 'build_shaft'):
    try:
        unreal.log(f'REBUILD {name}: {runpy.run_path(root + name + ".py")["RESULT"]}'[:2500])
    except Exception:
        unreal.log_error(f'REBUILD {name} FAILED\n' + traceback.format_exc()[-1500:])
        break
