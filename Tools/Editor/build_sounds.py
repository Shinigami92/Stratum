"""Imports the files from Saved/SoundSource as /Game/Stratum/Sounds/S_<Name>. Safe to run again. Run Tools/make_sounds.py first.

Works in a headless editor: no dialogs. Names that end in _Loop are set to loop.
"""
import os

import unreal

FOLDER = '/Game/Stratum/Sounds'
SOURCE = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()), 'SoundSource')
lib = unreal.EditorAssetLibrary

files = sorted(f for f in os.listdir(SOURCE) if f.endswith('.wav')) if os.path.isdir(SOURCE) else []
if not files:
    raise RuntimeError(f'No sounds in {SOURCE}. Run Tools/make_sounds.py first.')

tasks = []
for file in files:
    task = unreal.AssetImportTask()
    factory = unreal.SoundFactory()
    factory.set_editor_property('auto_create_cue', False)
    for key, value in {
        'filename': os.path.join(SOURCE, file),
        'destination_path': FOLDER,
        'destination_name': f'S_{file[:-4]}',
        'factory': factory,
        'automated': True,
        'replace_existing': True,
        'save': False,
    }.items():
        task.set_editor_property(key, value)
    tasks.append(task)
unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)



def choose(sound, key, enum, value):
    """Settings that only save time or voices. Not every enum is visible to Python in every engine version."""
    try:
        sound.set_editor_property(key, getattr(getattr(unreal, enum), value))
    except Exception as error:
        unreal.log_warning(f'{sound.get_name()}: {key} stays at its default ({error})')


RESULT = {}
for file in files:
    name = file[:-4]
    path = f'{FOLDER}/S_{name}'
    sound = lib.load_asset(path) if lib.does_asset_exist(path) else None
    if not isinstance(sound, unreal.SoundWave):
        raise RuntimeError(f'{name} was not imported')
    sound.set_editor_property('looping', name.endswith('_Loop'))
    # Short and few, so they stay uncompressed in memory and start without a delay
    choose(sound, 'sound_asset_compression_type', 'SoundAssetCompressionType', 'PCM')
    choose(sound, 'loading_behavior', 'SoundWaveLoadingBehavior', 'FORCE_INLINE')
    # Loops out of reach give up their voice and come back later
    choose(sound, 'virtualization_mode', 'VirtualizationMode', 'RESTART')
    lib.save_loaded_asset(sound, False)
    RESULT[name] = round(sound.get_editor_property('duration'), 2)
