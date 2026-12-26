# The reason for the journey

> [!CAUTION]
> **Spoilers.** This file gives away places, solutions and the big moments of the game. Play it first.

Decided on 2026-12-26. **Everything in the table below is built** (2026-12-26). The idea is the user's: the power went out, and the player brings it back. What was missing before: why one leaves, why one goes home again, why the giant train in `mist` is sent off, and an ending that is less sudden.

**In two sentences.** The light at home goes out, and one can see from where: from the ring, high up on the other side of the shaft. The player follows the dead line to its source, wakes it at the planet, and comes home to a lamp that burns.

**It is a routine** (user, 2026-12-26). The wall of strokes in the first corridor already says that somebody has done this many times before. So it is not a hero who saves the world for the first time, it is somebody who goes out again because the light is out again. That fits what is there already:

- One stroke is one round, not one day.
- The paint in `seam` that answers only the own lamp is the player's own, from earlier rounds. So are the spare lamps along the way.
- The way is another one every time, because the structure goes on building. That is also why the light goes out again and again: it grows over the line and cuts it.

**What the player is stays open** (user, 2026-12-26): a human, a robot or something else, only its shape is humanoid. Nothing may decide it: no voice, no sound of breathing, no mirror, no face. The stove, the kettle and the tins of the first rooms are there already, they may be somebody else's.

Most of the levers already tell this. The lamps of `power` stop right below the ring, `board` has power for one thing only, the planet wakes up, the lamps finish their way from the ring. Only the beginning, the end and the thread between them are missing.

## The thread: one line

One cable as thick as a person, the same in every stratum: dark with a pale stripe, held by brackets, a glass insulator with a small lamp in it every 20 m. **Dead:** the insulators are dark. **Live:** they glow, weak and cold. It runs beside the way at ten places and never shows the way on, because it also goes where nobody can walk. Two states of one mesh, no sign, no text.

## How it goes

| Place | Before | New |
|---|---|---|
| `cell` | One warm lamp burns, the button opens the door | The lamp has a cord. The light sinks in three soft steps, the hum runs down, then it is out. The stove and the cold light from the roof stay, so one can still see. Pulling the cord clicks, nothing else. The button of the door has its amber lamp, as everywhere |
| `cell`, model | A dot of light at the first door, a red thread for the way they planned | The same. Nothing in it hints at the planet, that would spoil it |
| first door | The shaft, the ring is dark with one cold light | When the door opens, the last lamps in the shaft go out one after another, upwards, the ring last. Only its one cold light stays. Five seconds, soft, nothing flickers |
| `cell`, wall of strokes | Thousands of strokes, the last row is not full | The same. A piece of chalk lies on the crate in front of it |
| `rim` | The bridge is broken | The line hangs beside it in a deep bow, torn off its brackets, but not cut: at the end the light at home needs it |
| `power` | Lamps go on and stop below the ring | The same. Beside them the line comes down from the ring, with dark bulbs |
| `board` | Power for one thing only | The three cables start at the line, in a box above the station. Of its bulbs only the one in the middle glows, `Lever_Supply` brings the others |
| `cistern` | Lamps burn below the lake | The line goes down along the round wall into the lake. Every control shows more of it, after the plug its bulbs come on with the lamps |
| `fans` | The wind starts | The third fan drives something: the bulbs on the right wall come on from the fan to both sides |
| `seam`, `builders` | Grown together, being built | In the hall with the plug the new mass has grown over the line. At the crack it is cut: one end hangs out of the west wall, the other one over the ledge at the east wall. This is why the light went out |
| `mist` | `Lever_Beacons` sends the giant train away, nobody knows why | **The train lays the new line.** A drum as high as a house stands on its last wagon. When it leaves, the line runs out behind it, and its lamps go on as far as one can see. From `stacks` and `chain` it hangs on the horizon |
| `blinds` | `Lever_Towers` wakes the planet, music | The line of the train ends at this hall. The lever closes the last gap: first the lights out there, then the line back, towards home |
| `ring` | The lamps run down through all strata | The same wave as at the first door, the other way round |
| home | The end card comes at the first door | The door stands open, the corridor is lit. At the wall one adds a stroke with the chalk. In the room one pulls the cord again: the lamp burns, the hum is back. Then the end card |

What stays unexplained: what the player is, who built the structure, who lived where, and where they all are. The player learns what they do, not what it is all for.

## Rules it has to keep

- No text, no voice, no arrows. The line is not a way sign: where it runs into a wall, the way leads on somewhere else.
- The dark at the beginning stays readable without the own lamp, which comes at minute 6.
- Lamps that go on one after another stay the reward in `power`, `stacks` and `ring`. In `mist` they are far away and belong to the train, as today.
- No flicker, no flash, no camera that moves by itself. Whoever looks away misses nothing they need.
- The first view of the shaft is the most expensive one of the game: lamps that go out there are only glowing surfaces, no lights.
- Loading a save shows the line as it was.

## Decided by the user (2026-12-26)

1. The lamps in the shaft go out in front of the player when the first door opens.
2. The end is at home: a stroke on the wall, then the cord of the lamp.
3. The giant train leaves because it lays the new line.
4. No hint at the planet before `blinds`.
5. The game is made to be played once. Nothing is carried over into a new game, and nothing needs a second round to be understood.

## How the beginning and the end are built

- `Cell_Home` (`AStratumHomeLamp`): `Cell_Dark` puts it out once the player looks its way, or after 9 s. Three steps of 1.3 s, 7 s in all. What the walls throw back turns cold and stays, so the bed and the way out can be seen.
- `Cell_Cord` (a lever with `bCord`) and `Cell_Chalk` are dead until `Lever_Ring` (`After`). Before that the cord only clicks.
- `Shaft_Last` and `Shaft_Last_Ring` (`AStratumLastLamps`): ten lamps at the places where `Lever_Power` lights them again later. `Shaft_Dark` puts them out when the player stands in the door and looks there, `Shaft_Dark_Late` for whoever runs past.
- `Row_Home`: six lamps in the corridor that are dead at the beginning, on with the platform home. With the cord also come six small lamps along the wall of the room (`Row_Cell`), dead until then. `Ending_6` counts from the cord on, 11 s later the card opens. The stroke is not needed for it.
- Pictures of it: `LOOPFILE=Tools/home_views.txt Tools/run_strata.sh <label> loops`. The way home up to the card: `Tools/run_strata.sh <label> ending`.

## How the line is built

- `Mist_Line` (`AStratumLaidLine`): masts, cable, lamps, and the drum on the last wagon of `Mist_Train`. It knows from the train how far it has come, so after loading it only has to know whether it is live. 62 masts, from the hall of the planet (190 m beside `chain`) to 2.5 km ahead of the train. `Lever_Beacons` makes it live after 0.6 s, the train leaves after 6 s.
- Everywhere else: `build_kit_thread.py` has the way of the cable in every place (`ROUTES`) and makes one mesh of it, `p.thread('Fans', 'Row_Thread_Fans', start=...)` in `place_lib.py` adds brackets, bulbs and the light row that makes it live. No lights, only glowing glass.
- `Lever_Ring` wakes the pieces in `power` and `rim` with its own rows of lamps.
- Pictures: `LOOPFILE=Tools/line_views.txt Tools/run_strata.sh <label> loops` for the train and what one sees of it later, `Tools/thread_views.txt` for all other places, dead and live.

## Order of building

1. ~~Beginning and end (`cell`, first door, way home): that alone gives the reason, and it can be judged after ten minutes of play.~~ Built on 2026-12-26.
2. ~~The train in `mist`, and the line at the horizon.~~ Built on 2026-12-26.
3. ~~The line at the other places.~~ Built on 2026-12-26. More places are possible (`wheel`, `drain`, `line`, `dawn`), but it doesn't need them.
