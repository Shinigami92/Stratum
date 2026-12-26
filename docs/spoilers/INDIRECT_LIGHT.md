# Indirect light: the trial

Built on 2026-12-26 to look at, **off in the game** (`stratum.Bounce 0`), not in Shipping builds. The user decides whether one of the ways goes in. `r.AllowStaticLighting` stays off.

| `stratum.Bounce` | How | Cost in stereo (first room, `weights`) | Good | Bad |
|---|---|---|---|---|
| 1, weak lights | For every lamp nearby, 32 rays find where its light falls. A weak light without shadow stands there | +0.4 / +0.2 ms | Follows lamps that go on and off, nothing to bake | Goes through walls, only the 24 closest lamps, hardly visible in large halls |
| 2, picture of the place | The light from everywhere takes colors and directions from a picture taken where the closest reflection capture is | 0 | Free, no work per place | One picture for the whole place: floors under a bright ceiling glow evenly, also where it is dark. Jumps from one place to the next |
| 3, volume | A script takes a small picture at thousands of points and keeps how much light comes from where. The materials read it | +0.2 / +0.2 ms | The only one that gives depth to dark corners and large halls | Fixed: a lamp that goes on or off needs a second volume. Every material needs the extra code |

Without the trial: 6.28 ms (first room), 7.50 (`weights`). `seam`, without a volume, changes by 0.1 ms or less.

**What one learns from it**
- True to scale the bounce can't be seen. The surfaces are dark, and the light from everywhere (`ambient_intensity` of the moods) is about five times as strong. That light is also what makes shadows flat.
- So the trial turns that light down to 35 % (`stratum.BounceAmbient`) and makes the bounce stronger (`stratum.BounceScale`, 1 or 3 in the pictures).
- Suggestion: way 3 with `stratum.BounceScale 3`, only in the large halls, where the difference is largest. In small rooms today's light is good enough.

**Size:** 100 KB for the first room (2128 points, 1.5 m apart), 245 KB for `weights` (5236 points, 5 m apart). Baking takes about a minute per place.

## Look at it again

Git Bash, from the project folder. Pictures are in `Saved/RouteTests/<label>_Flat_Bounce_*`: 0 is today, 1 to 3 the ways, `strong` is three times as strong.

```bash
export LOOPFILE=Tools/bounce_views.txt PAWNS=Flat
Tools/run_strata.sh L loops List_Cell+List_Weights; MAP=L_Test Tools/run_strata.sh L loops List_Test   # writes down the materials
Tools/run_scripts.sh build_bounce_trial                                                                  # copies them to Content/Stratum/Trial, not in git
Tools/run_strata.sh L loops Bake_Cell+Bake_Weights; MAP=L_Test Tools/run_strata.sh L loops Bake_Test     # Saved/Bounce/*.bin
Tools/run_strata.sh Bounce loops Bounce_Cell+Bounce_Weights; MAP=L_Test Tools/run_strata.sh Bounce loops Bounce_Test
```

In a running game, also in the headset: console, `stratum.Bounce 3`, `stratum.BounceScale 3`. Code: `Source/Stratum/Dev/StratumBounceTrial.h`.
