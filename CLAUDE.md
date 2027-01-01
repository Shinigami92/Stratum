# Stratum

UE 5.9 game, playable on a flat screen and in PC VR. Read `docs/DESIGN.md` for design, scope and decisions. `docs/spoilers/BACKLOG.md` has the current state and what comes next, in order. Finished points move from there to `docs/spoilers/DONE.md`.

- Engine: `E:\Epic Games\UE_5.9`
- Headset: Steam Frame through SteamVR (OpenXR). Standalone Android is out of scope.

## Build

PowerShell, from the project root:

```powershell
$UE = "E:\Epic Games\UE_5.9"
$Proj = "$PWD\Stratum.uproject"

# Editor target. Close the editor first: Live Coding blocks this build.
& "$UE\Engine\Build\BatchFiles\Build.bat" StratumEditor Win64 Development "-project=$Proj" -waitmutex

# Game target. Works while the editor is open.
& "$UE\Engine\Build\BatchFiles\Build.bat" Stratum Win64 Development "-project=$Proj" -waitmutex
```

Live Coding (Ctrl+Alt+F11 in the editor) is fine for changes inside function bodies. After changing headers, `UPROPERTY`/`UFUNCTION` or constructors, close the editor and build the editor target.

## Run

```powershell
$Editor = "$UE\Engine\Binaries\Win64\UnrealEditor.exe"
& $Editor $Proj -ModelContextProtocolStartServer   # editor, with the unreal-mcp server
& $Editor $Proj -game -nohmd -windowed   # flat
& $Editor $Proj -game -vr                # VR, with SteamVR running
```

Logs: `Saved/Logs/Stratum.log`. Check it for errors and warnings after every run.

## Conventions

- Gameplay systems in C++. Blueprints only for assets, tuning and simple wiring.
- World, interaction and game state are shared. Only pawns differ between flat and VR. Shared code must not check which mode is running.
- Every interaction must work with mouse/keyboard, gamepad and VR controllers.
- Never force VR on: `bStartInVR` stays off, and VR starts only with `-vr`.
- Never move or rotate the VR camera without player input. See the comfort rules in `docs/DESIGN.md`.
- Input goes through Enhanced Input. Log to `LogStratum`.
- Epic C++ style, `Stratum` prefix on classes (`AStratumDoor`, `UStratumInteractionComponent`).
- Asset prefixes: `BP_`, `SM_`, `M_`, `MI_`, `T_`, `IA_`, `IMC_`, `L_` for maps.
- New content goes in `Content/Stratum/`.
- Use original names and designs only. Nothing copied from BLAME!.

## Working rules

- Compile after each C++ change and check the log. Verify in the editor before calling something done.
- Test only what a change can break, see the table in `CONTRIBUTING.md` ("What a change needs").
- Asked for a release: read `docs/RELEASE.md` first and follow it step by step. It says what to run, what not to run again, and which commands are for the user.
- The PC is also what the user plays and works on. Say before anything longer than a few minutes how long it takes, and run it with a low priority.
- VR results need a person in the headset: write exact steps and what to look for, then wait.
- Ask before adding plugins or marketplace content, and before large deletions.
- Commit finished work yourself: compiled, tested as far as the change needs it, and `git status` looked through. One commit per topic, message like `feat: ...`, `fix: ...`, `docs: ...`, without spoilers and without attribution lines.
- Never write to the internet: no push, release, issue, comment, upload or published page. Reading is fine. The user looks at the history and pushes. Don't rewrite commits that are already pushed, and don't discard changes you didn't make.
- The `unreal-mcp` server controls the open editor. Make one call at a time.
- The renderer is Forward + MSAA, without Nanite and Lumen. Don't change renderer settings without measuring again with `Tools/run_benchmark.ps1`, see `docs/DESIGN.md`.
