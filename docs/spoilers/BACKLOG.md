# Stratum: backlog

What comes next, in the suggested order. Design and decisions are in `DESIGN.md`, rules in `CLAUDE.md`. Remove items when they are done.

**State (2026-12-24, 08:00):** The game is one continuous map now, `L_World`: the demo, a lift 450 m down, a hall of moving counterweights, the maglev, a station in the mist with a giant platform, and the control center in front of the planet (12,100 km across). Route and build: `WORLD_ROUTE.md`, measurements: `WORLD_PROGRESS.md`. The whole way was played twice in the headset on 2026-12-24. What the first round found was worked in, and the second one (17 minutes) felt much better. `L_Demo` alone is unchanged in its route and looks much closer to "The world" in `DESIGN.md`. Before that: a first version of the 10-minute demo in its own map `L_Demo`, playable from start to end on flat and in VR. It has jump, ladder, light spheres with saving, lever and lift, a jumping part, a point of no return, the big reveal, the shortcut, generated sound, particles, reflections, playtest tracking, a player body and a settings menu. Played once from start to end on flat and once in the headset, both on 2026-12-23. The VR round felt good: jumping, sprinting, ladder, lamp, calm walls, and above all the light spheres. How it was built and tested: `DEMO_PROGRESS.md`. The route: `DEMO_ROUTE.md`. `L_Shaft` is unchanged and stays the map for comparisons.

## Milestones

1. **Test level (done).** `L_Shaft` shows that movement, look and performance work. It stays as the map for playtests and benchmarks.
2. **10-minute demo (done).** `L_Demo`, also the first part of `L_World`. The whole of `L_World` takes about 17 minutes. What can still get better is under "The 10-minute demo" below.
3. **2 hours (next).** Decided by the user on 2026-12-24: the next version of the demo takes at least 2 hours. See "The 2-hour version" below.
4. **Full game (goal).** Maybe up to 5 hours for a playthrough. See "The full game" below.

## Next: after the second VR round

Second round on 2026-12-24, 17 minutes. Good now: the long lift with its light on the plate and the slow openings, levers and lamp without any adjustment, the train. The lever in front of the planet gave goosebumps: that is the feeling the game wants to create now and then. Details in `WORLD_PROGRESS.md`, "After the second VR round". Ideas of the user from this round:

1. **The far train leaves for good.** After `Lever_Beacons` the player watches `Freight` go and expects it to vanish in the mist, but it turns around and comes back. It should get faster and faster until the mist has swallowed it, and not return. It also needs a sound one notices: today's loop (`Maglev_Loop` at 0.5, 170 m away) apparently went unnoticed.
   - Today it is a `StratumMover` in a cycle. It needs a run in one direction that speeds up, and has to stay gone after loading a save.
2. **Blinds in front of the planet.** The window of the control center is closed by metal blinds at first. The player has to activate something in the room, then they open and reveal the view.
   - The middle of the window is the open way onto the balcony, so the blinds have to close that too. `Lever_Towers` stays out there as the second step.
   - The route test, the save test at the center and the bench views 301 to 305 need the new step.
3. **Music, for the first time.** Try a short generated piece that fits the scene when `Lever_Towers` wakes the planet. The lights spread from 7.5 to 29.5 s after the lever, the platform rises past at about 25 s, the end card comes at 36 s.
   - "No background track over everything" in `DESIGN.md` stays. Music is for rare moments like this one.
4. **The planet, nearer and better.** Bring it much closer, for example 500 km away, so the player has to look up, down and to the sides to see all of it.
   - Today its surface is about 3,100 km away and it fills 82 degrees of the view. At 500 km it would be 135 degrees, more than the headset shows at once.
   - The mesh, its light, the mist and the towers are made for today's distance (`build_kit_giant.py`). Everything in front of it that is further away than 500 km has to move, and the surface needs finer detail: a pixel in the headset covers roughly 400 m there, today's smallest details are as large as cities.
   - The window (14 m wide) and the balcony have to give room for the view up and down. Together with the blinds (2).
   - The harvested part and the lights that look like cities should look like a big production: clear steps of the cut with depth and machines, lights in branches and clusters of different size and color instead of an even spread. What makes it read as a planet is in `DESIGN.md`, "The world".
5. **Nothing floats, nothing clips.** Every part has to hang from, stand on or run along something that can be seen, and no part goes through another one, least of all a moving one. Found by the user:
   - The gondola crosses the shaft without a rail or cable. It needs a line above it with something that holds it at both ends and a carriage it hangs from.
   - Some lamps in the far view of the shaft stick out over the edge of what they are fixed to. Not located yet.
   - Lamps on walls float in front of them. Seen at the start ledge (`Row_South` at y 5450 to 6850, up to 49 cm) and measured in the hall of the weights (`Row_Weights`, up to 85 cm). They are placed at a fixed distance from the plane of the wall, but the wall itself is deeper or flatter from place to place. A first rough count found about 290 lamps in `L_World` that are 10 cm or more away from everything, about 90 of them more than 30 cm. In the new world the scripts should find the real surface with a ray and put the lamp there, on a visible bracket where a gap is wanted.
   - In the corridor to the train the three thick pipes (`SM_Cable`, `world_down.py`) go straight through `Door_Line`. Closed, the door is cut by them, and when it opens it slides up through them. They need a way around it: through the wall above or beside the door, with collars on both sides like at `Door_Deep`. The lamp in front of that door touches them as well.
   - A check for this: move every door, lift and platform along its whole way and list everything it touches.
   - Then look for more: a script like `check_leaks.py` that lists all parts that touch nothing, and lamps that reach over an edge. Many meshes have no collision, so rays miss them. The script has to switch it on first, without saving the map.
6. **Look the right way after a fall.** The player should come back facing the way forward. Today the view is turned, but always away from the light sphere (`respawn_yaw` is 0 everywhere), and that is often not the way: in three of the four falls recorded in the headset it was behind the player. `Sphere_Deep` looks towards the train, also when the weights come first. `Sphere_Station` looks towards the giant platform, also when only the way to the planet is left.
   - Every sphere needs its own direction, and where the way forward changes, a second one after the lever there has been pulled. The same for loading a save.
7. **No empty places in a view.** The world must always seem to go on without end, until mist or darkness swallows it ("Size without an end" in `DESIGN.md`).
   - Found by the user: out of the lift, to the left end of the platform, then left over the railing. Between the shaft wall and the hanging masses there is a bright, flat strip from top to bottom with nothing in it. To see it: `place 11440 -8930 10500`, then `shot` at yaw -106 to -150.
   - Fill it with layers, towers and cables at several distances that get paler and paler, down into the depth and up as well.
   - Then look for others: from every place where the player can stand and in all directions, not only along the route. A script can shoot rays from there and list the directions in which nothing but the backdrop is hit over a large angle.
8. **A real settings menu.** It should look like the one of a big production, with tabs and far more options. Today it is one long page with 13 options that only jump between a few fixed values (`Source/Stratum/UI`, `StratumUserSettings`).
   - **Tabs:** General, Graphics, Gameplay, Controls, Sound, and Comfort for VR.
   - **Sliders** for everything that is a number, for example volume, sensitivity, turning speed, height and lamp angle. Dragging is fine-grained, keys and the gamepad move them in steps of 5 %. The value stands beside them.
   - **Graphics:** resolution, fullscreen, borderless window or window, V-Sync, frame limit, brightness, field of view (flat only, fixed at 90 degrees today), and quality levels for what really has an effect in this renderer (edges, shadows, mist and particles, view distance). A new resolution goes back by itself after 15 seconds if nobody confirms it. The defaults stay what was measured, and VR keeps its own values.
   - **Controls:** change the keys for keyboard, mouse and gamepad, with a warning when a key is used twice. The page shows the keys that are really set, today it is fixed text. Enhanced Input brings support for keys that players can change. Controllers in VR are changed in SteamVR.
   - **Sound:** separate sliders for everything, effects, surroundings and music.
   - **Everywhere:** back to defaults for each tab, one short line that explains the chosen option, no options without effect. What only exists on flat or in VR is only shown there.
   - It has to work with mouse, keyboard, gamepad and the pointer in VR, and be readable in the headset. `Tools/run_menu_test.sh` changes every option and has to know the new ones.

Also wanted by the user after this round, described under "The 10-minute demo": a better player body (3), an easier last step off the ladder in VR (4), and under "Look and feel" (5) round shapes and more angles (h), better textures (i), better far geometry (j), more kinds of everyday objects (k) and a better lamp (l).

Not answered by the second round:

- **Getting lost:** the player went to the dark train first again, tried its lever three times and then went to the weights, which is what it is meant to teach. But this player knew the way. Let somebody play who has never seen it.
- **Comfort for others:** the lift, the start and braking of the train, and the giant platform (6 m/s in the open, without walls) brought no complaints. Other people may be more sensitive.

## The 2-hour version

The next version should take at least 2 hours, today it is about 17 minutes. The room with the planet does not have to be the last scene, so the end card moves to wherever the end will be.

- **How much that is:** about 10 to 12 km of route by the estimate in `DESIGN.md`, the player walked 1.5 km in the last round. Waiting or longer corridors must not fill the time.
- **The world may be rebuilt completely.** Allowed by the user for this milestone. Today's world stays in the git history (`67ffdb8`), so nothing is lost. What the user liked is worth keeping in some form: the light spheres, the long lift with its gauge, lamps that go on one after another, the train ride, the lever in front of the planet.
- **Plan first.** Before building: a list of places with their mood, what the player does there, what is new in each, how they connect and where the big moments are. It goes into `WORLD_PLAN.md`. Building starts without waiting for the user, who looks at it afterwards.
- **What it needs before that** is under "The full game": several regions, building levels faster, loading while playing, new things over time. In `L_World` everything stays in memory today.
- **More to do.** Only the weights ask something of the player in the new places so far. The upper station can get a longer way.
- **Pauses.** Nobody plays 2 hours in the headset at once. Saving and going on has to work everywhere, and a light sphere should never be far.

## The 10-minute demo

1. **Play it.** First rounds on flat and in VR are done, results in `DEMO_PROGRESS.md`. Every playthrough is recorded: `python Tools/summarize_playtest.py` compares the time per zone with the plan. Questions: where do players get lost, where is it boring, which jump is too hard, which view makes them stop?
   - **Steam Frame buttons.** Done: teleport and snap turning are only in the menu, the lamp is on Touch B, which is B, X and Y on the Steam Frame. Check it in the headset. Left: the menu on Menu ("Start") and separate X and Y need the controllers' own profile. SteamVR offers `XR_VALVE_frame_controller_interaction`, and the engine lets own code add one (`IOpenXRExtensionPlugin::GetInteractionProfiles`).
   - **Too short.** Until the shortcut door it took 6:36 on flat and 7:23 in VR, instead of about 10 minutes. The jumping part took 0:31 and 0:19 (plan 1:00), nobody fell there by mistake in VR. Decide whether it needs more to do.
2. **Listen to it.** The sounds come from formulas (`Tools/make_sounds.py`). Loudness at the important places was measured in the running game, but how they sound was never judged by ear. Tune volume and character, first the wind at the start door.
3. **Player body.** The user wants a better model. In VR the body is off by default (settings menu). It was on for the whole VR round without complaints, but nobody looked at it closely. Check hand rotation, elbows and the distance between chest and eyes in the headset. In the pictures, looking down steeper than about 80 degrees shows the inside of the chest.
   - The model is still the mannequin from the UE template (`SKM_Manny_Simple`). Replace it with an own design that fits the world. The hands matter most, they are always close to the eyes in VR.
   - Flat: hands that reach for buttons and levers are missing.
4. **Parkour, second round.** Moving platforms are in the hall of counterweights now, play them first. Open: lifts to jump from, and sliding down steep surfaces. Sliding is new movement, starts only when the player chooses to, and needs a comfort check in the headset.
   - The 2 m slabs can only serve as a ruler if a joint lines up with the edge. Today the material shifts them randomly (`SURFACE` in `kit_lib.py`), so walls below ledges need a fixed offset.
   - **Off the ladder in VR.** Climbing up and stepping onto the platform should feel better. Today the step up only happens when the last hand lets go with the feet at most 40 cm below the edge (`LedgeReach`), then the view blinks onto the platform. In the second round the user let go 58 cm below it, fell 1.2 m and had to climb again. Ideas: accept it earlier, rails to hold on to above the edge, and pulling oneself over the edge by hand instead of the blink. Needs the headset.
5. **Look and feel.** What makes the game look and feel like a big production, most effect first. Reflections, bevels and the first particles are done.
   - Chosen from a long feature list on Reddit: <https://www.reddit.com/r/aigamedev/comments/1ym641u/ask_ai_to_consider_all_these_features_to_make/>. What does not fit is under "Decided against".
   - a) **Indirect light.** Light does not bounce, so shadows look dead. Compare baked light (needs `r.AllowStaticLighting` and lightmap UVs, the kit has none) with weak fill lights without shadows, placed by hand.
   - b) **Composition.** Silhouettes, leading lines, light against dark, one color mood per region, things that show scale. A bit more black shapes against pale haze, for example behind the route in two or three places. The dark blue stays the base.
   - c) **Details up close.** Worn edges, decals for stains, cracks and faded markings, damp spots with small puddles.
   - d) **Movement in the world.** Slightly swinging cables, slowly turning parts. Something special when a light sphere wakes up.
   - e) **Color grading.** One filmic look for the whole game, subtle bloom.
   - f) **No stutter.** Prepare shaders before play (PSO precaching), and check it in a packaged build.
   - g) **Shimmer on distant walls.** Much calmer since the first playtest, see "Noise on distant walls" in `DESIGN.md`. Check it in the headset, where the setting for edges is lower. Two small spots of z-fighting are left in dark places: a block on the east wall seen from the gondola, a pipe end low on the north wall.
   - h) **Round shapes and more angles.** World and routes still feel rectangular, sometimes 45 degrees. There are no round corners and no ways that turn by 15 degrees. `DESIGN.md` asks for it already ("Any angle"), the map does not do it enough. Add curved walls, corridors and ledges, round shafts and arches to the kit, bridges and tracks in wide curves, and bends of 10 to 30 degrees in the route. Straight parts stay, as a contrast. The train only gets gentle curves, for comfort.
   - i) **Textures.** They should look more like a big production. There are only three (concrete, metal, paint), all made from formulas (`build_textures.py`). Concrete has 5 pixels per cm, metal and paint 10. Ideas: more kinds of surfaces, sharper concrete up close, dirt and wear that follow edges and water, together with c).
   - j) **Far geometry.** Towers, layers and walls in far views look too simple. Better silhouettes, finer structure in steps down to a size the eye knows, fewer plain boxes. Watch the shimmer (g) and the frame time.
   - k) **Everyday objects.** Always the same chair, bucket, mug and sleeping bag, one model each, together in nearly every place. Several versions of each (broken, tipped over, other sizes), other objects, and not the same group everywhere. Some places get none: "few" is the rule in "Traces of people".
   - l) **Lamp.** A better model for the hand lamp (`SM_Lamp`). It is in the hand for most of the game, so it needs the most detail of all objects.
   - Measure every step in stereo and compare pictures before and after.
6. **Closer to the reference.** First round done in the night of 2026-12-24, a to f of the old list. Results, measurements and what the judges found: `WORLD_PROGRESS.md`. Next:
   - Walk it on flat and in the headset. Does it feel endless? Do the pointless doors and stairs ever look like the way on?
   - The far space has few cables compared to the shaft.
   - The four layer shapes repeat if one looks for it. More shapes are cheap (`build_kit_growth.py`).
   - Watch out for: keep new shapes away from the route and the views (`keep_out.py` checks it), use an own random generator for every new part, and compare benchmarks only with a run of the old version from the same hour (see "Drift of the PC" in `WORLD_PROGRESS.md`).
7. **Packaged build.** `Tools/package.sh` works (first run 21 minutes, 1.2 GB). The automatic player walks `L_World` in it (`Tools/run_packaged.sh`). Open points:
   - It starts with `L_Shaft`, because that is still `GameDefaultMap`. `L_World` has to be named at the start.
   - At start the engine logs 6 errors `Failed to create pipeline state` while it prepares its own shaders. Nothing is missing in the pictures. Look at it together with 5 f.
   - The engine's `ModelContextProtocol` plugin is loaded in the packaged game as well. It opens no server, but it doesn't belong there. Limit it to the editor in `Stratum.uproject`.

## Splitting the demo between agents

Only when the user asks for it. About three agents, not one per item: the editor and GPU benchmarks can run only one at a time, maps and assets cannot be merged, and headset tests need the user.

- What worked for the demo: movement (`Player/`), world (`Mechanisms/`, `Core/`, `UI/`) and content (`Tools/Editor`, `World/`) as separate areas with fixed files, all in one folder, interfaces agreed on first.
- Agents write only code and scripts. They do not compile, open the editor or commit.
- The main session merges, compiles, generates the assets and does all editor work, benchmarks and playtests.
- Before they start, agree on the shared interfaces in code (what a sphere saves, how a control triggers an effect, how an event is tracked), so the parts fit together.

## The full game

Things that decide whether 2 to 5 hours are possible. The 2-hour version needs the first ones now.

- **Several regions.** Each with its own mood, shapes, light and sound, connected by shortcuts and lifts, so the world folds back onto itself. Idea: a region is a stratum, and the way to the next one leads through the massive layer between them.
- **Building levels faster.** One script per level does not scale to hours. The kit has to work for placing pieces by hand in the editor, with scripts for walls and repeated parts.
- **Loading while playing.** No loading screens. World Partition unloads old places that cannot be seen anymore, within the VR frame time. Closed lift rides and tight corridors can hide it. Old places seen again from afar are shown as a simple version (HLOD). In `L_Demo` everything is always loaded (`is_spatially_loaded` is off in `build_demo.py`). `L_Streaming` is the first test: a hall and a room with a dark corridor between them. It works, results in `WORLD_PROGRESS.md`. Next: measure it in a packaged build, garbage collection takes about 30 ms in the editor build. Loading a save inside a place that is not loaded yet is not solved.
- **The giant room.** Definitely wanted: walls that fade out into the mist, a mostly harvested planet in the middle, see "The world" in `DESIGN.md`. Seen from several places, for example a control center.
   - Its center is 9,100 km away, at real size. That costs nothing: 5.5 to 6.1 ms in stereo.
   - For the same reason the planet looks identical from all places within walking distance. If it should show another side, the way between two places has to be a very long ride, or the planet turns slowly.
   - Machines that still take it apart would fit "Still growing".
   - The first view is from a control center, in `L_World` and `L_GiantRoom`. Try it in the headset: does it feel huge, or like a picture on a wall?
- **Maglev train** (idea of the user, 2026-12-23). For distances no lift or walk can cover, for example between two views of the giant room. The first ride works in `L_Maglev`, how it is built is in `WORLD_PROGRESS.md`. In `L_World` it connects two real places, 9.1 km apart, with its own sounds. Next: ride it in the headset (start, braking, the lights of the tunnel, the moment the hall opens), then connect it with streaming (`AStratumMaglev` can already wait in the tunnel until its destination is loaded).
   - Getting it to run is a task like the lift: power for the track, a lever in the cabin. The track can be seen long before, as a line that leads into the haze.
   - Dark tunnels between the stations hide unloading and loading. Nobody can tell in there how far the train goes, so a ride of minutes can stand for thousands of kilometers. Then the tunnel ends and the windows show a new place.
   - The train can stand still while tunnel and track move past it. That avoids trouble with standing and walking inside at high speed.
   - Comfort in VR as in the lift: the cabin is the fixed frame, constant speed, very soft start and stop, no sharp curves. Try it in the headset before planning around it.
- **New things over time.** New kinds of mechanisms, movement (grappling hook) and places, so hour three does not feel like hour one.

## Along the way

- **Traces of people.** A chair facing the edge, a worn handrail, a rope somebody left. Never explained, few, and placed where the player pauses anyway. They tell the story of the world and give a human measure for its size. The first ones are in the demo.

## Small fixes

- **Stable actor file names.** `build_shaft.py` deletes and recreates all actors, so every rebuild renames hundreds of files in `__ExternalActors__`. Update existing actors instead, so commits stay small.

## Later

- **Giant moving platform.** The first one crosses the mist at the upper station (`build_ferry.py`), nobody has to ride it. Another one in the shaft, first only to watch, is still open.
- **Grappling hook** (maybe). Something the player finds and unlocks, which opens new routes and shortcuts. Being pulled is hard on VR comfort, so try a prototype in the headset before designing around it.
- **Performance reserve.** In the headset the GPU needs 10.2 ms per frame on average (SteamVR's own count), 11.1 is the limit. The benchmark shows 5 to 9 ms, because it leaves out the video stream and SteamVR. The slowest 1% of frames stay under 11.1 ms only while the PC is quiet. Next idea: HLOD for distant walls (benchmark views 04 and 08).

## Decided against

- **Dropping a light to judge depth.** It would lead towards an inventory, which the game does not have. Depth is taught by the layout and by sound instead.
- **Features often listed for "AAA" graphics that do not fit this game:**
  - Lumen, Nanite, virtual shadow maps, MegaLights, ray tracing: too slow for VR. Option B in `DESIGN.md` took 21 ms at full quality, the limit is 11.1.
  - TAA, TSR, DLSS, frame generation: they tend to blur or ghost in VR. MSAA stays.
  - Motion blur, depth of field, camera shake, film grain, lens distortion, chromatic aberration: uncomfortable or distracting in VR.
  - Ocean, foliage, weather, time of day, hair, faces, vehicles: not part of this world.

## Needs a decision from the user

- Make `L_World` the default map. The game still starts in `L_Shaft` (`GameDefaultMap` in `Config/DefaultEngine.ini`).
- Limit the `ModelContextProtocol` plugin to the editor in `Stratum.uproject`. Today it is part of the packaged game.
- Remove the untouched template content: `Content/FirstPerson`, `LevelPrototyping`, `Input` (keep `Characters` while the player body uses the mannequin), and the classes `StratumCharacter`, `StratumPlayerController`, `StratumCameraManager`. Check for references first.

## Working on the project

Editor closed, Git Bash, project root:

| Command | What it does |
|---|---|
| `Tools/build.sh` | Compiles the editor target. `Tools/build.sh Stratum` for the game target |
| `Tools/run_scripts.sh build_demo` | Rebuilds `L_Demo` from `Tools/Editor/build_demo.py` and `demo_details.py`. Existing actors are updated, not recreated |
| `Tools/run_scripts.sh build_kit+build_kit_demo+build_demo` | The same after changes to meshes. `build_sounds`, `build_effects` and `build_textures` work the same way |
| `Tools/run_scripts.sh rebuild_scene` | Rebuilds `L_Shaft` |
| `Tools/world.sh all` | Rebuilds `L_World`, everything about it is in `WORLD_ROUTE.md` |
| `-StratumStart=Sphere_Deep` as an argument of the game | A test start at a light sphere, with the lamp. Never saves. In `L_World`: `Sphere_1` to `Sphere_4` in the shaft, `Sphere_Deep`, `Sphere_Station`, `Sphere_Center` |
| `Tools/run_route.sh Full` | An automatic player walks the whole demo with both pawns, in about 90 seconds. Reports and pictures in `Saved/RouteTests` |
| `Tools/run_route.sh Check Tools/demo_checks.txt` | What must not be possible, falls, respawn, VR teleport |
| `Tools/package.sh` | Packages the game into `Saved/StagedBuilds/Windows` |
| `Tools/run_save_check.sh` | Saving and loading |
| `Tools/run_sound_check.sh` | Records what can be heard at important places and measures it. Plays quietly through the speakers |
| `PARTS=0 Tools/run_route.sh Body Tools/body_checks.txt -StratumBodyInVR` | Pictures of the player's own body |
| `MAP=L_Shaft PARTS=0 PAWNS=Flat Tools/run_route.sh Shaft Tools/shaft_checks.txt` | Checks that the test level still works |
| `Tools/check_views.sh <label> <recording> ""` | Replays a recording from `Saved/Playtests` and looks for z-fighting and noise at 3840x2160. `EVERY=2` seconds, `JOBS=2` at the same time. Results in `Saved/ViewChecks` |
| `Tools/full_round.sh <label> build_demo` | Everything after a change of `L_Demo`: build, route, checks, menu, pictures, noise, stereo benchmark with comparison. About 7 minutes, the benchmark needs a quiet PC |
| `Tools/run_scripts.sh build_kit_giant+build_giant_room` | Rebuilds `L_GiantRoom`. Test: `MAP=L_GiantRoom PARTS=0 Tools/run_route.sh Giant Tools/giant_room_views.txt` |
| `Tools/run_scripts.sh build_streaming` | Rebuilds `L_Streaming`. Test: `MAP=L_Streaming PARTS=0 Tools/run_route.sh Streaming Tools/streaming_route.txt -StratumRouteShots=0`, then `python Tools/streaming_check.py <log>` |
| `Tools/run_scripts.sh build_kit_maglev+build_maglev` | Rebuilds `L_Maglev`. Test: `LIMIT=600 MAP=L_Maglev PARTS=0 Tools/run_route.sh Maglev Tools/maglev_route.txt` |
| `Tools/run_scripts.sh check_edges` | Lists edges of the route without a railing |
| `Tools/run_scripts.sh check_leaks` | Looks for holes in the closed rooms of `L_World` |

Playtest of `L_Shaft` in the editor: start it with `-ModelContextProtocolStartServer`, for VR also with `-StratumPawn=VR`. Then run this through `unreal-mcp`, toolset `editor_toolset.toolsets.python_scripting.PythonScriptingTools`, tool `execute_python`, with `'flat'` or `'vr'`:

```python
import runpy
root = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()) + 'Tools/Editor/'
res = await runpy.run_path(root + 'playtest.py')['run'](call_tool, 'vr')
res
```

Every round so far: change, compile, rebuild, benchmark in stereo, route tests with both pawns, look at the pictures, then headset test steps for the user, then a commit suggestion.
