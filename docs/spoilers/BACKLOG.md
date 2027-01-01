# Stratum: backlog

> [!CAUTION]
> **Spoilers.** This file gives away places, solutions and the big moments of the game. Play it first.

What comes next, in the suggested order. Design and decisions are in `../DESIGN.md`, rules in `CLAUDE.md`. Remove items when they are done.

**State (2026-12-31):** version 0.2.0 is on GitHub, built from `d7bfad250`. Next is the full run of the user in the headset with it, list in `HEADSET_SPOTS.md`. What it shows goes into 0.2.1, everything else that is left is in section 17.

`L_Strata` is the world: one continuous map of 22 places in six strata, from the first door through machines, cisterns, a layer that is still growing and the mist to the planet, and back to the first door. About two hours, confirmed by the first playthrough. Route and build: `WORLD_ROUTE.md`, reasons: `WORLD_PLAN.md`, ways back and far views: `WORLD_LOOPS.md`, measurements and decisions: `WORLD_PROGRESS.md`. `L_World`, `L_Demo` and the older test maps stay in the project for comparison. They are not in the download any more, and the editor opens `L_Test` (user, 2026-12-26).

## Milestones

1. **Test level, 10-minute demo, first world (done).** `L_Shaft`, `L_Demo`, `L_World`.
2. **2 hours (done).** Played to the end in VR on 2026-12-25 and released as 0.1.0. What came out of it: "Next". Released again as 0.2.0 on 2026-12-31, after a full playthrough on the screen and two runs of somebody who did not know the game.
3. **Full game (goal).** Maybe up to 5 hours for a playthrough. See "The full game" below.

## Next: what the first playthrough showed

**Played once in VR on 2026-12-25, to the end:** 137 minutes in three sessions (123 without repeated parts), 15.4 km, 5 falls, 45 of 46 spheres. Fun 5 of 5, length right. Comfort 5 of 5, music right as it is. The list below comes from the survey after it and from the recording.

**1. Broken**

- [x] All six chains to pull hang at 45 degrees: `AStratumLever` turns the handle like that of a lever also with `bPullDown`.
- [x] A drop of more than 2.5 m sends the player back even after landing on solid ground (`Landed`, `Tick` in `StratumCharacterBase.cpp`). Wanted after letting go of a ladder: drop to the ground and try again.
- [x] The same rule sent the player back from the stairs in `rim`, and on 2026-12-26 four times after jumping down on purpose. Now 7 m, see "Falling" in `DESIGN.md`. Only pits without a way out have a fall zone, `Tools/run_drops.sh` finds those that need one.
- [x] The broken tongue in the hall of `drain` (`Hall/Tongue`) can be seen but not stood on.
- [x] `Button_Cradle_*` turns the cradle around with every press, so with quick presses it never leaves. Better: it calls the cradle and ignores presses while it moves.
- [x] The last train drives towards the planet, although the shaft lies the other way. Its ride shows 1.1 km for 10.8 km, that of the first train 2.6 km for 9.9 km. Trains may take turns, they need not go straight.
- [x] Locked lift buttons in `rim` look broken instead of "not yet".
- [x] `wheel`: the hoist of L6 was taken for the way on, the only place where the player was lost.
- [x] Things in the distance move along with the train (`line`). The table at the start of the train puzzle pops in. Z-fighting in several places.
- [x] Single stutters of 30 to 75 ms where parts load (`board`, `drain`, `fans`, `seam`, `dawn`, `ring`), 126 ms once in `builders`. They come from playing with `UnrealEditor -game`, which loads uncooked files. The packaged game has none of them (`Tools/run_hitches.sh`), so play that one.

**2. One world, seen from everywhere**

- [x] Everything far away has one true place. Large landmarks stand where they are in the map and can be recognized from every open place, so the player can tell from two or three of them where they are.
- [x] Far more views back onto parts of places the player has been to, or will reach. Cheap stand-ins of the real places (as `Past_*` in `rise` and `Ahead_*` in `chain` do already), made from the real parts, instead of loading them. Done for strata 3 to 6, list in `WORLD_LOOPS.md` (Landmarks). Strata 1 and 2 already look into one real space (`deep`).
- [x] A check that compares every stand-in with the position of its original, and every backdrop with the map: `Tools/run_scripts.sh check_country`.

**3. Hands and controls**

- [x] Levers, cranks and chains are held: the hand closes around the handle and stays on it. Hands are drawn to ladder rungs while the trigger is pressed.
- [x] Walking direction: by the head (as now), by the hand, or kept while the stick is held. An option in the menu.
- [x] Dead zone of the stick as an option, in degrees around straight ahead: 0 (default) to 15.
- [x] Crane in `builders`: a panel with arrow buttons instead of a lever and two chains.
- [ ] All of it tried in the headset, before the next release: first table in `HEADSET_SPOTS.md`. Quickest in the test level, `Tools\play.ps1 -Test`. Tests of the automatic player: `Tools/test_level.sh`, before a release also `Tools/hold_checks.txt`.

**4. Sound**

- [x] More and better feedback when a lever is pulled: hand, teeth, stop, and then the room answers.
- [x] Large things far away are silent. They get their sounds from the table `FAR_SOUNDS` in `Tools/Editor/strata.py`, machines that build from the size of their blocks. How it sounds in the headset is still open.

**5. Looks**

- [x] Dust in the air everywhere, different in every stratum, with an option in the menu. How it looks in the headset is still open, see `HEADSET_SPOTS.md`.
- [x] Dust stays in the world while the player rides, so that it flies past. In closed cabins only outside.
- [x] Dust floats around corners and along walls: the distance map of the engine pushes it aside, in the vertex shader. Not built: swirls behind a lift or a train, streams through openings.
- [x] Indirect light: collected ahead for large halls, at half of the strength of the trial (decided by the user on 2026-12-27). `weights` is the first one, see `INDIRECT_LIGHT.md`.
- [x] Light that bounces in halls whose lamps go on during play: one volume for before and one for after, mixed while the light changes. `blinds` is the first one (2026-12-28).
- [ ] The same in more halls, where it can be seen: strong lamps on large, bright floors or walls. The home room has a light by hand that does the same, only with the user.
- [x] Water and draining in `cistern`: the lake mirrors the lamps of its hall, and foam is drawn into the whirl from the whole lake once the plug is open.
- [x] Trees and plants in `line`: real leaves on twigs instead of diamonds.
- [x] Far views of `dawn` and of the ride in `line`: light falls through the openings of the ceiling in wide beams with slow streaks. Quiet on purpose, `BEAM_CODE` in `build_kit_dawn.py` and the power in `Horizon_Beam_*` make it stronger.
- [x] Streams of air: soft tubes of moving mist in the big open halls, only to look at (the user on 2026-12-28), `p.stream()` in `place_lib.py`. Two in `shaft` and in `chain`, one in `deep` (seen from `descent` and `board`), `line`, `cistern`, `fans`, `dawn`, `mist`, `stacks`, `rise`. The second one in `chain` comes with `Lever_Car`. None in `cell`, `weights`, `drain`, `spiral`, `builders`, `seam`, `blinds`: no room, or something else is the subject there. The falling sand in `wheel` is made the same way now.
- [ ] Low priority, an idea: small drafts at slits and flaps, with dust that shoots out and strips of cloth that flutter. Tried on 2026-12-28 in six places, "doesn't look that bad". Code, assets and a patch are in `Saved/Night/day28/old/wind_small` on the PC of the user.
- [ ] The player body is low priority.
- [x] Levers looked ordinary (3 of 5): 7 of them now move a mechanism beside them, only those for something really heavy (`LINKED` in `place_lib.py`, decided by the user on 2026-12-26). Lifts, lamps and doors have a plain lever. Bursts of steam where something large is let go. How both look and feel in the headset is still open, see `HEADSET_SPOTS.md`.

**6. Content**

- [ ] More physical puzzles like the crane. The first one is in the tower of `chain` (2026-12-26), it still needs the headset.
- [x] `rise`: looking straight up to see where the lift goes was uncomfortable. A second town 800 m ahead now does the same at the same time.
- [x] `descent`: the lines of the lift gauge point to the side with the window.

**7. Soon: the flat screen**

- [x] **A flat version with ray tracing**, in 0.2.0 as a download of its own (idea of the user, 2026-12-25. On 2026-12-27, after the first pictures: "The ray tracing looks much better!"). Optional, VR keeps its 90 fps and its renderer. Places must stay readable and look like the same world in both. The renderer can't be switched in a running game, so it is a second build with its own settings, and the menu restarts into it. How it works and what it costs: `../DESIGN.md`.
  - [x] Settings, second build, line in the menu that asks before it restarts, render resolution.
  - [x] The wall of the seam room lost its ribs, some lamps were missing in the lake.
  - [x] Look through all places and repair what breaks: 477 pictures of all 22 places with ray tracing on 2026-12-28, see section 14.
  - [x] The collected indirect light is off there, or it would count twice.
  - [x] Package both, switch between them in the package, both with the same save.
  - [x] Frame times of all places: 60 fps everywhere at 2560x1440 on High (2026-12-28, table in `DESIGN.md`).
  - [ ] Other graphics cards. At 3840x2160 the ten slowest views take 19 to 27 ms on High, so they need a lower step or render resolution there.
- [x] **The whole game darker** (`stratum.Exposure` -0.75, chosen from pictures on 2026-12-27), "Exposure" and "Gamma" in the menu, categories on both picture pages.
  - [ ] The user judges it in a playtest, on the screen and in the headset: "Darker" in `HEADSET_SPOTS.md`. On the screen on 2026-12-28 with HDR they liked it even darker, -1.0 in the menu, see section 14. The headset is still open.
- [x] **HDR on the flat screen**, optional in the menu, off by default. Never in the headset.
  - [x] Look at it on a real HDR monitor: works and looks good (user, 2026-12-28), only the menu has wrong colors, see section 14.
- [x] **A benchmark for players** in the menu, with a map of its own (idea of the user, 2026-12-28), about 5 fps harder than the hardest spot of the game and without spoilers. See "The benchmark for players" in `DESIGN.md`.
  - [ ] In the headset: `HEADSET_SPOTS.md`. The same fixed flight without following the head, with a warning before (the user, 2026-12-29).
- [x] Options that this PC can't use stay in the menu, dimmed, with the reason (wish of the user).

**9. First stratum again, 2026-12-26** (VR, 19 minutes, up to `Sphere_Deep`)

- [x] Jumping down on purpose sent the player back, see "Broken" above.
- [x] `power`: nobody saw the ring go dark, because the lamps on the walls lit up at the same time. The ring now waits until the player looks at it (10 s at most), everything else comes afterwards.
- [x] The glove held levers at a wrong angle. All levers now end in a bar across, held like a rung.
- [x] Two holes in the world, both behind the hoist in `rim`. `Tools/check_holes.sh` finds holes along a recording.
- [x] Z-fighting on the sills of the tank and at the shutters of the loft.
- [x] A key for marks in the recording: X, D-pad down, in VR a press on the right stick or the D-pad. Two rising notes mean that it is saved, two falling ones that it is not. `Tools/summarize_playtest.py` lists them. Every mark also saves a picture and a text with hands, surfaces, mechanisms, lamps, frames and settings (`StratumMark.h`).
- [x] Dust came through the floor of the fast lift.
- [x] Pipes, boxes and hoses that one can walk through: `Tools/run_scripts.sh check_ghosts` lists them (2026-12-27). What is left in its list is small or a cloth.

**10. Marks of the third run through the first stratum, 2026-12-26** (VR, 22 minutes, 56 marks, all answered by the user). The numbers are those of the marks, pictures and data in `Saved/Playtests/2026-12-26_13-03-46_VR_markNN.*`.

All built on 2026-12-26 and checked by the automatic player and in pictures. The user judges them in the next run in the headset.

Hands and controls

- [x] At a lever, a chain, a crank and the lamp all fingers stretch out before the trigger is pressed, only buttons get a pointing finger. Also with the lamp in that hand, which makes room at once (22, 23, 32, 39, 44, 45).
- [x] The mechanism beside a lever is unfinished from behind, all of them. That of `Lever_Hoist` goes away, what it moves is not heavy enough (21, 22).
- [x] `Button_Short` becomes a lever: it opens a shortcut and should feel like it (50).
- [x] Hands stop at things: laundry, coat, tins, ladder, bottle (1 to 4, 25). They glide over clothes and cannot push them away.

What one can walk through and should not

- [x] Beam across the bridge ladder (14, 15), hoses in the old structure, which one can also walk up and down (26), hanging posts there (27, 28), crates and hoses at the crane (36, 37, 41).

Places

- [x] `cell`: the view through the window looks cheap and flat. It should be stunning, and show the wall of the tank, which stands right there (5, 6). Upper side of the niche is black.
- [x] `rim`, tank: floor at the entrance, also Z-fighting in the corner (7), door frames, pipes and walls inside each other (8, 9, 10), walls that come through the dome (11, 12).
- [x] `rim`, bridge: pipes below its start (13), gap at its end: a metal plate over it or a bend (16), handrail in the wall (17).
- [x] `rim`, hoist: the room below the wheel feels empty (18), fog and wheel cut into the pillars (19, 20), a pillar goes through the wheel (24).
- [x] `power`: handrail in the wall (29), tip of the ring on the bridge (30), insulators look hollow from behind (31), hole above the door (33), Z-fighting at the end of the passage (35).
- [x] `power`: the middle of the hall opens only when the player steps back into it, so that nobody misses the new way (34).
- [x] `crane`: lamps at the corners of the platform float (38), one corner plate of the door is turned wrong (40), loose railing at the stairs goes away (42), the winch is far too silent while it runs (43).
- [x] Loft and lobby: door frame (46), handrail (47), sign (48), hole in the ceiling (49), lamp of the lift without a holder (52), two lamps that stick out of the gauge (53).
- [x] `descent`: the hook gets lamps (54). The sphere stands in the wall, move it to the left (56).
- [x] The far view of the ride: cranes and towers look like boxes stuck together, they need more detail (55). The user has Blender and offers to connect it.

Left over

- [x] (all places were built again on 2026-12-27) `mist` and `stacks` still show the old mechanism beside `Lever_Beacons` and `Lever_Cable`, and in all places after `line` hands stop only at things that also stop the body. Both change when those places are built again.

Ideas of the user, not decided

- Small things that react to a hand, for example fall over. Open question: why can one take the lamp and nothing else (3, 25)? A first example of things to take is in the second level, see 13.
- After the 2 hours: the big lift goes up, and below it comes a second one that leads down into a new level (51).

**11. Marks of the run through the first and second stratum, 2026-12-26** (VR, 32 minutes, from the first door to the tree, 31 marks, all answered by the user). Pictures and data in `Saved/Playtests/2026-12-26_15-35-58_VR_markNN.*`. Four marks in the first stratum instead of 56, 14 minutes instead of 22.

All built on 2026-12-26 and checked by the automatic player and in pictures. The user judges them in the next run in the headset, see `HEADSET_SPOTS.md`.

- [x] `power`: two door frames behind each other at the pillar (1).
- [x] Shaft: more behind the large rectangular opening beside the crane ride, and a frame that does not look like cuboids (2, 3). The hook is too simple and looks untextured (4).
- [x] `weights`: hammock without collision (5), railing and stairs in the wall (7), cut plate and coarse rivets (8), the lever shows its back (9).
- [x] The body: legs stand, also when somebody plays seated, a better model with better textures (6). The hand at the knob of a crank turned by 90 degrees (10).
- [x] `wheel`: unfinished bed (11), wall without texture from afar and a simple round opening (12), a real view through the window at the hub (13), floors that flicker at three doors (15, 20, 21).
- [x] `outside`: loose bars float (17, 18), joint of the cradle (16). After `Lever_Outside` nobody may miss the open door: the user got lost here in the first playthrough (19).
- [x] The space outside looks empty when one looks up, lamps and blocks float (16, 23, 24).
- [x] `board`: rods without collision in the way (22, 29), a cover that floats (25), the plumb bob gets more details and readable marks, the user likes the place (26). The gate with the load that moves past was the second goosebump of the first playthrough, make it stronger (28).
- [x] `line`: tree, soil and plants look untextured, leaves and grass are black from behind. For the user the place says "there is hope" (30, 31).

Left over

- [x] Four tiny spots flickered at the large opening beside the crane ride (`Walls_North_4`, at 10010 -4000 562): its frame lay in one plane with the wall beside it (2026-12-27).
- [x] Fine detail of walls faded out between 35 and 60 m (`SURFACE` in `kit_lib.py`), that was the reason for the wall without texture (12). "Distant detail" now sets how far it goes: relief 60, 120, 180 or 360 m, colors 130, 260, 390 or 780 m, and far away the contrast that is left gets up to 3 times stronger. Without that, nothing could be seen of it. High costs 0.05 ms in stereo and 0.23 ms in the worst view. Open: a look at it in the headset, does anything glitter?

Hands that stop at things are "better than before", levers feel right, what the big levers change was noticed (three questions on the page).

**12. Marks of the short run through `wheel`, 2026-12-26 18:59** (VR, 6.5 minutes, 2 marks, both explained by the user). Pictures and data in `Saved/Playtests/2026-12-26_18-59-29_VR_markNN.*`.

- [x] `wheel`, bottom of the hall: the bridge from the foundation to the stairs at the wall looks clipped into the ground and the round hall (1). It is the last plate of `Stairs/Landings` ("From the last landing over to the foundation" in `place_wheel.py`): it runs diagonally into the foundation, 0.7 cm below its surface, without a joint, and its railings go on over the ground. It needs a real end on both sides: a support, a threshold, railings that meet. Both bridges now meet the ground square, with a threshold and railings that end at posts.
- [x] `wheel`, second ledge: the rooms behind the round opening and behind the window need details, "they look very cheap" (2). Both are only painted by a material (`HOLE` and `ROOM` in `build_kit_wheel_views.py`). Build them for real, like the hall behind the window at the hub (`behind_the_port()` in `place_wheel.py`). Built as a workshop and a shaft. The old meshes and materials (`SM_Wheel_Hole_View`, `SM_Wheel_Room_View` and their materials) are not used any more.

Seen in the recording by Claude, not decided

- [x] `Lever_Wheel_Gate` was missed at first: the user stood 2 m in front of it, ran on to the closed gate and came back, about 38 seconds. In the run before it was found at once. A pipe with small lamps now leads from the gate to the lever, and the lever has a light of its own.
- [x] The falling dust in `wheel` shone in the dark hall (`M_Wheel_Fall` ignores the light around it), from close by it looked like a curtain. Dimmer now.

**13. The first player who did not know the game, 2026-12-26 19:37** (VR, 34 minutes from the start to the hall of `weights`, 19 marks, 1 fall). Recording in `Saved/Guests/nxtman`. He answered 55 of the 61 questions on the survey page. 4 of 5 for fun, "especially the scale of the world", he would go on at once. The best moment was the giant hook. Lowest: sound 2 of 5, the picture 3 of 5, finding the way 3 of 5.

Done for his second level, from `Sphere_Weights` on

- [x] Teleport did nothing although the marker showed that it works, 17 times, 11 of them at the broken steps west of the crane. He gave up on teleport there ("I could not get further"). The aim tested a slimmer body than the teleport itself. It now settles the whole body on the step first (`SettleBody`).
- [x] Teleport with the trigger, "way more intuitive for me": in teleport mode, holding the trigger with a hand that has nothing to use aims, letting go teleports. The stick works as before.
- [x] "The wind sounds are way too loud and hurt in my ears", at 80% volume. All wind and the rumble are about half as loud (`QUIETER` in `build_sounds.py`).
- [x] The crane: `Lever_Crane` pulled twice within 2 seconds turned the ride around, so the engine hall was missed. It cost about 8 minutes. A mover now ignores a second pull until it has arrived (`bFinishFirst`, on by default).
- [x] The lamp of a button or lever blinks while what it sent is on its way.
- [x] The big lift in the lobby: 20 presses without power, then 4 minutes of searching. It stays dark until it has power, and over its button hang the two signs of the engine hall, each with a lamp that comes on with its lever.
- [x] The gloves looked like polished steel: the surface of every part was read as the one before it in the list.
- [x] "Weird dots on the floor" (16): cut ends of wall pipes that came out of the first ledge.
- [x] His one wish, "More detailed models. Especially cables, pipes and gears" (9, 12, 14, 17, 18, 19): new wire rope with strands, pipes with flanges and bolts, gears, rope wheels and the coat (`build_kit_fine.py`). They replace the old ones in all places.
- [x] "Lift pulled by nothing" (15) and "walls zipping by in the elevators": every lift from `crane` to `board` now has ropes, rails and shoes that one can see, solid sides where a wall passes close by, and `Lift_Short` is slower (260 instead of 420 cm/s, 4 s longer).
- [x] Lamps that hang in the air or in the wall (2, 3): on the leaning walls of `board` they lie flat, and in every place that was built since they look for a spot without a rib. Ladder holders end at a bar (4, 5). Pipes in `board` and `outside` end in boxes.
- [x] He never noticed the lamp that can be taken along. Whoever has none finds one beside the first stairs of `weights`.
- [x] In the first level: chalk lines ran across a gap in the wall (1), the "pipe" in the ledge above the platform of `power` was the top of the door frame below (11), a window of the station looked at the open side of a ledge (13). The "free-floating catwalks" are the halves of a broken bridge in the shaft, which now hang on ropes from their walls (7), and the landings of the stairs in the far wall reach into it (6).
- [x] Seen in pictures along his next way: the falling dust in `wheel` had a hard edge, and the steps up to the lever of `weights` seemed to hang beside the wall.

Checked on 2026-12-26: both pawns through every place that was built again, the test level, the menu, saving in `crane`, `deep` and `wheel`, teleport up steps, a copy of his own save through all of `weights`, and `weights` and `wheel` in the packaged game. No failures. His next level takes 5.8 to 8.2 ms per frame in stereo (limit 11.1).

Left over

- [ ] Mark 10, "pulled up and down by what": there is no lift where he took the picture, ask him.
- [x] The places after `line` still have lamps from before the search for ribs. They got it on 2026-12-27, when all places were built again.

Not needed after his answers: the return point after the fall is fair, brightness was only tried out and the darkness is part of the mood, the button of the small lift was fun to press, no words is good.

Decided by the user (2026-12-26)

- [x] **Things to pick up:** an example in the second level, because that is his next playtest. He said it three times ("I want to be able to pick up the stuff that's in the world", "Everything's immovable"). Seven things lie beside `Sphere_Weights`, over a rail with 70 m below it, more in `wheel`, `board` and `outside`: stones, spanner, hammer, bolt, pipe, mug, kettle, bucket. One takes, carries and throws them, they knock against things, ride on lifts, and fall for good if they fall deep enough.
- [x] **Music:** no more of it. It is only for a few moments, by design.
- [x] **The long lift** stays as long as it is.

After his next run

- [ ] Did he find the loose things, throw them, take them along? His recording has `TakeThing`, `DropThing` (with the speed in m/s) and `LostThing`. If he likes them: the same in the other places, and the things that only look loose (`SM_Cup`, books, stools, crates).
- [x] Things behind `line` stood on open crates (`SM_Crate_Plastic`, `SM_Crate_Wood`) and hovered in them. Such crates are upside down now, and `Tools/run_scripts.sh check_things` finds the next ones.

**14. Flat test of the user, 2026-12-28** (four starts on the screen with HDR: `wheel`, `weights`, then with ray tracing `cistern` and `fans`. `chain` still has to be played, there was no time). "Looks much better than before already", also some textures. Nothing of the list is built yet.

Menu:

- [x] **With HDR some things in the menu are red**, such as titles, also with ray tracing. Repaired, but only proven by numbers: look at it in the packaged game with HDR.
- [x] Nits in steps of 1. The user wanted 810 as peak brightness and got 800 or 850 (`HDRPeak` has steps of 50, `HDRWhite` 10 with keys and 5 with the mouse).
- [x] Field of view in steps of 1 with A and D.
- [x] A select box instead of the chooser with left and right, where there is a fixed number of options. Has to work with mouse, keyboard, gamepad and VR controllers.
- [x] Yes/no settings as a toggle or checkbox.
- [x] Settings kept apart for VR and flat: picture and volumes are two sets, everything else exists only for one of them. Only the saves are shared.
- [x] The key for marks on X instead of M.
- [x] HDR follows the monitor that the window is on. On one without HDR the picture was washed out.

Light:

- [x] **`wheel` is too bright, probably because of too many lamps**, not because of the light that bounces. It should be so dark that the own lamp is really needed. In the night before, the exposure of `Hall` and `Entry` was raised to 2.45 because the pictures looked too dark: take that back too. The way on still has to be found, this is where a player was lost before. Done on the same day: exposure as everywhere else, about half of the lamps gone or weaker, the ones that are left show the way or a control. The user still has to judge it.
- [ ] Exposure -1.0 in the menu is what the user likes, in `wheel`, `weights`, `cistern` and `fans`, always with HDR. They are not sure whether that is only their taste. Before it becomes the default: look at it without HDR and in the headset, and ask the guest player. Looked at without HDR on 2026-12-28: all 22 places walked at -1.0, 0 failures, 482 pictures. The share of nearly black pixels rises by about half (`wheel` 42 to 61 %, `drain` 32 to 51 %, `cistern` 30 to 48 %). The darkest views were looked at one by one: each still shows a lit target. It is tight without the own lamp in `wheel` (`02_BridgeMissing`, `03_ToTheClamp`, `12_Paternoster`) and at the flap of `drain` (`09_Flap`), where the floor is nearly black. Still open: the headset and the guest player.
- [x] Look for other halls with so many lamps that the own lamp has no use. All 20 places with a lamp were walked with it off and on (`Tools/lamp_use.py`): in none of them. It changes least in `ring`, `cistern` and `chain` (30 % of the middle of the picture), because the halls are larger than its light reaches. The way one stands on gets clearer there as well. It matters most in `descent`, `seam` and `drain` (77 to 94 %). `mist` and `builders` are the brightest places, on purpose.

Ray tracing:

- [x] Steps of quality for ray tracing in the menu. High is the default. The user has not seen Low and Medium in motion yet.
- [x] Some reflections in the water of `cistern` vanished when the camera tilted up or down. The cause is in `../DESIGN.md`.
- [x] Every lamp throws a shadow with ray tracing, with soft edges, and light comes back from every surface. Decided by the user on 2026-12-28 from pictures: "looks far better and more realistic", no added ambient light. 477 views of all places compared: 2 to 22 % darker, about ten were nearly black because their light had come through walls. Lamps moved in `dawn`, `cistern`, `wheel` and `blinds`, and in `stacks` every lamp is a real light with ray tracing. The hall of `blinds` stays darker, the ribs are in the way of the light from the roof: the user has to say if that is right.
- [x] Reflections in the water of `cistern` are there. `fans` is fine with ray tracing.

World:

- [x] The water that rises after the player starts it (played from `Sphere_Spiral`) should make waves while it rises. They run away from where the water falls in and calm down after it has stopped (`M_Water_Stirred`, `Spiral_Waves_*`). Not seen in the headset yet.

- [ ] The user saw more spots to fix but had no time to mark them. They mark them in a later run, so ask for it before the next big round. Recordings of this test: `Saved/Playtests/2026-12-28_01-44-38` to `02-19-34_Flat.csv`.

Menu, decided by the user on 2026-12-28 after a comparison with ten other games:

- [x] Display and Graphics show the picture one sets: no black layer, panel at the left edge.
- [x] "General" is honest and safe: the text of "Quit", "Back to the last light", "Start over" asks in a window and keeps a copy that the menu can bring back.
- [x] VR: one choice for comfort (Calm, Normal, Free), asked once at the first start. On the screen nothing is asked. Not tried in the headset yet.
- [x] A line with the buttons of the device in use.
- [x] One short hint how the menu opens: on the screen at every start until the menu was opened once, in the headset in the question how to move.
- [x] A page "Set the brightness" with two dark places of the game. The pictures hold real light, so gamma, exposure and HDR change them like the game (`Tools/Editor/build_menu_pictures.py`).
- [x] Text size (people will play on a TV), help texts as large as the labels.
- [x] Mouse speed: what was 25 % becomes 100 %, saved values are converted.
- [x] One line for quality on "Graphics" with the frame rate beside it (weaker PCs count).
- [x] What every line on "Graphics" costs, measured, in its help text. Only the edges cost a lot, numbers in `../DESIGN.md`.
- [x] Lines that are not at their default are marked, and one can be set back alone.
- [x] The look, chosen by the user from a drawing: no boxes, light only on the selected line, a dark side with a soft edge instead of a panel, large lines on a calm first page, keys as small frames, short fades, and Barlow Semi Condensed as typeface. In the headset it stays a solid panel. Not seen there yet.
- [x] Languages: English and German (`Tools/build_texts.sh`). Without a choice it is the one of Windows.
- [x] The name of the game once in every new game, in the shaft behind the first door, after the last lamps went out (`build_kit_name.py`, `Name` in `place_cell.py`).
- [x] Check whether anything in the game depends only on a color or only on a sound (2026-12-28, from the files). No color alone. Only a sound: the menu that does not open on a ladder in VR, now the hands feel it too.
- [x] Hard without sound, though not only a sound: the right way at the fork of the ear in `seam` has more light now, and in `chain` a pull at the wrong moment is weaker in the hand and the handle blinks. Not seen in the headset yet.
- [x] Nobody learned that saving failed, it only stood in the log. The first page of the menu says so now. Whoever does not open it still does not know.

Left over from the night before, it had to stop for the playtest:

- [ ] The look: average 6.40 of 10 from the critic, 6.50 with ray tracing, the goal is 8. How a round works, all scores and what is open: [`LOOK_REVIEW.md`](LOOK_REVIEW.md).
- [x] Calmer plaster (damage in groups) and floors worn flat, compared in `blinds`, `rise`, `seam`, `dawn`, `cistern`.
- [x] Walks with ray tracing in all 22 places, 0 failures (2026-12-28).
- [x] Drop test of `line-Sphere_Yard`: no dead ends. 29 ways to jump down from the walkways into the yard, up to 7 m deep, leave out up to 180 m of the way. Whether that is wanted is for the user to decide.
- [x] Flicker check of `chain` and `rim` (2026-12-28): what it marks in `chain` are edges of moving shadows, in `rim` a line one pixel thin on a dark wall edge.
- [x] `ring`, view `RingOriel`: slowest 1 % of the frames 15.3 ms once in the benchmark for the headset. Measured again on 2026-12-28: 9.1 ms, so that was an outlier. 44 views, also of all places with moved lamps and of `line`: 3.8 to 8.7 ms on average.
- [x] Switching ray tracing in the menu forgot the place of `-Start`, now it is handed on (`StartOther` in `StratumRayTracing.cpp`).

**15. Full playthrough on the screen with ray tracing and HDR, 2026-12-29** (89:30 minutes, 161 marks and 20 questions, all answered by the user on 2026-12-30). The numbers are those of the marks. Right as it is, don't touch: how dark it is as a whole, HDR, the menu, the streams of air, the beams of light, the length, little music, the loose things, and the planet ("the most epic moment of the game"). Strong places: `rim`, `weights`, `wheel`, `line`, `drain`, `cistern`, `fans`, `blinds`. Weak ones: `crane`, `descent`, `spiral`, `mist`, `chain`, `rise` (also a bit too bright). The user wants first: far views, light where it is too dark, more detail close by, then the next release.

Rules that came out of it:

- [x] **Orange lamps are the trail of the player, white ones light rooms.** An orange lamp is dark until the player comes near, then it stays on, so there is a trail of them behind the player that nobody ever explains. In a view of a place where the player has not been, no orange lamp is lit (9). White lamps are on from the start, or all go on at once when a room is entered for the first time. This is also the answer to the places that are too dark to walk (4, 12, 13, 15, 16, 17, 20, 38). First in `cell` and `rim`, look at it, then everywhere. Built in all 20 places on 2026-12-31 (`AStratumTrail`), 307 lamps, compared from 169 entrances and spheres.
- [x] **One pull is one answer.** Nothing in the game needs more than one pull at the same control. The riddle in the tower of `chain` broke that: the user did not see that the first pull was right, went all the way back to look for another trigger and was frustrated. It gets another riddle, best on the bridge between the two weights, where they expected one (122). Built: the scale in `chain`, one pull at the end.
- [x] **Buttons, levers, wheels and chains show that they can be used** on the screen: a glowing outline and the key to press (1, 5, 10, 44). Maybe not needed in VR. Built: key hint for all, outline for buttons and levers only. On wheels and loose things its lines were not clean, see "After 0.2.0".
- [x] A jump down to solid ground does not send the player back, also not down a whole flight of stairs (18). Built, see 16.

Things to do and use:

- [x] The cord of the lamp at the start answers when it is pulled too early, and looks like a cord (1). Built on 2026-12-31.
- [x] The own body throws a shadow of the lamps in the world (2, 3). Built on 2026-12-31. On the screen only.
- [ ] Telescopes can be looked through, on the screen and in VR, and get a better model (141, 148). There are more of them in other places.
- [ ] All small things that look loose can be taken, like the tools in `weights`. Throwing with the mouse gets better. The small tower of scrap falls apart when the hammer hits it (47, 48). The light on a thing in reach is much weaker, the bucket looked like glass (43).
- [x] Short music when the title appears in the shaft (7). Built on 2026-12-31.
- [x] The water that drains needs a better sound, and one should see it without turning around (65, 66). Built on 2026-12-31.
- [x] The ropes of the crane move with the machine, from the drum to the lift (32, 33, 34, 40), and its wheels turn (35). Built on 2026-12-31. The wheels under the gantry were not seen turning yet, beams hide them.
- [x] The lever in `weights` stands more to the right and shows what it is connected to (41). Built on 2026-12-31.
- [x] A sphere at the right wall at the foot of the leaning wall in `wheel` (49). Built.
- [x] The crane in `dawn` lays the plate faster (96). 24 instead of 46 s.
- [x] The unfinished house in `mist` has a lift and a button, but no purpose (105). Built on 2026-12-31. It has one now, the way is not longer.
- [x] The pipe one lands on after the station is hard to hit: wider, and no cable in front of it (19). Built on 2026-12-31.
- [x] The end: the user was not sure whether it is over. Built on 2026-12-31. One pull, the card "Home again", and something to look at on the way home.
- [ ] Crane puzzles like the one in `builders` may be harder elsewhere. There it is right.

Far views, the most frequent wish. They are liked, but look like stacked boxes:

- [x] `wheel`: cranes with more detail, and buildings like gothic cathedrals, some hanging upside down (51). Built.
- [x] `dawn`: like modern, futuristic cities instead (95, 97). Hanging houses must not end in the air (98). Built.
- [x] `line`: more shapes close to the ride and round cables (56, 57, 58), tunnels with things that rush past (55, 151), the vessels become ladles full of molten metal (54). Built.
- [ ] The rest: `drain` (63, 64), `fans` (89), `stacks` and `chain` (106, 109, 111, 112, 113, 116, 120, 121, 123, 127, 128, 129), `blinds` and `rise` (137, 147, 149).

Too simple close by: the big wheel in `rim` (14), cable and drum (21), insulators (22), hose of the crane (31), rope on drums (32, 150, 158), train from outside (59), walls and puddles after the lake (67, 68, 71), lamp (77), washing on the line (79), blades (83, 86, 87), cloth (88), kite (93), lever of `mist` (99), terrace (100), sacks (132), bench (131), basin (143), plant (146), doors of the train (152), bag (156), lamp housings (157), shutter (160).

Broken, all causes were found in the scripts (`Saved/Night/marks_page_3/PROVEN.md` on the PC of the user): 20, 23 to 30, 36, 37, 39, 42, 45, 46, 50, 52, 53, 60 to 62, 69, 70, 72 to 76, 78, 80 to 82, 84, 85, 90 to 92, 94, 101 to 104, 107, 108, 110, 114, 115, 117 to 119, 124 to 126, 130, 133 to 136, 138 to 140, 142, 144, 145, 153 to 155, 159, 161. In the last train something at the other side of the corridor moved along with it (152).

**16. Second run of the first player who did not know the game, 2026-12-31** (VR, 46 minutes from `weights` to the start of `spiral`, 20 marks, 20 falls, then 10 minutes in `blinds` from `Sphere_Center` on, 1 fall). Recordings `Saved/Guests/nxtman/Saved/Playtests/2026-12-31_11-23-14_VR` and `12-10-24_VR`. No answers of his yet: what a mark means is a guess, except where the picture shows a defect.

He needed no help and was as fast as expected (45:47 instead of 48:02 minutes). He took loose things 12 times and carried two of them through half a hall. In front of the planet he stayed 4:45 minutes after the last lever, almost two of them on top of the railing, then he jumped. 96 of 100 frames held 90 Hz, slow were only the first 40 seconds behind the menu. New setting: height +20 cm.

Defects, seen in his pictures

- [x] 19, 20 `spiral`: the drums below the float turn into slivers from 7 m on (LOD). Repaired.
- [x] 16 `cistern`: the pale lines of the old water stand off from the pipe like torn paper. Repaired.
- [x] 1 `weights`: the red sleeves of the ropes float above the weight. Repaired.
- [x] 2 `weights`: the rope ends free in the air just above its lamp box, after `Lever_Weights`. It goes into the slab of `descent`, without a collar.
- [x] 7 `board`: two thick ropes end cut off in the air at the ledge in front of the closed door. Repaired.

From the recording and from the user, who watched him. Decided by the user on 2026-12-31

- [x] A fall leads to the last VISITED checkpoint, and a checkpoint that is visited again counts again, with its sound. Reason: `board` after `Lever_Supply`, 3:30 minutes. He jumped on towards the start instead of turning around below the window, and was put back to the START of the hall three times. From there he went back into `wheel` and rode the paternoster. Built (`FStratumWayBack`), with ten new spheres.
- [x] `board`: he jumped off the lift too early and lost track, here he needed a little help. The lift comes back by itself. Built.
- [x] `Weights_Hoist` without power: pressed 13 times in 11 seconds, although it clicks and flickers. Its buttons get a cover until it has power. Built.
- [x] The water is too loud, said by himself. 11 to 16 dB quieter, as loud as steps or quieter. At the lever of the plug something else is loud, probably the winch.
- [x] Setting "Always run". He pressed the stick 245 times. Built.
- [x] 4, 5 `wheel`: he wanted to make the small tower on the table collapse with his hands. Marks 47 and 48 of the user: with a thrown hammer. 3: the mug in the niche can't be taken. Wave of small things. Built (`AStratumLooseStack`), also the small things of `wheel` and `outside`.
- [x] 9 `line`: ladder at a wagon. Climbable only if the riddle of the wagon levers can't be skipped over the roofs, otherwise no rungs. No ladders any more: over the roofs every lever could be skipped.
- [x] The end of the game: one pull at the cord, not two. A lamp that has to be turned off again would confuse people. Built.

At nearly every far view he said "wow", with some points of criticism that he wants to write into the survey. Nothing about anything being too bright.

Highest priority, said by the user after his run: jumping down stairs put him back, and that frustrated him

- [x] Eight of his 20 falls were jumps down stairs or steps (`wheel` 1, `board` 3, `cistern` 4). In a fall zone a fall counted from the height of the jump, 2.5 m, and did not see the steps below. It now counts from the last ground below the flight (`FollowWayBelow` in `StratumCharacterBase`). All eight were replayed from his recording with both pawns, he lands and goes on. Real holes beside stairs still lead back. Tests: `Tools/strata_stairs.txt` and the loop `Stairs` of the test level.

After two resets at the first stairs of `cistern` (one there was a jump from the rim of a basin, that is a hole) he jumped into the lake four times within 14 seconds, maybe out of anger. Real holes were `board` 19:03, 20:53, 21:12 and 21:16 and `cistern` 42:07 and 42:24.

Survey, answered on 2026-12-31 (`Saved/Guests/nxtman/survey_1231.json`). First run against second run: fun 4 and 4, picture 3 and 4, sound 2 and 2, finding the way 3 and 2. Best place: the city behind the window of `wheel`. Planet 3 of 5, taking and throwing things 3 of 5. Not answered: what he would like to do at the planet, what to change first, whether he plays on.

- [x] 6 Being put back: "I got teleported randomly and was mega confused. That happened a couple times and I hated the experience every time." He did not understand that he had fallen. Stairs, last visited checkpoint, and a fall gets clear without text (decided by the user): one drops into the dark a bit longer, with an impact, then the checkpoint beside one lights up and sounds. Built.
- [x] Water "way too loud", in the pipes and at the lake, also after the lake is empty (18). See above.
- [x] The planet: "wow, a tiny planet", because it looks far too close in VR. Without the headset, on the flat screen, it looks better to him, so it is the stereo effect. Decided by the user: find the wrong depth, nobody may be able to count the polygons of something so far away, finer textures on the metal construction around the planet, and its ribs form a sphere around it instead of a cylinder. The moment itself, colours and the place in the picture stay. Built. The depth for both eyes was right before, measured with the eyes 6.4 m apart. So it must have been corners, coarse plates and large lamps. Only a headset can tell.
- [x] 15 `drain`: the own lamp was on but gave no light until he turned it off and on. The recording proves it. Repaired: it shared a shadow channel with another lamp (`UStratumLampLink::KeepApart`).
- [x] A held bucket has a fixed turn that feels weird. Things are held as they were grabbed. He wanted to take many more things, also the parts of the small tower. Built.
- [x] Ride through the tunnel: a bit uncomfortable. Decided by the user: it starts and brakes more gently, and there is a comfort setting "Calm rides", off by default. Built.
- [x] 8 lamps on the small wagons look wrong. 9 ladder. 11 the heap in front of the wagon can't be recognised. 12 `line`: hole above the stairs of the station with a view into the empty world. 13 a pipe floats across the tracks, the same view as mark 56 of the user. 14 `drain`: the lamp sticks through its cage. 17 `cistern`: gaps at the pillars. All repaired.

**17. After 0.2.0** (what was left on 2026-12-31)

- [ ] What the user says after the full run in the headset, list in `HEADSET_SPOTS.md`.
- [ ] Measure the frame times in stereo again (skipped before 0.2.0, decided by the user). With the whole trail lit, 20 views needed 4.3 to 9.7 ms on 2026-12-31, the slowest 1 % was 12.0 ms in `403_FirstView`. Not measured: `descent` (437, 438), the last version of the planet, `chain` (542, 543), street and roof of `rise`, 627. The rooms of the benchmark for players (9.8 ms before) have to stay harder than the hardest spot.
- [ ] Not tried by the automatic player: the trail of lamps in the ray tracing build, a teleport in VR past a lamp (does it still go on?), going back to an earlier light with half of the trail lit.
- [ ] Telescopes one can look through (141, 148), decided for after 0.2.0.
- [ ] Throwing with the mouse: a tap takes, a tap puts down, holding winds up and throws. More small things that can be taken in the other places.
- [x] **At home many things still can't be taken and thrown** (the user on 2026-12-31, marks 2, 4, 5 and 6 of the run at 22:39). Built on 2027-01-01, in every place, see 18. It was: the cans on the kitchen shelf, kettle, mug, plate, radio and candle on the table, the pile of books on the stool, the mug on the desk in `model`. Most of them have a loose twin already (`TWINS` in `loose_lib.py`), but `cell` is not in `TWIN_PLACES`. The cans need one.
- [ ] **The benchmark page is too technical** (the user on 2026-12-31): it should show a graph of the frame times, and values that somebody who only plays understands at once. Today every room has two numbers in ms.
- [ ] Outline on wheels, chains and loose things. The inner ring on the button of the works, the small white spot at the handle of levers.
- [ ] Far views: 106 (`stacks`, still almost only mist), 112 and 116 (`chain`, pale block with a regular grid of windows), 56, 127, 147 (only a little better). 89 and 151 were not seen in a picture.
- [ ] `rise`: slight flicker on the far walls (`Outside_Front`) and at `Drums_Exit`. 131: small dark wedges at the foot of the pillar.
- [ ] Things that stick into each other: umbrella and suitcase in `mist`, two baskets each in `stacks` and `dawn`, suitcases and a cart in `chain`, kettle and stove in the room behind the window of `wheel`, where a plant also hovers 12 cm above its bucket.
- [ ] Walls of the shaft and of iron have the same open ends at pillars that `cistern` had (17). The repair in `wall_lib.py` works there once their kits are built again.
- [ ] Dead ends after a jump, all known since 2026-12-28, each needs a look (they may be none), a ladder or a fall zone: `fans` from (971868, 3904, -47254), `drain` from (950510, 26097, -45610) and (950519, 21552, -46265), `cistern` from (968496, 23612, -50387), `dawn` from (994427, -37177, -34714) and (995242, -37177, -34715), three each in `descent` (pit of the lift) and `power`.

**18. The full run in the headset of 2026-12-31** (23:32, 66 marks, answered by the user on 2027-01-01 in `Saved/stratum-answers-4.txt`)

What was right: "Always" is the best way to run, the arrows at the sliders, the orange lamps, the vibration, the red bridge, the crane was clear. The views into the distance are mostly liked.

Built on 2027-01-01, to look at in the next run:

- [x] Parts without a surface: cables, ropes, rubber, pipe bends, cloth, blanket, mattress, benches and floors of wood (13, 15, 21, 25, 26, 28 to 31, 36, 43, 44, 48, 51, 66).
- [x] Brackets of pipes showed only some of their sides (6, 7, 8, 23). They are a mesh of their own now, and only where something is close enough to hold them.
- [x] `power`: a slit above the window (9, 12).
- [x] `rise` and the trains: nearly nothing threw a shadow in the lamp of the player (53 to 58), because it was switched off for everything that moves. The first repair changed nothing: a place that is built again uses what is in the level already, and that keeps every property its script does not write. Now `cast_shadow` is always written. Costs 0 to 0.4 ms in stereo with the lamp on, the hardest view of `rise` takes 6.7 ms. `Tools/run_scripts.sh check_no_shadow` lists what throws none.
- [x] Orange lamps were missing beside the way, above all on the way back from the planet (4, 5, 19, 62 to 65). Those at the ring stay dark until the power is on.
- [x] The city behind the windows of `weights` was not loaded yet (18). A static wall stood in the door of the train and hid the one that passes (59). Seen from the train, the bridge in `yard` looked as if it was not loaded, its deck is planks now (20).
- [x] The gate at the lake opens sooner (22).
- [x] Things to take in every place, not only twins of a few (1, 2, 11, 14, 16, 17, 53 and the home).
- [x] Parts in the air or turned wrongly (10, 21, 24, 27, 32, 35, 37, 38, 46, 47, 60, 61). `Tools/find_floating.mjs` finds them, see `WORLD_ROUTE.md`. Along the way of this run the list of what is more than 4 cm off within 4.5 m was gone through and the real ones repaired, not every one of them was looked at in a picture.
- [x] The puddle in the mist, moss, leaves and the tree (33, 34, 52).
- [x] The cities far away: four kinds of facades, pipes and stains on the walls instead of the same windows everywhere (39 to 42, 45, 49, 50).

Open:

- [ ] Sit down on a chair (1), the user wanted to.
- [x] One of the two falls of 9 m (`board` at 26:40, `line` at 31:08) was not on purpose. The user does not remember which one and said on 2027-01-01 to ignore it. Nothing is changed there.
- [ ] `find_floating.mjs` only looks at one place at a time, so what is held by the neighbour is listed too. Small rivets of iron walls stand up to 6 cm off.
- [ ] `fans`: the plate behind the lever for the wind shows fine stripes and dots from less than a meter away (at 971044, -1026, -47487, 3014.73 s of the run). It was like that before this round. It is not a shadow and no second surface lies in its plane, so probably `M_Bar_Block` itself.
- [ ] The facades far away cost 0.1 to 0.45 ms more on the graphics card (stereo, `403_FirstView` 8.55 -> 9.0, all others under 7.5). All views stay under 11.1 ms on average. If the headset stutters at the first view, begin there.
- [ ] Small things that still throw no shadow because they only hang or lie there to be looked at: boots and broom in `cistern`, the crates and hoses on the gantry in `crane`, the washing in `spiral`, the tarp in `fans`. `check_no_shadow` lists them.

**8. Ideas after the night of 2026-12-26**

From Claude, checked against the recording of the first playthrough. The user wants them kept here (2026-12-26), none is decided yet. The world must not get longer because of them.

- [x] **`spiral` gets something to do.** Built on 2026-12-27: `Lever_Float` lets the drained water in through the sluice, it lifts a float with the player about 9 m up along the wall, and the ring of ramp below it is under water for good. It replaces most of one turn of the climb. Whoever stays below or falls in later comes back on the ramp above (`StratumWaterZone`). Not seen in the headset yet, see `HEADSET_SPOTS.md`.
- [x] **The own lamp is needed once.** Built on 2026-12-27: below the well stair of `drain` lies a round room without any light where five small pipes begin. Only the old paint tells which one goes on, the others end after a few meters. Who has no lamp gets through by trying. To judge in the headset: `HEADSET_SPOTS.md`.
- [ ] **Levers with weight.** The handle of a heavy lever follows the hand more slowly and pulses harder, on the flat screen the button is held longer. In the headset first: the glove must not come off the handle, and light levers stay as they are.
- [ ] **The stretch before the planet.** From `Sphere_Hollow` to the first crank in `blinds` it took about 8 minutes in the first playthrough, maybe with a pause after loading. The puzzle in `chain` adds 1 to 3 (a new one since 2026-12-30, the scale). Look at the next recording. If it drags, shorten the second cable car ride, not the puzzle.
- [x] **Somebody else plays the first 30 minutes**: done on 2026-12-26, see 13.

**Keep:** the planet with music and lights (6 of 5), the big wheel, the window that opens onto a far view (probably the shutter in `board`), the stamping machine in `weights`, paint that only the own lamp shows, its arrows and the small views as a reward on wrong ways, `fans`, the first hour as a tutorial. No need was seen for the ways back, though all four unused ones were noticed.

### What only a person can still tell

1. **The new hands and controls**, then the other spots that were changed since: `HEADSET_SPOTS.md`.
2. **Where does somebody get lost or bored who has never seen it?** The first player got lost only in `wheel` (changed since). The judges found the way unclear in the first half of `stacks` and at the ledges of `builders`. Every playthrough is recorded, `python Tools/summarize_playtest.py` shows the time per zone.
3. **Playing seated, and with the body on** (menu). There is no feedback on either yet.
4. **The flat version without ray tracing from the first door to the end.** The user played the one with ray tracing on 2026-12-29 (section 15), without it only the automatic player has done that.

### Before the next release

- [ ] The zip file stays below 2 GiB, the most that GitHub takes per file of a release. `Tools/release.sh` prints the size and fails above the limit. 0.2.0 had two files, 1.00 GiB and 0.99 GiB for ray tracing. Since 2026-12-31 everything is in one, with 1.76 GiB: the plugin `NNEDenoiser` is off, whose models only the path tracer uses (227 MiB in both builds). The older maps are out of the package since 2026-12-26, which saved 76 MB.
- [ ] Only if it goes over the limit again: the build for ray tracing becomes a patch on top of the normal one, not a whole game of its own (decided by the user on 2026-12-31). About 340 MiB of the content and 80 MiB of programs are the same in both, byte for byte, so together they would have about 1.35 GiB and still fit into one file. If even that is too much, the patch gets the second zip file. Not tried yet.
- [ ] The round in the headset, first two tables of `HEADSET_SPOTS.md`. 0.2.0 went out without it, decided by the user: a 0.x version may have minor problems.
- [ ] Benchmark for players: compare it with the hardest spots again (`DESIGN.md`), and run it once in the Shipping build. Does its page still name the limit there? Compared on 2027-01-01 for 0.2.1: still a little heavier than the game, 10.5 against 9.0 ms in stereo and 15.5 against 13.6 ms with ray tracing.
- [ ] Everything the automatic player can test: all places with both pawns, all loops, saving, menu, stray, then the packaged game. With 6 or more games drawing beside each other, two checks run out of time that are fine alone: the HDR page of the menu test (420 s), and loop `L4`, whose door waits until the place behind it is loaded.

## Known weak points

From the fresh judges and a first-time player who only had the pictures. What they found in their last round was changed on 2026-12-25, before the first playthrough (looks of `rim`, `power`, `crane`, `chain` and `builders`, own walls per stratum, the ceilings, the yard of `line`, new things in `seam`), no judge has looked at it again since.

- **Three dark places in a row:** `drain`, `spiral` and `fans`. `spiral` has a color of its own, and since 2026-12-26 two landmarks that one sees from below: washing on a line right across the tank, and water that seeps out under its window. Since 2026-12-27 one rides a part of it on the rising water. It is still long without a wide view.
- **The tube lamp with three segments** is in every stratum. Since 2026-12-27 each has its own housing around it.
- **Old random plates** are gone from everything one sees for longer than a moment (2026-12-27). The shaft has walls of its own, `build_kit_walls_shaft.py`: `SM_Wall_Shaft_A` to `_C` for flat walls, and the style `shaft` in `round_place.py` for radius 12, inside and outside (tank, pillar, station). Cast ribs from top to bottom, courses, large slabs. Every view into the shaft got faster in stereo, up to 0.9 ms, `403_FirstView` went from 8.5 to 8.3 ms. The old ones are left in `cell` (`Gap/Walls`) and at the oldest parts behind other things.
- **The own lamp is never really needed.** The first player got through without missing it anywhere, only the old paint asks for it. Since 2026-12-27 there is one dark room in `drain` that asks for it.
- [x] **White streaks on black water after the train ride** (`drain`, `cistern`): gone since 2026-12-27. While the train passes, `AStratumLoadArea` hides all of `drain`, also its reflection captures, and brings it back a few parts per frame. In Forward an object looks once for its capture, when it is added. Water that came back before its capture found none, was never asked again and mirrored capture 0, the lamps of the cabin. Captures stay visible now. Only a test that rides the train and walks on shows it, a walk that begins at `Sphere_Line` never did.
- **Indirect light** is missing everywhere, see "Looks".

**Review of all route pictures (2026-12-27).** Two agents looked at every picture of the way and listed 41 flaws. Fixed on the same day: lamps without a housing (`line`, `mist`, `stacks`), rods of the pier that hung from nothing, ropes in `rise` that ended in the air beside bare drums, braces of the ride frames in `builders` the wrong way round, walled-up windows in `dawn`, clamps in `power`, dark blocks side by side on the edges of slabs everywhere, half of the lit rooms in `stacks` and the sacks in `chain` drawn inside out. Left:

- [x] `drain`: a hard edge between two water surfaces. It is one now, because an object of water mirrors one picture only.
- [x] `cistern`: water lines on the wall were ribbons with corners.
- [x] `cistern`: rectangles showed through the falling water at 22. It covers what is behind it now (`build_kit_basin.py`).
- [x] `spiral`: the falling water had mist at its foot but no rings. It splashes on the floor and on the water now, and there are rings (`Spiral_Splash`, `Spiral_Rings`).
- [x] `fans`: the large plain bulkhead looked like camouflage. Gone with the new textures.
- [x] (since the game is darker, it can't be seen from there any more) `wheel`: a plain block with a sloping cap in the hall (24_LookingBack), the back of the window of the long lift (`View_3` in `place_descent.py`). The disc of haze at a pillar (18) is gone.
- [x] `line`: a zigzag line where the dome meets the wall. A cornice covers it.
- [x] `rise` and `blinds`: the towers a kilometer away had large blurry smudges (`rise` 07, `blinds` 14 and 19). Since 2026-12-27 their dirt has edges and the noise along walls is gone, but some walls are still soft. The warm glow in 02 is the lantern outside the window, that is right.
- [x] `stacks`: the nearest thick cable of the tree had a hard kink.

**A critic that rates pictures (2026-12-27).** An agent gave 44 pictures 5.9 of 10 on average (light 6.0, materials 5.3, detail 6.0, composition 6.4, believability 5.9). What came out of it, all in shaders and without a cost in stereo:

- [x] Rust looked like camouflage. It needs a reason now: a corner, an edge, dripping water, a floor (`Cause` in `build_surfaces.py`). The big pipes have a material of their own with stains along them and the trace of the water (`M_Pipe`).
- [x] Large surfaces had one tone. Damp places on ceilings, dirt at the foot of walls (`Damp`, `Foot`), stains on walls up to 130 m away instead of 60, layers and lime on the fresh concrete of `builders`.
- [x] Lit windows of `rise` were plain plates. Behind them are rooms now, only drawn (`window_lib.py`).
- [x] `line`: a glowing slit and galleries of the vessels behind the window floated in the air.
- [x] Every stratum has its own housing for its lamps now: straps, a wire guard, a drip hood, blades, a slim frame, an enamel shade (`LAMPS` in `place_lib.py`, `build_kit_lamps.py`).
- [x] A second agent compared old and new pictures without knowing which is which: new better in 15 of 25 pairs, no difference in 6, old better in 4. What lost is fixed: streaks across flat ceilings, half transparent rust like dried mud, stretched pits in the pipes, opposite walls that mirrored each other. The wide fall in `cistern` has strands and an uneven upper edge.

- [x] New textures of steel, paint, plates and concrete (`build_textures.py`), after a study of four scans: about 95 % of a coat is whole, it comes off along broken edges in few places, and thin rust runs down from there (`Islands`, `Runs`). A first try with single scratches lost the blind comparison, they looked like dabs of a brush. Concrete has pores and sand now, and weaker clouds.
- [x] `power`: a wall that is really broken instead of stairs of blocks, a rim with small lamps around the well, a workplace with things on it, hatches and puddles in the passage, and a tower of pipes and stairs in front of the far wall of the shaft (`build_kit_riser.py`).
- [x] Chairs, tables, crates and other things on a floor have a soft contact shadow (`build_kit_contact.py`, `CONTACT` in `map_lib.py`).
- [x] The lamp on the flat screen is held at the height of a hand, so things throw shadows one can see. The lamp in VR is as it was.
- [x] `rise` and `fans` have the detailed far towers of the other places. Stains on walls beyond 100 m have a border instead of being out of focus (`M_Planet2_Built`).
- [x] Third blind comparison, everything of the day against the evening before: new better in 23 of 28 pairs, no difference in 4, old better in 1 (`stacks` 14, extra seams on the posts). Frame time in stereo +0.01 ms on average.
- [x] From the same judge: edges of concrete break in places instead of along a white line (`Whole` in `build_surfaces.py`), round knocks in plates instead of scribbled ones, a drum of cable with real turns (`mist`, `power`), braces in `rim` that ended in a window, layers in `seam` that shimmered and looked like wood.
- [x] `chain`: air between the near and the far wall of the tower. Haze is not drawn for a camera inside of it, so it hangs above the bridge and 6 m away from the ledges.
- [x] Small slabs on the walls of the shaft stand on braces (`carried()` in `place_shaft.py`).
- [x] Second round of the critic, 44 pictures: 5.91 before, 6.01 after. `power`, which got new shapes, went from 5.93 to 6.29. Its lesson: cleaner surfaces hardly count, shapes and light do. Every view wants one large readable thing in the middle distance, lit from one side.
- [x] So lamps came to where a third of the picture or more was black: `blinds` 08, `builders` 09, `descent` 04, `fans` 08, `seam` 11, `stacks` 20, the underside of the machine in `chain`. The vessels of `line` have ribs, bands and a gallery with a door. Fourth blind comparison: new better in 6 of 10, all large differences among them, old better in 4 by little. Their causes are taken back or halved.
- [x] The new housings had covered the sides of lamps on poles, from behind they looked switched off (`tray=False`, `bare=` in `place_lib.py`).
- [x] Falling water in `spiral` lands in foam and a wet patch, first on the floor, then on the surface (`build_kit_splash.py`). Puddles in `mist` mirror the mist: captures don't know the height fog, which only gets its color while the game runs (`Mist` in `build_kit_mist.py`).
- [x] Third round of the critic: 6.12, the 13 changed views from 5.32 to 5.69 and none worse. What all views shared: surfaces met without a trace. Walls have a strip of dirt at their foot now, 11 km of it, found by rays along the way of the automatic player (`joint_lib.py`, called by `finish()` in `place_lib.py`). Not at open edges, doors and skirtings.
- [x] Its list of single views: a weight of separate plates with straps and lugs (`chain`), niches with pipes (`blinds`), a side pipe behind a grate (`drain`), a cable channel (`power`), a lit door and a platform around the pillar in the shaft, seen from `ring`, a lamp inside the wheel shaft (`descent`), cold light behind the vessels of `line`, a calmer puddle in `mist`. Deep windows and bare bricks on the houses of `rise` were tried and taken back: the user likes the old facades better.

The same critic on all 19 pictures of `power`: 5.9. With the player's lamp 5.1, without it 6.3. It thinks about 7.5 is possible there and 8 is not, and says that light can't be replaced by textures.

## Along the way

- **Traces of people.** Never explained, few, and placed where the player pauses anyway. They tell the story of the world and give a human measure for its size. Every place has one or two, never the same group.
- **Jumps to measure by eye.** The 2 m slabs can only serve as a ruler if a joint lines up with the edge. Today the material shifts them randomly (`SURFACE` in `kit_lib.py`).
- **Moving platforms** as lifts to jump from, and sliding down steep surfaces. Sliding is new movement, starts only when the player chooses to, and needs a comfort check in the headset.
- **Buttons of the Steam Frame.** Menu on "Start" and separate X and Y need the controllers' own profile (`XR_VALVE_frame_controller_interaction`).
- **Stable actor file names.** Every rebuild of a place renames files in `__ExternalActors__` where actors are recreated instead of updated.

## The full game

Things that decide whether 5 hours are possible.

- **Building by hand.** One script per place worked for 2 hours. For changes by a person the kit should also work for placing pieces in the editor. A rebuild deletes them today.
- **Loading while playing** works in `L_Strata`: closed corridors and rides hide it, doors wait until the next place is there, saves load anywhere. The packaged game does not stutter while it loads (`Tools/run_hitches.sh`). Old places seen from afar are stand-ins made for that view, not HLODs, see `WORLD_LOOPS.md` (Landmarks).
- **The giant room** stands since 2026-12-25 (`blinds`): a planet of real size, 12,100 km across, its surface 500 km away, 4.5 to 6.0 ms in stereo. Still wanted: seen from more than one place.
   - For the same reason the planet looks identical from all places within walking distance. If it should show another side, the way between two places has to be a very long ride, or the planet turns slowly.
   - Machines that still take it apart would fit "Still growing".
- **Maglev train** (idea of the user, 2026-12-23). `L_Strata` has two, over 10 km each, fast in the middle of the ride. In a longer game they can connect regions that lie thousands of kilometers apart: nobody can tell in a dark tunnel how far a ride goes, and `AStratumMaglev` can already wait in the tunnel until its destination is loaded.
- **New things over time.** New kinds of mechanisms, movement (grappling hook) and places, so hour three does not feel like hour one.

## Later

- **Giant moving platform.** The first one crosses the mist in `mist`. Another one in the shaft, first only to watch, is still open.
- **Grappling hook** (maybe). Not before the 2-hour part is finished (user, 2026-12-26). Something the player finds and unlocks, which opens new routes and shortcuts. Being pulled is hard on VR comfort, so try a prototype in the headset before designing around it.
- **Performance reserve.** In the headset the GPU needs 10.2 ms per frame on average (SteamVR's own count), 11.1 is the limit. The benchmark shows 5 to 9 ms, because it leaves out the video stream and SteamVR. The slowest 1% of frames stay under 11.1 ms only while the PC is quiet. Next idea: HLOD for distant walls (benchmark views 04 and 08).
- **Mac version, flat only** (idea of the user, 2026-12-25). To find out first: which Macs are fast enough, a Mac with Xcode to build and test on, and what signing by Apple costs, because without it macOS warns players about the download.

## Decided against

- **Dropping a light to judge depth.** It would lead towards an inventory, which the game does not have. Depth is taught by the layout and by sound instead.
- **Features often listed for "AAA" graphics that do not fit this game:**
  - Lumen, Nanite, virtual shadow maps, MegaLights, ray tracing: too slow for VR. For the flat screen there is a second build with Lumen and ray tracing since 0.2.0. Option B in `../DESIGN.md` took 21 ms at full quality, the limit is 11.1.
  - TAA, TSR, DLSS, frame generation: they tend to blur or ghost in VR. MSAA stays.
  - Motion blur, depth of field, camera shake, film grain, lens distortion, chromatic aberration: uncomfortable or distracting in VR.
  - Ocean, forests, weather, time of day, hair, faces, vehicles: not part of this world. The few plants that people left behind are, and they should look better (see "Looks").

## Needs a decision from the user

Two small ones about the lamps, asked on 2026-12-31 and not answered. Both stay as they are until then:

- The lamps on the frame in the shaft, seen from the ledge (mark 9 of section 15), are white and dim. Orange is the other choice. Pictures of both: `Saved/Night/phone/lamps_m09_*` on the PC of the user.
- `Stacks_Second_Line`: from the roof of `stacks` one also sees the row of the way that was not taken light up. It was planned as a moment (`WORLD_PLAN.md`, place 18), but it breaks the rule that orange is only where the player has been.


## Working on the project

Editor closed, Git Bash, project root. Everything about building and testing the world is in `WORLD_ROUTE.md`.

| Command | What it does |
|---|---|
| `Tools/build.sh` | Compiles the editor target. `Tools/build.sh Stratum` for the game target |
| `Tools/build_some.sh <label> <kits or -> <places>` | Meshes, places, then a walk with both pawns |
| `Tools/run_strata.sh <label> whole` | An automatic player walks the whole world. Reports and pictures in `Saved/RouteTests` |
| `Tools/run_scripts.sh build_sounds` | The same way: `build_effects`, `build_textures`, every `build_kit_*` |
| `MAP=L_Strata LIMIT=900 Tools/run_save_check.sh <name> -StratumNoEnding` | Saving and loading, files `Tools/strata_save_*`, written by `Tools/make_save_tests.py` |
| `Tools/test_level.sh` | One of every control and mechanism with both pawns, about 4 minutes, 75 seconds with `RENDER=0`. See `TEST_PLACES.md` |
| `LOOPFILE=Tools/hold_checks.txt PAWNS=VR JOBS=4 Tools/run_strata.sh <label> loops all` | Hands and walking in the world itself, before a release |
| `Tools/run_menu_test.sh` | Changes every option of the settings menu |
| `Tools/run_over_check.sh` | Back to the last light, starting over and bringing the game from before back, over three starts with a save of its own |
| `Tools/run_sound_check.sh` | Records what can be heard at important places and measures it. Plays quietly through the speakers |
| `Tools/check_views.sh <label> <recording> ""` | Replays a recording from `Saved/Playtests` and looks for z-fighting and noise at 3840x2160 |
| `Tools/package.sh`, `Tools/run_packaged.sh` | Packages the game into `Saved/StagedBuilds/Windows`, and walks in it |
| `Tools/release.sh <version>`, `Tools/check_redist.py` | Makes the zip file for players in `Saved/Release` (Shipping, with ray tracing in it), and checks a package for engine plugins that must not be given away |

Playtest of `L_Shaft` in the editor: start it with `-ModelContextProtocolStartServer`, for VR also with `-StratumPawn=VR`. Then run this through `unreal-mcp`, toolset `editor_toolset.toolsets.python_scripting.PythonScriptingTools`, tool `execute_python`, with `'flat'` or `'vr'`:

```python
import runpy
root = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()) + 'Tools/Editor/'
res = await runpy.run_path(root + 'playtest.py')['run'](call_tool, 'vr')
res
```

Every round: change, compile, rebuild, test only what the change can break (table in `../../CONTRIBUTING.md`, "What a change needs"), look at the pictures, benchmark in stereo if something new is in view, then a commit (never a push, the user does that), then headset test steps for the user.
