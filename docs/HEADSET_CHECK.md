# Checking the world in the headset

For a first playthrough. Nothing in here gives anything away. Single spots to look at afterwards are in `spoilers/HEADSET_SPOTS.md`.

PowerShell, project root, SteamVR running:

```powershell
powershell -ExecutionPolicy Bypass -File Tools\play.ps1
```

It starts the packaged game (`Tools/package.sh`), which does not stutter while places load. `UnrealEditor.exe ... -game -vr` does. Saves and recordings are the same as before.

The same command goes on where the last save was made. `-New` at the end starts from the beginning again. Every light sphere saves, take breaks whenever you like: about two hours are a lot in one go. The playthrough is recorded by itself, `python Tools/summarize_playtest.py` shows the time per place afterwards.

Play it like a player and only remember:

1. **Where did you not know what to do or where to go for more than a minute?** And where did you go first?
2. **Where was it boring, where was it too long?** Look at the clock now and then.
3. **Comfort:** everything that moves with you, everything large that passes close by, open heights. Anything that made you dizzy or that you closed your eyes at. The menu has "Dark edges" if you need it.
4. **Hands:** turn and bend them, slowly and fast: does the arm stay with the glove, does the elbow go where yours is? Does the glove sit like your own hand, does the lamp point where you point? Does the hand stay on levers, wheels, chains and rungs while you hold the trigger, and let go when you do? Do they and the buttons feel right, could you reach all of them, also seated? Is it clear what can be used?
5. **Ladders:** climb to the top until both hands pulse, then just let go. Try it once with the stick and once with jump.
6. **Walking and jumps:** do you go where you want to go, or does the stick pull you to the side? The menu has "Walk towards" and "Stick dead zone" (0 to 15 degrees that still count as straight ahead). Did you ever fall where you were sure to make it? Did you come back at a fair place, facing the right way?
7. **Light:** too dark to go on anywhere? Something that blinds? Is your own lamp bright enough?
8. **Picture:** flicker, shimmer on thin parts far away, something that pops in, floats, or goes through something else. Stutter, above all in corridors and in front of doors that take a moment.
9. **Sound:** everything is made from formulas, and its loudness was measured, not judged by ear. What is too loud, what gets on your nerves, where is something large silent?
10. **Body** (menu): look down, crouch, turn quickly. In the way or good?
11. **Which three moments were the best, and which place would you cut?**
