# Contributing to Stratum

Changes are welcome, small and large. For large ones, open an issue first, so that nobody works for nothing.

> [!CAUTION]
> **No spoilers** in the titles of issues, pull requests and commits. Put them into the text, below a `<details>` block with a warning. Play the game before you read `docs/spoilers`.

## The deal

- [`LICENSE.md`](LICENSE.md) applies. By sending a change you agree to its section 5: you keep your copyright, and the owner may use the change in Stratum in any way. The game is meant to stay free of charge. The right is broad so that it can also go to other platforms, and so that the owner may accept donations.
- Only send what you made yourself. No assets from Fab, the Marketplace or Epic's templates, and nothing from other games, films or books. Names and designs are original.

## Report a bug

Open an [issue](https://github.com/Shinigami92/Stratum/issues) and say what happened and what you expected. This helps most:

- **The recording of that playthrough**, very welcome: the newest `.csv` file, dragged into the issue. The download keeps it in `%LOCALAPPDATA%\Stratum\Saved\Playtests`, a game you built yourself in `Saved/Playtests`. It shows where you were, what moved, falls and frame times. It has no names or folders of your PC in it, but in VR it has the height of your head and hands.
- **The version and the commit.** A packaged game writes both into the recording, in the line with `Version`. If you played in the editor or have no recording: the version number of the download, or the output of `git rev-parse HEAD`.
- **On the screen:** the resolution, and whether you played fullscreen or in a window. The recording has it as it was at the start, in the line with `Screen`. Say so if you changed it later.
- **In VR:** which headset.
- Your graphics card.

## How it is made

- **Gameplay** is C++ in `Source/Stratum`: movement, hands, mechanisms, loading, saving. Both ways to play share the world, the mechanisms and the rules, only the bodies differ.
- **The world is written, not placed.** Python scripts in `Tools/Editor` make every mesh, texture and place, `Tools/make_*.py` make every sound and the music. No bought or downloaded assets, except for the typeface of the menu.
- **An automatic player** walks through the whole game on the flat screen and with the VR body and reports what does not work.
- **Renderer:** Forward with MSAA, without Nanite and Lumen, for 90 frames per second in VR. Why, and what was measured, is in [`docs/DESIGN.md`](docs/DESIGN.md).

| Folder | What is in it |
|---|---|
| `Source/Stratum` | The game |
| `Content/Stratum` | Maps, meshes, textures, sounds, all made by the scripts |
| `Tools` | Building, testing, measuring, packaging |
| `docs` | Design and decisions. Spoilers only in `docs/spoilers` |

## What you need

- [Unreal Engine 5.9](https://www.unrealengine.com/download) and Visual Studio with the components in `.vsconfig`
- [Git](https://git-scm.com) with [Git LFS](https://git-lfs.com), and Python 3
- For VR: a headset that works with SteamVR

## Build it

In Git Bash. Clone with Git LFS, the zip download of GitHub may lack the assets.

```bash
git lfs install
git clone https://github.com/Shinigami92/Stratum.git
cd Stratum
export UE_ROOT="/c/Program Files/Epic Games/UE_5.9"     # where your engine is

Tools/build.sh                              # compiles the editor target
Tools/run_scripts.sh build_reflections      # once: bakes the reflections, which are not in the repository
Tools/package.sh                            # packages the game, takes longer the first time
```

Baking the reflections takes a few minutes and also saves `Content/Stratum/Maps/L_Strata.umap` again. That change does not belong into a commit.

Then play it. In PowerShell, in the project folder:

```powershell
powershell -ExecutionPolicy Bypass -File Tools\play.ps1 -Flat     # on the screen
powershell -ExecutionPolicy Bypass -File Tools\play.ps1           # in VR, with SteamVR running
```

`-New` starts from the beginning, otherwise the last save goes on. Every playthrough is recorded in `Saved/Playtests` (position, falls, frame times). If something went wrong, that file is very welcome in an issue, see [Report a bug](#report-a-bug). `python Tools/summarize_playtest.py` shows the time per place. What to look at in the headset is in [`docs/HEADSET_CHECK.md`](docs/HEADSET_CHECK.md).

### The download for players

How a release is made, step by step: [`docs/RELEASE.md`](docs/RELEASE.md). `Tools/release_round.sh 0.1.0` makes the download and tests it shortly on this PC, all other tests play on GitHub's machines with the same file.

The steps by hand: `Tools/release.sh 0.1.0` after `Tools/package.sh` makes `Saved/Release/Stratum-0.1.0.zip`: a Shipping build without debug files, with one file to start on the screen and one for VR. It stops if the package contains engine plugins that Epic does not allow to give away, or if the zip file has 2 GiB or more, which GitHub does not take as one file of a release.

The flat version with ray tracing is a second build with settings of its own (`Config/Custom/RayTracing`). `Tools/package_rays.sh` after `Tools/package.sh` puts it into the package, and `Tools/release.sh` takes it into the same zip file. Both together have 1.79 GiB. In 0.2.0 it still was a file of its own. Without it the menu says that the files are missing.

## Rules for files

- Install the check for the size of the repository once: `cp Tools/hooks/pre-push .git/hooks/pre-push`. It keeps the repository below 10 GB, because GitHub never frees the space of large files again.
- The maps, meshes, textures and sounds are made by scripts. Change the script in `Tools`, not only the asset: a rebuild replaces everything that was placed by hand.
- Large files stay in the repository forever, in every version. Commit them once, when they are finished. `*_BuiltData` files are never committed.
- How the maps are built and tested, and every tool: [`docs/spoilers/WORLD_ROUTE.md`](docs/spoilers/WORLD_ROUTE.md). Rules of the design: [`docs/DESIGN.md`](docs/DESIGN.md).

## What a change needs

- It works with mouse and keyboard, with a gamepad and with VR controllers.
- The VR camera never moves or turns by itself.
- Both targets compile (`Tools/build.sh` and `Tools/build.sh Stratum`).
- If you could not test something, for example in a headset, say so. That is fine.
- The automatic player still gets through what the change can break. Not more: walking all places alone takes 24 minutes, 7 with `RENDER=0`.
- `RENDER=0` before `Tools/run_strata.sh`, `Tools/run_route.sh` or `Tools/test_level.sh` draws nothing. The walk and the report are the same, 8 games fit beside each other (about 32 GB of memory). Use it when only the way through matters. Whatever changes the look needs the pictures, so leave it out there.

| Changed | Test |
|---|---|
| One place, one mesh | `PAWNS="Flat VR" Tools/run_strata.sh <label> <place+place>` |
| Hands, controls, walking, doors, lifts | `Tools/test_level.sh`, a level with one of every kind. Try it yourself with `Tools\play.ps1 -Test`, `-Flat` for the screen |
| Settings, menu | `Tools/run_menu_test.sh` |
| Something that costs time to draw: materials, lamps, haze, renderer settings | `Tools/run_benchmark.ps1` on the views of that place, before and after. If the hardest spot of the game changes, the benchmark for players has to follow, see "The benchmark for players" in [`DESIGN.md`](docs/DESIGN.md) |
| The benchmark for players, its rooms | `Tools/run_game_benchmark.sh <label>`, also with `PAWN=VR` and `RAYS=1` |
| Texts | `Tools/build_texts.sh`, translate what it lists in `Content/Localization/Game/de/Game.po` and run it again. Then `CULTURE=de Tools/run_menu_test.sh`, and look at the pictures: German is longer |
| Starting over, bringing the game from before back, a save that can't be written | `Tools/run_over_check.sh`, and with `PAWNS=VR` |
| Hands that touch things | `PAWNS=VR LOOPFILE=Tools/touch_checks.txt Tools/run_strata.sh <label> loops` |
| Things to take and throw, the small tower | `Tools/test_level.sh Loose+Small+Stack+Throw` |
| Teleport up steps | `MAP=L_Strata PAWNS=VR PARTS=1 Tools/run_route.sh <label> Tools/teleport_checks.txt` |
| Marks in the recording | `LOOPFILE=Tools/mark_checks.txt Tools/run_strata.sh <label> loops` |
| Floors, edges, fall zones | `Tools/run_drops.sh <label> <place+place>`: every drop up to 7 m needs a way on. Also lists what one can walk through |
| Walls, large scenery | `Tools/check_holes.sh <label> <recording>`: looks for holes in the world along a recorded playthrough |
| Code that all places share | `Tools/test_level.sh`, then one place of every kind that uses it, see [`TEST_PLACES.md`](docs/spoilers/TEST_PLACES.md) (spoilers) |
| Saving, loading, what a mechanism remembers | `MAP=L_Strata Tools/run_save_check.sh <name> -StratumNoEnding` with the files `Tools/strata_save_*` |
| All places at once, many changes together | `python Tools/packaged_tests.py Saved/StagedBuilds/Windows Saved/Round/all walks+loops+checks+saves 8 --blind` after `Tools/package.sh`: the packaged game without drawing, 8 at a time, about 5 minutes |
| Before a release | [`docs/RELEASE.md`](docs/RELEASE.md). Not everything again: what this table asks for belongs to the change itself |
