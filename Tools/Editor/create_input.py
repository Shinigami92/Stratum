"""Creates the input actions, mapping contexts and the input set in /Game/Stratum/Input. Safe to run again."""
import unreal

FOLDER = '/Game/Stratum/Input'
tools = unreal.AssetToolsHelpers.get_asset_tools()
lib = unreal.EditorAssetLibrary
V = unreal.InputActionValueType


def asset(name, cls, factory):
    path = f'{FOLDER}/{name}'
    if lib.does_asset_exist(path):
        return lib.load_asset(path)
    return tools.create_asset(name, FOLDER, cls, factory)


def data_asset(name, cls):
    factory = unreal.DataAssetFactory()
    factory.set_editor_property('data_asset_class', cls)
    return asset(name, cls, factory)


def action(name, value_type, description):
    a = asset(f'IA_{name}', unreal.InputAction, unreal.InputAction_Factory())
    a.set_editor_property('value_type', value_type)
    a.set_editor_property('action_description', description)
    return a


def key_named(name):
    k = unreal.Key()
    if not k.import_text(name) or k.export_text() != name:
        raise RuntimeError(f'Unknown key {name}')
    return k


def negate(owner, x=True, y=True, z=True):
    m = unreal.new_object(unreal.InputModifierNegate, owner)
    m.set_editor_property('x', x)
    m.set_editor_property('y', y)
    m.set_editor_property('z', z)
    return m


def swizzle(owner):
    return unreal.new_object(unreal.InputModifierSwizzleAxis, owner)  # default order swaps X and Y


def dead_zone(owner):
    return unreal.new_object(unreal.InputModifierDeadZone, owner)


def player_key(owner, name, label):
    """Gives a mapping its own name, so that the player can choose another key for it."""
    s = unreal.new_object(unreal.PlayerMappableKeySettings, owner)
    s.set_editor_property('name', name)
    s.set_editor_property('display_name', label)
    return s


def context(name, description, mappings):
    """Mappings are (action, key, modifiers), and for keys that the player can change also a name."""
    c = asset(name, unreal.InputMappingContext, unreal.InputMappingContext_Factory())
    c.set_editor_property('context_description', description)
    c.unmap_all()
    entries = []
    for act, key, modifiers, *player_name in mappings:
        entry = c.map_key(act, key_named(key))
        entry.set_editor_property('modifiers', [make(c) for make in modifiers])
        if player_name:
            entry.set_editor_property('setting_behavior', unreal.PlayerMappableKeySettingBehaviors.OVERRIDE_SETTINGS)
            entry.set_editor_property('player_mappable_key_settings', player_key(c, player_name[0], player_name[0].replace('_', ' ')))
        entries.append(entry)
    data = c.get_editor_property('default_key_mappings')
    data.set_editor_property('mappings', entries)
    c.set_editor_property('default_key_mappings', data)
    return c


a = {
    'move': action('Move', V.AXIS2D, 'Move'),
    'jump': action('Jump', V.BOOLEAN, 'Jump'),
    'sprint': action('Sprint', V.BOOLEAN, 'Sprint'),
    'lamp': action('Lamp', V.BOOLEAN, 'Lamp on/off'),
    'menu': action('Menu', V.BOOLEAN, 'Settings menu'),
    'look_delta': action('LookDelta', V.AXIS2D, 'Look (mouse)'),
    'look_rate': action('LookRate', V.AXIS2D, 'Look (stick)'),
    'interact': action('Interact', V.BOOLEAN, 'Interact'),
    'turn': action('Turn', V.AXIS1D, 'Turn'),
    'push': action('Push', V.AXIS1D, 'Scroll the menu, run (if chosen)'),
    'interact_left': action('InteractLeft', V.BOOLEAN, 'Interact, left hand'),
    'interact_right': action('InteractRight', V.BOOLEAN, 'Interact, right hand'),
    'mark': action('Mark', V.BOOLEAN, 'Mark this place in the recording'),      # does nothing in a release, see AStratumCharacterBase::MarkPlace
}

# The menu may pause the game, and the same button has to close it again.
a['menu'].set_editor_property('trigger_when_paused', True)

# The names have to match FStratumKeyBindings::GetRows. Saved keys belong to a name, so don't change them. Sticks and mouse movement have none.
flat = context('IMC_Flat', 'Flat screen', [
    (a['move'], 'W', [swizzle], 'Walk_Forward'),
    (a['move'], 'S', [negate, swizzle], 'Walk_Back'),
    (a['move'], 'A', [negate], 'Walk_Left'),
    (a['move'], 'D', [], 'Walk_Right'),
    (a['move'], 'Gamepad_Left2D', [dead_zone]),
    (a['look_delta'], 'Mouse2D', [lambda o: negate(o, x=False, y=True, z=False)]),
    (a['look_rate'], 'Gamepad_Right2D', [dead_zone]),
    (a['interact'], 'E', [], 'Use'),
    (a['interact'], 'LeftMouseButton', [], 'Use_Second'),
    (a['interact'], 'Gamepad_FaceButton_Bottom', [], 'Use_Pad'),
    (a['lamp'], 'F', [], 'Lamp'),
    (a['lamp'], 'Gamepad_FaceButton_Top', [], 'Lamp_Pad'),
    (a['jump'], 'SpaceBar', [], 'Jump'),
    (a['jump'], 'Gamepad_FaceButton_Right', [], 'Jump_Pad'),
    (a['sprint'], 'LeftShift', [], 'Sprint'),
    (a['sprint'], 'Gamepad_LeftThumbstick', [], 'Sprint_Pad'),
    (a['menu'], 'Tab', [], 'Menu'),
    (a['menu'], 'Gamepad_Special_Right', [], 'Menu_Pad'),
    (a['mark'], 'X', []),
    (a['mark'], 'Gamepad_DPad_Down', []),
])

# SteamVR maps the Steam Frame controllers onto the Touch layout. All their letter buttons are on the right controller:
# Touch right B becomes all of B, X and Y there, A stays A, and Touch menu becomes View. Touch X and Y become the D-pad.
vr = context('IMC_VR', 'VR controllers', [
    (a['move'], 'OculusTouch_Left_Thumbstick_2D', [dead_zone]),
    (a['move'], 'ValveIndex_Left_Thumbstick_2D', [dead_zone]),
    (a['sprint'], 'OculusTouch_Left_Thumbstick_Click', []),
    (a['sprint'], 'ValveIndex_Left_Thumbstick_Click', []),
    (a['turn'], 'OculusTouch_Right_Thumbstick_X', [dead_zone]),
    (a['turn'], 'ValveIndex_Right_Thumbstick_X', [dead_zone]),
    (a['push'], 'OculusTouch_Right_Thumbstick_Y', [dead_zone]),
    (a['push'], 'ValveIndex_Right_Thumbstick_Y', [dead_zone]),
    (a['interact_left'], 'OculusTouch_Left_Trigger_Click', []),
    (a['interact_left'], 'OculusTouch_Left_Grip_Click', []),
    (a['interact_left'], 'ValveIndex_Left_Trigger_Click', []),
    (a['interact_right'], 'OculusTouch_Right_Trigger_Click', []),
    (a['interact_right'], 'OculusTouch_Right_Grip_Click', []),
    (a['interact_right'], 'ValveIndex_Right_Trigger_Click', []),
    (a['lamp'], 'OculusTouch_Right_B_Click', []),
    (a['lamp'], 'ValveIndex_Right_B_Click', []),
    (a['jump'], 'OculusTouch_Right_A_Click', []),
    (a['jump'], 'ValveIndex_Right_A_Click', []),
    (a['menu'], 'OculusTouch_Left_Menu_Click', []),  # the Index has no free button for it
    (a['mark'], 'OculusTouch_Right_Thumbstick_Click', []),
    (a['mark'], 'ValveIndex_Right_Thumbstick_Click', []),
    (a['mark'], 'OculusTouch_Left_X_Click', []),
    (a['mark'], 'OculusTouch_Left_Y_Click', []),
])

input_set = data_asset('DA_StratumInput', unreal.StratumInputSet)
for name, act in a.items():
    input_set.set_editor_property(name, act)
input_set.set_editor_property('flat_context', flat)

lib.save_directory(FOLDER, only_if_is_dirty=False)
RESULT = {
    'assets': sorted(lib.list_assets(FOLDER)),
    'flat': len(flat.get_editor_property('default_key_mappings').get_editor_property('mappings')),
    'vr': len(vr.get_editor_property('default_key_mappings').get_editor_property('mappings')),
}
