"""Imports the files from Saved/SoundSource as /Game/Stratum/Sounds/S_<Name>. Safe to run again.

Run these first: Tools/make_sounds.py, Tools/make_sounds_strata.py and Tools/make_music.py.
Only some of them: -OnlySounds=Mark+Drip. Works in a headless editor: no dialogs. Names that end in _Loop are set to loop. Music_ is stereo and streamed from disk, all others are mono and in memory.
"""
import os
import wave

import unreal

FOLDER = '/Game/Stratum/Sounds'
SOURCE = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()), 'SoundSource')
lib = unreal.EditorAssetLibrary

files = sorted(f for f in os.listdir(SOURCE) if f.endswith('.wav')) if os.path.isdir(SOURCE) else []
only = [name for name in unreal.SystemLibrary.get_command_line().partition('-OnlySounds=')[2].split(' ')[0].split('+') if name]
if only:
    files = [f for f in files if f[:-4] in only]
if not files:
    raise RuntimeError(f'No sounds in {SOURCE}. Run Tools/make_sounds.py, make_sounds_strata.py and make_music.py first.')


# Wind is never far away and plays for minutes. At full volume it hurt the ears of the first guest, with 80% in the menu
QUIETER = {'Wind_Loop': 0.5, 'Wind_Open_Loop': 0.45, 'Wind_Strong_Loop': 0.5, 'FallWind_Loop': 0.5, 'Rumble_Loop': 0.7}


def is_music(file):
    return file.startswith('Music_')


# A place in the world needs a mono sound, and music without its second side was rendered wrong
for file in files:
    with wave.open(os.path.join(SOURCE, file)) as f:
        channels = f.getnchannels()
    if channels != (2 if is_music(file) else 1):
        raise RuntimeError(f'{file} has {channels} channel(s)')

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
    sound.set_editor_property('volume', QUIETER.get(name, 1.0))
    if is_music(file):
        # Minutes long and played once: compressed, and read from disk while it plays
        choose(sound, 'sound_asset_compression_type', 'SoundAssetCompressionType', 'BINK_AUDIO')
        sound.set_editor_property('compression_quality', 80)
        choose(sound, 'loading_behavior', 'SoundWaveLoadingBehavior', 'PRIME_ON_LOAD')
        # It begins out of silence, and must not start over when somebody turns the music down and up again
        choose(sound, 'virtualization_mode', 'VirtualizationMode', 'PLAY_WHEN_SILENT')
    else:
        # Short enough to stay uncompressed in memory (about 60 MB together): starts without a delay and loops without a gap
        choose(sound, 'sound_asset_compression_type', 'SoundAssetCompressionType', 'PCM')
        choose(sound, 'loading_behavior', 'SoundWaveLoadingBehavior', 'FORCE_INLINE')
        # Loops out of reach give up their voice and come back later
        choose(sound, 'virtualization_mode', 'VirtualizationMode', 'RESTART')
    lib.save_loaded_asset(sound, False)
    RESULT[name] = round(sound.get_editor_property('duration'), 2)
