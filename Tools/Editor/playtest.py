"""Plays the greybox route with injected input and checks the results. Runs in PIE.

Usage from an editor Python call:
    mod = runpy.run_path('<project>/Tools/Editor/playtest.py'); await mod['run'](call_tool, 'flat')
Mode 'vr' needs an editor started with -StratumPawn=VR. It checks logic only, not comfort or tracking.
"""
import asyncio

import unreal

GAMEPAD = {'use': 'Gamepad_FaceButton_Bottom'}


class Player:
    def __init__(self, call_tool, mode):
        self.call_tool = call_tool
        self.vr = mode == 'vr'
        self.world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
        self.pc = unreal.GameplayStatics.get_player_controller(self.world, 0)
        self.pawn = unreal.GameplayStatics.get_player_pawn(self.world, 0)

    def actor(self, label):
        for a in unreal.GameplayStatics.get_all_actors_of_class(self.world, unreal.Actor):
            if a.get_actor_label() == label:
                return a
        raise RuntimeError(f'{label} not found')

    @property
    def at(self):
        return self.pawn.get_actor_location()

    async def press(self, key, seconds=0.1, x=1.0, y=0.0):
        await self.call_tool('InputToolset.InputToolset.ApplyInput', request={
            'entries': [{'key': {'keyName': key}, 'value': {'x': x, 'y': y, 'z': 0}}], 'durationSeconds': seconds})

    async def place(self, x, y, floor, yaw=0.0):
        self.pawn.set_actor_location(unreal.Vector(x, y, floor + 93), False, True)
        if self.vr:
            self.pawn.set_actor_rotation(unreal.Rotator(yaw=yaw), True)
        else:
            self.pc.set_control_rotation(unreal.Rotator(yaw=yaw))
        await asyncio.sleep(0.4)

    async def walk(self, seconds):
        if self.vr:
            await self.press('OculusTouch_Left_Thumbstick_Y', seconds)
        else:
            await self.press('W', seconds)

    async def use(self, label, key=None):
        """Points at a control the way this body does it, then presses the button."""
        target = self.actor(label).get_actor_location()
        if self.vr:
            hand = self.pawn.get_editor_property('right_hand')
            forward = self.actor(label).get_actor_forward_vector()
            hand.set_world_location_and_rotation(target + forward * 25, unreal.MathLibrary.make_rot_from_x(forward * -1), False, True)
            source, key = self.pawn.get_editor_property('right_interactor'), 'OculusTouch_Right_Trigger_Click'
        else:
            eye = self.pawn.get_editor_property('camera').get_world_location()
            self.pc.set_control_rotation(unreal.MathLibrary.find_look_at_rotation(eye, target))
            source, key = self.pawn.get_editor_property('interactor'), key or 'E'
        await asyncio.sleep(0.3)
        focused = source.get_focused_actor()
        await self.press(key, 0.15)
        return bool(focused) and focused.get_actor_label() == label


async def wait_until(condition, timeout):
    for _ in range(int(timeout / 0.1)):
        if condition():
            return True
        await asyncio.sleep(0.1)
    return False


async def run(call_tool, mode='flat'):
    out = {}
    # The player's saved comfort settings change how the VR pawn moves, so the test uses its own and restores them.
    settings = unreal.GameUserSettings.get_game_user_settings()
    fixed = {'teleport_movement': False, 'snap_turn': True, 'snap_turn_degrees': 30.0}
    saved = {key: settings.get_editor_property(key) for key in fixed}
    for key, value in fixed.items():
        settings.set_editor_property(key, value)
    await call_tool('EditorToolset.EditorAppToolset.StartPIE')
    try:
        p = Player(call_tool, mode)
        out['pawn'] = p.pawn.get_class().get_name()
        foveation = lambda: unreal.SystemLibrary.get_console_variable_int_value('xr.VRS.FoveationLevel')
        out['foveation_only_in_vr'] = (foveation() > 0) == p.vr

        # 1. The closed door blocks the way, the button opens it.
        await p.place(-10500, 500, 0)
        await p.walk(1.5)
        out['door_blocks'] = p.at.x < -10080
        await p.place(-10330, 560, 0)
        door = p.actor('Door_Start')
        out['door_focus'] = await p.use('Button_Door')
        out['door_opens'] = await wait_until(lambda: door.get_progress() >= 1.0, 6)
        await p.place(-10400, 500, 0)
        await p.walk(2.2)
        out['door_passable'] = p.at.x > -9950

        # 2. Stairs: one long walk up both flights.
        await p.place(-1250, 1300, 0)
        await p.walk(8.5 if p.vr else 6.5)
        out['stairs_top_z'] = round(p.at.z - 90)

        # 3. The lift carries the player. Operated with the gamepad on flat.
        await p.place(1852, 80, 1000)
        lift = p.actor('Lift_Pillar')
        out['lift_focus'] = await p.use('Button_Lift_Inside', GAMEPAD['use'])
        await asyncio.sleep(2.0)
        offset = p.at.z - (1000 + 6000 * lift.get_progress())
        out['lift_moving_feet_gap'] = round(offset - 90, 1)
        lift.set_editor_property('speed', 1500)
        out['lift_arrives'] = await wait_until(lambda: not lift.is_moving(), 8)
        await asyncio.sleep(0.3)
        out['lift_top_z'] = round(p.at.z - 90)
        lift.set_editor_property('speed', 300)

        # 4. Falling off the open bridge segment returns to safe ground.
        await p.place(-5100, 500, 0, yaw=90)
        await asyncio.sleep(0.5)
        safe = p.pawn.get_safe_location()
        lowest = [0.0]
        walk = asyncio.ensure_future(p.walk(1.6 if p.vr else 1.2))
        for _ in range(80):
            lowest[0] = min(lowest[0], p.at.z - 90)
            await asyncio.sleep(0.05)
        await walk
        out['fall_depth'] = round(lowest[0])
        out['fall_recovered'] = p.at.z > 85 and abs(p.at.y - 500) < 200
        out['fall_safe_location'] = [round(safe.x), round(safe.y), round(safe.z)]

        # 5. The shaft wall is solid on both sides of the door, and so is the pillar.
        for name, x, y, yaw in (('right', -9700, 1300, 180), ('left', -9700, -300, 180), ('pillar', -1300, 300, 0)):
            await p.place(x, y, 0, yaw=yaw)
            await p.walk(1.6 if p.vr else 1.2)
            limit = x + 300 if yaw == 0 else x - 300
            out[f'wall_{name}_blocks'] = p.at.z > 85 and (p.at.x < limit if yaw == 0 else p.at.x > limit)
            if p.vr and name == 'right':
                # Leaning into the wall turns the view black, leaning back brings it back.
                camera = p.pawn.get_editor_property('camera')
                rest = camera.get_editor_property('relative_location').copy()    # the property itself is a live reference
                body = p.at
                camera.set_world_location(camera.get_world_location() + unreal.Vector(-60, 0, 0), False, True)
                await asyncio.sleep(0.4)
                out['head_in_wall_dark'] = p.pawn.is_head_blocked()
                out['body_stays_out'] = abs(p.at.x - body.x) < 5
                camera.set_relative_location(rest, False, True)
                p.pawn.get_editor_property('tracking_origin').set_relative_location(unreal.Vector(0, 0, -90), False, True)
                await asyncio.sleep(0.4)
                out['head_back_clear'] = not p.pawn.is_head_blocked()

        # 6. Lamp
        lamp = p.pawn.get_editor_property('lamp')
        before = lamp.is_visible()
        await p.press('OculusTouch_Right_B_Click' if p.vr else 'F')
        out['lamp_toggles'] = lamp.is_visible() != before

        if p.vr:
            # 7. VR only: snap turn, then teleport.
            await p.place(-1300, -1300, 0)
            yaw = p.pawn.get_actor_rotation().yaw
            await p.press('OculusTouch_Right_Thumbstick_X', 0.4)
            out['snap_turn'] = round(p.pawn.get_actor_rotation().yaw - yaw, 1)
            settings = unreal.StratumUserSettings.get_default_object()
            old = settings.get_editor_property('teleport_movement')
            settings.set_editor_property('teleport_movement', True)
            hand = p.pawn.get_editor_property('left_hand')
            await p.place(-1300, -1300, 0, yaw=0)
            hand.set_world_location_and_rotation(p.at + unreal.Vector(30, 0, 40), unreal.Rotator(pitch=-10), False, True)
            start = p.at
            await p.press('OculusTouch_Left_Thumbstick_Y', 0.6)
            await asyncio.sleep(0.3)
            out['teleport_cm'] = round((p.at - start).length())
            settings.set_editor_property('teleport_movement', old)
        else:
            # 7. Flat only: mouse and stick look.
            r = p.pc.get_control_rotation()
            await p.press('Gamepad_RightX', 0.5)
            out['stick_yaw'] = round(unreal.MathLibrary.normalized_delta_rotator(p.pc.get_control_rotation(), r).yaw)
            r = p.pc.get_control_rotation()
            await p.press('MouseY', 0.1, x=5.0)
            out['mouse_up_pitch'] = round(unreal.MathLibrary.normalized_delta_rotator(p.pc.get_control_rotation(), r).pitch, 1)
    finally:
        await call_tool('EditorToolset.EditorAppToolset.StopPIE')
        for key, value in saved.items():
            settings.set_editor_property(key, value)
        settings.save_settings()
    return out
