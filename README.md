# Stratum

A walking simulator set in an endless megastructure. Where you are and what it was built for is yours to find out. Playable on a flat screen and in PC VR.

![The name of the game glows in a huge dark shaft, with bridges, pipes and a few lamps far away](docs/images/shaft.jpg)

You are alone. There are no enemies, no horror elements, no texts, no markers and no inventory. It is dark, lonely and very high up, but nothing is after you. You walk, climb, jump and ride, get old machines working again, and look at things that are far too large. One continuous world, about two hours from the first door to the end.

Stratum is heavily inspired by the manga *BLAME!* by Tsutomu Nihei. It has no connection to it: names, places and designs are its own.

It is a work in progress: the way through is complete, looks, sound and controls still change.

> [!CAUTION]
> **Play first, read later.** Everything in [`docs/spoilers`](docs/spoilers) and most scripts in `Tools` give away places and solutions. This page doesn't.

## Made and tested on

| | |
|---|---|
| Processor | Intel Core i9-10940X |
| Graphics card | NVIDIA GeForce RTX 4080 SUPER, 16 GB |
| Memory | 64 GB |
| Headset | Steam Frame, through SteamVR |
| System | Windows 11 |

The target is 90 frames per second in VR on this PC. It has not been tested on any other, so there are no minimum requirements yet.

The game itself used up to about 4.6 GB of memory and 2.9 GB of graphics memory there, measured in five large places at the resolution of the Steam Frame, without SteamVR. The download has about 1.1 GB, and the one for ray tracing another 1.1 GB.

## Play it

1. Download the zip file of the [latest release](https://github.com/Shinigami92/Stratum/releases/latest) and unpack it.
2. To play on the screen, with mouse and keyboard or a gamepad: `Stratum on screen.bat`.
3. To play in VR: start SteamVR, then `Stratum in VR.bat`.

For ray tracing on the screen, also download the zip file with `ray-tracing` in its name, and put its folder `RayTracing` beside `Stratum.exe`. The menu turns it on, under "Graphics".

Windows may warn about an unknown publisher, because the game is not signed. "More info" and "Run anyway" start it.

The game saves by itself and goes on from the last light you reached. All keys and buttons are in the menu under "Controls", where they can be changed. The menu is in English and German. It has the comfort settings for VR: teleport or smooth movement, turning in steps or smoothly, the direction of walking, the dead zone of the sticks, dark edges, calm rides, playing seated. "Always run" and the brightness work everywhere. On the screen there is also HDR, and ray tracing for graphics cards that support it.

**Let's Plays are absolutely welcome and wanted**, as videos or live, with ads and sponsors too. You don't have to ask. Show as much of the game as you like, viewers decide for themselves how far they watch. Only please **keep spoilers out of titles and thumbnails**, because people see those without choosing to. Please link to <https://github.com/Shinigami92/Stratum> in the description, and add your playthrough to the [list of Let's Plays](docs/LETS_PLAYS.md).

Every playthrough is recorded as a small file on your own PC, in `%LOCALAPPDATA%\Stratum\Saved\Playtests`: position, falls and frame times. The game never sends it anywhere, and you can delete it at any time.

Something is broken? That file is very welcome in an [issue](https://github.com/Shinigami92/Stratum/issues), see [how to report a bug](CONTRIBUTING.md#report-a-bug). Please keep spoilers out of the title.

If you like the game, you can support it with the "Sponsor" button at the top of this page. Nothing in the game depends on it.

## Who made it

The ideas, the creative direction and the playtests are by [Shinigami92](https://github.com/Shinigami92). Built from that by Claude Opus 5.6 at effort "xhigh": code, world, textures, sounds, music and automatic tests. Kami the cat helped to debug random keys on the keyboard while the player was in VR. The game was started at the end of 2026, in the weeks in which Anthropic had doubled the usage limits.

## Taking part and license

Changes are welcome. How the game is made, how to build it and what to look out for is in [`CONTRIBUTING.md`](CONTRIBUTING.md).

The source is open to read, but this is not an open source license in the usual sense. [`LICENSE.md`](LICENSE.md) in short:

- **Yes:** play, study, change and share it for free.
- **Yes:** videos and streams, on YouTube, Twitch or anywhere else, also when you earn money with them.
- **No:** sell the game or a changed version of it, or earn money with it in any other way.
- **Changes come back:** whoever shares a changed version also publishes its source under the same license and tells the project.

The typeface of the menu is [Barlow](https://github.com/jpt/barlow) by Jeremy Tribby. It has its own license, the SIL Open Font License, which lies beside it in `Content/Stratum/Fonts`.

Unreal Engine is not part of this repository. It belongs to Epic Games and has a license of its own. Unreal is a trademark of Epic Games, Inc.
