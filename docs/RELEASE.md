# How a release is made

The whole way from "make a release" to the published download, for the maintainer and for a new Claude session that is asked for one. Follow it in this order. It takes about 20 minutes, and the PC is only busy for the first half.

Who does what: **Claude** prepares, tests and writes. **The user** pushes, uploads and publishes, because Claude never writes to the internet (`CLAUDE.md`). Claude gives the commands ready to paste, with full paths, and reads the results on GitHub, which is allowed.

## 1. Before it starts

- Everything for the release is committed, and `git status` shows nothing in `Source`, `Config` and `Content`. The commit is written into the game.
- The number: `0.2.1` to `0.2.2` for fixes, `0.2` to `0.3.0` for new places or a new part of the game. No file has to be changed for it. Ask if it is not clear.
- Nobody plays on this PC, and the editor is closed. Say that the next step takes about 10 minutes, and wait if the user wants to play first.
- Each change was tested when it was made, see the table in [`CONTRIBUTING.md`](../CONTRIBUTING.md#what-a-change-needs). **Don't play everything again for a release.** The script in step 3 names what has changed since the last release and needs this PC: the menu, the test level, the benchmark. Run only what it names, and only if it was not done with the change itself.
- Open points that belong to every release: "Before the next release" in [`BACKLOG.md`](spoilers/BACKLOG.md) (spoilers).

## 2. The notes

`Saved/Release/notes-<version>.md`, in the style of the last ones: `gh release view v<last version>`. What is new and what is fixed since the last release (`git log v<last version>..HEAD --oneline`), in words of a player, without spoilers. Then what was not tested, for example that nobody had it in a headset yet. The script adds the SHA-256 at the end.

## 3. The download, on this PC

In Git Bash, from the project folder:

```bash
Tools/release_round.sh 0.2.2
```

It compiles, packages, makes `Saved/Release/Stratum-0.2.2.zip`, unpacks it and plays what needs a graphics card: the start through the `.bat` file, a few places with both pawns, ray tracing, and saves of older versions. All of it runs with a low priority. At the end it prints `READY`, the SHA-256 and the commands for the next steps, or `NOT READY` with the log to look at. Then the zip file is in `Saved/trash`, so that nobody publishes it by accident.

**To stop it**, for example because the user wants to play:

```bash
powershell -ExecutionPolicy Bypass -File Tools/stop_release_round.ps1
```

Saves of every version are kept in `Saved/Release/saves/<version>`, the next version has to load them. They are made by the script and only exist on this PC.

## 4. The upload, as a draft

By the user, one after the other. The script prints them with the full paths. The upload takes about 6 minutes, and nobody else can see a draft.

```bash
git push
gh release create v0.2.2 "<project>/Saved/Release/Stratum-0.2.2.zip" --draft --target <commit> --title "Stratum 0.2.2" --notes-file "<project>/Saved/Release/notes-0.2.2.md"
gh workflow run test-release.yml -f tag=v0.2.2
```

## 5. The tests, on GitHub

[`test-release.yml`](../.github/workflows/test-release.yml) plays all tests in exactly this zip file, without drawing: all places with both pawns, the ways beside them, water, hands, teleport, the ending, saving and loading, and somebody who wanders at random. Claude waits for it and reads the result:

```bash
gh run list --workflow test-release.yml --limit 1
gh run view <id>            # which machine failed
gh run view <id> --log      # the report of every machine is at the end of its step "Play"
```

- **Green:** go on. "only passed when repeated alone" is fine once. If the same test says so in every release, look into it.
- **Red:** the lines after `FAILED` name the test, the line in its route file and the place. The same test on this PC, in the package that step 3 left behind:
  `python Tools/packaged_tests.py "Saved/Round/<round>/zip/Stratum-0.2.2" Saved/Round/again walks+loops+checks+saves+stray 4 --blind --only <name of the test>`
  Fix it, commit it, move `Saved/Release/0.2.2` and its zip file to `Saved/trash`, and begin again with step 3. The user deletes the draft first: `gh release delete v0.2.2 --yes`.

What it costs: nothing, because the repository is public. It must stay without Git LFS: the account has 10 GB of storage and 10 GB of downloads a month for all its repositories, and one checkout with all files has 0.65 GB. So the workflow only gets the folder `Tools` and the zip file of the release, whose downloads don't count. Every machine reports its LFS traffic, and that has to be none.

## 6. Publish it

By the user, when the tests are green:

```bash
gh release edit v0.2.2 --draft=false --latest
```

## 7. Afterwards

- Compare the SHA-256 on GitHub with the one in the notes, without a download: `gh api repos/Shinigami92/Stratum/releases/tags/v0.2.2 --jq '.assets[] | .name, .digest'`
- Bring the line "State" at the top of [`BACKLOG.md`](spoilers/BACKLOG.md) up to date, with the commit of the release, move finished points to [`DONE.md`](spoilers/DONE.md), and commit both.
- Tell the user what nobody has tested yet, above all in the headset.

## What is not tested by this

How it looks, floors and holes, real controllers and a real headset, and other hardware. The first two belong to the change itself, the others need a person.
