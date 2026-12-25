# Checking the world in the headset

Written on 2026-12-25, before anybody had played `L_Strata`. The first part gives nothing away. The second one does, it is for a look at single spots after the first playthrough.

## 1. The first playthrough, without spoilers

PowerShell, SteamVR running:

```powershell
powershell -ExecutionPolicy Bypass -File "D:\shinigami\Documents\Unreal Projects\Stratum\Tools\play.ps1"
```

It starts the packaged game (`Tools/package.sh`), which does not stutter while places load. `UnrealEditor.exe ... -game -vr` does. Saves and recordings are the same as before.

The same command goes on where the last save was made. `-New` at the end starts from the beginning again. Every light sphere saves, take breaks whenever you like: about two hours are a lot in one go. The playthrough is recorded by itself, `python Tools/summarize_playtest.py` shows the time per place afterwards.

Play it like a player and only remember:

1. **Where did you not know what to do or where to go for more than a minute?** And where did you go first?
2. **Where was it boring, where was it too long?** Look at the clock now and then.
3. **Comfort:** everything that moves with you, everything large that passes close by, open heights. Anything that made you dizzy or that you closed your eyes at. The menu has "Dark edges" if you need it.
4. **Hands:** turn and bend them, slowly and fast: does the arm stay with the glove, does the elbow go where yours is? Does the glove sit like your own hand, does the lamp point where you point? Do levers, wheels, chains and buttons feel right, could you reach all of them, also seated? Is it clear what can be used?
5. **Ladders:** climb to the top until both hands pulse, then just let go. Try it once with the stick and once with jump.
6. **Jumps:** did you ever fall where you were sure to make it? Did you come back at a fair place, facing the right way?
7. **Light:** too dark to go on anywhere? Something that blinds? Is your own lamp bright enough?
8. **Picture:** flicker, shimmer on thin parts far away, something that pops in, floats, or goes through something else. Stutter, above all in corridors and in front of doors that take a moment.
9. **Sound:** nobody has listened to it yet, everything is made from formulas and only measured. What is too loud, what gets on your nerves, where is something large silent?
10. **Body** (menu): look down, crouch, turn quickly. In the way or good?
11. **Which three moments were the best, and which place would you cut?**

## 2. Single spots, with spoilers

Add `-Start <sphere>` to the command above. That never saves.

| Start at | Try | Look for |
|---|---|---|
| new game | Hands, lamp in the right fist, body on in the menu, look down, crouch, turn fast | Angle of glove and lamp (GloveAngle -28, LampGloveAngle -40 are estimates), body in the way |
| new game | First ladder in `rim`: climb until both hands pulse, let go. Again with the stick, again with jump. Let go in the middle | Off at the top without a fall, in the middle still a fall |
| new game | The first two minutes: stove, chalk days, the model of the shaft, stand inside its frame and look up | Does the model make one curious? Is it bright enough? |
| Sphere_Power | The own lamp: hold it close to a wall, then into the depth | Its light is flatter now (LampFalloff): bright enough, far enough, nothing burned out? |
| Sphere_Weights | Jump off a weight while it moves | The jump keeps the speed of the weight now. Does the landing match what one expects? |
| Sphere_Deep | Back up into the long lift, look out of the openings | The space without end: huge, or a picture? Edges when the haze turns blue |
| Sphere_Wheel | Crank, cabins, ledge outside, cradle wound by hand (27 m sideways, open) | Comfort of the cradle, is the crank easy to grab while moving |
| Sphere_Board | Levers with covers | Can a hand reach through a closed cover |
| Sphere_Yard | All four levers of the yard, then stay in the moving row until it stands | Does a door or a grille push the player? Is it clear where to go next? |
| Sphere_Drain | The crack without a bottom, treads at its edge | Height feels right, no stumbling |
| Sphere_Tower | Pull the plug, look down | Whirl and falls in stereo |
| Sphere_Drowned | Down the hole, out to the ledge below the lake, pull the chain on the stage | The water without end: does the mirror hold in stereo? |
| Sphere_Spiral | Leaning walls, platforms | Does the leaning room make one dizzy |
| Sphere_Fans | Fan 3, the axle | Turning blades close to the head |
| Sphere_Rift | Rides on blocks through narrow gaps | Comfort, fear of hitting the head |
| Sphere_Site | Build the way across: two chains move the crane left and right, the lever lets the hook down. Three stones, then cross. Look up while the house comes down | Are both chains and the lever in reach from one spot? Is it clear without a word what to do? The house beside the stairs: impressive or too much? |
| Sphere_Dawn | Down to the roofs, through the attic, up to the lever for the crane. Ride up in the cage while the plate swings over | Gaps between the houses: right for the eye? The plate over the head: impressive or frightening? |
| Sphere_Mist | Platform, or the girder on foot. Hoist to the flat | Jumps with nothing below |
| Sphere_Hub | Outer wall: turn the crank of the cradle with both hands, one after the other | Two hands on one wheel are new |
| Sphere_Roof | The lever 30 m behind the sphere, then the cable car home to the roofs of `dawn` (about 90 s, open on all sides) | Comfort at the mast, and when the other car passes 3.5 m away. If it is too much, one car alone would do |
| Sphere_Chain | Both cable cars | Soft start and stop |
| Sphere_Center | Blinds, balcony, lever, music | Goosebumps? Any jitter on the planet? |
| Sphere_Rise | The town that rises | View must not move by itself |
| Sphere_Ring | Lever, then down with the platform (90 m, 6 m/s, open at two sides), home | Comfort, the ending |

By ear, everywhere: nobody has listened to sounds and music yet. Listen first to: the chimes on the balcony of `chain` (not cute?), the groans of the structure, the pounding that gets louder in the long lift, the wind on the bridge during the train ride, the plate that is laid down in `dawn`, footsteps on wood, metal and stone.
