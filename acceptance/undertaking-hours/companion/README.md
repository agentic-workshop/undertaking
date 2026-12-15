# Undertaking · The playable journal

[**Open the field book**](../release/PLAY.html) · [Download the complete kit](../release/Undertaking-Hours-Journal-86c5c497.zip) · [Play the journal](../release/JOURNAL.html) · [Cartridge](../release/undertaking.gbc) · [Checksums](../release/JOURNAL-SHA256SUMS)

Extract the ZIP and open **PLAY.html**. Choose **Open the campaign** for a new House, or start with one of the sixteen guided visits. **Playtest journal** contains spoilers. It lets you try a different decision in any of one hundred recorded visits. Everything runs offline.

![The owner can take over the fourth wave at depth 24](qa/evidence/fourth-wave.png)

## Three short tests

1. **Mines.** Open [The fourth wave](../release/JOURNAL.html#journey/depths-check/cavern-watch). Select **Play this screen** and **Take over**. The crewed sentry and giant are already at depth 24. Use Shift for Mine Command. For more time to prepare, close and choose **Play from shift 66¾**.
2. **House.** Start at [the Patent Book](../release/JOURNAL.html#feature/ONO-212). Open the evidence, follow a link, close it, then follow an officer into the game. From a stat marked **[i]**, choose A for the Codex and B to return.
3. **City.** Try [two offers for Glass](../release/JOURNAL.html#choice/0). The Express earns more and takes longer. Change the quantity at the local counter. [Compare the receipts](journal/README.md#a-different-sale).

Each visit begins with its own copy. To keep a change, press Enter in the House, choose **Save to cartridge**, use the book icon and select **Export visit .sav**. Keep the export before closing. **Starting save** gives you the original record. The in-game controls are arrows, Z for A, X for B, Shift for Select and Enter for Start. Z and X together change zoom or fold a map.

## Two kinds of zoom

The number beside the book icon controls the size of the entire browser display. **A+B** changes how much of the mine fits inside those 160 × 144 pixels. On a phone-sized screen the browser can show 2× while the mine is already at 3×. [See both scales together](qa/evidence/portrait.png).

| Overview after touching A+B | Detail after pressing Z+X |
| --- | --- |
| ![The shaft down to depth 24](qa/evidence/mine-overview.png) | ![Full-size fungus beside the staffed tower](qa/evidence/mine-detail.png) |

These are consecutive views of the same fourth wave in the extracted journal. The live check alternated two-finger and keyboard input twice at 390 × 844, opened Mine Command with Select and returned with B. The [timed cartridge test](../qualification/chord/README.md) covers the simultaneous press, staggered edges and held directions.

## What changed in the kit

[ONO-239](../../../FEATURES/ONO-239-keep-touch-controls-aligned-inside-a-saved-visit.md) corrects taps on an embedded player's controls. [ONO-240](../../../FEATURES/ONO-240-let-a-tester-play-from-any-recorded-screen.md) lets you take over a moment after checking the live cartridge display. [ONO-241](../../../FEATURES/ONO-241-verify-and-bind-the-playable-journal-to-the-offline-kit.md) binds both to one local edition, `undertaking-journal@r1`. The [69-packet campaign](../coverage/COMMISSION.md) and its [first kit](../release/README.md) remain reproducible. The first guide remains as a control for the [touch regression](touch/README.md).

The 24 files inside the ZIP include the same 2 MiB cartridge, linked symbols, standalone player, emulator notice and 16 save images as the first kit. The updated field book opens the journal. The text guide and inventory reflect both pages. The cartridge SHA-256 is `86c5c497f01b946d5b39ee0e35de7b0fed2066b6bded3c5b54560a8a0689aae3`. The ZIP SHA-256 is `c78ebfbf42582a9e17cd9111126b14f93ac1f0b98f643662fd4bc8a38ffc0e8c`.

| Observation | Local result |
| --- | --- |
| [Cartridge checks](../qualification/README.md) | 51 host suites, 28 emulator suites and 35 timing scenes passed. Four endings were reached using only the controller across alternate histories. |
| [Touch controls](qa/evidence/touch.json) | The book opened in 12 of 12 browser configurations. Simultaneous A+B, cancellation, keyboard and mouse also passed. |
| [Guided visits](qa/evidence/visits.json) and [starting records](qa/evidence/parents.json) | All 16 guided visits matched the first cartridge checks. The interactive journal resumed and exported 66 distinct starting records. |
| [Screen takeover](journal/README.md#where-the-player-takes-control) | 1,017 of 1,017 live screens matched. A deliberately wrong display blocked handover. Five comparisons use a one-frame display correction. |
| [Decisions](qa/evidence/decisions.json) | All 22 alternatives opened at their chosen decision. Changing the Glass order by keyboard and saving produced a [different outcome](qa/evidence/takeover.json) verified by PyBoy. Reopening restored the original offer. |
| [Source reader](qa/evidence/sources.json) | All 139 documents opened at 320, 390, 768 and 1440 pixels. The 180 journey, decision and feature pages were checked at six widths. |

The tests use isolated browser profiles and a second emulator. A physical Chromatic run is still needed to judge controls, display, speaker balance and retention across power cycles. This local package leaves the hosted Site, remote branches and the connected cartridge unchanged.

## Verify the release

Run from the repository root with Python 3.10 or newer. The first two commands need only the standard library. They rebuild the inventory from the signed journeys, verify the issued ZIP and original edition, and check the retained observations. The final command checks every file in the supplementary checksum list.

```sh
d=acceptance/undertaking-hours
python3 -B "$d/coverage/check.py"
python3 -B "$d/companion/qa/verify.py"
(cd "$d/release" && shasum -a 256 -c JOURNAL-SHA256SUMS)
```

For a new copy of the four supplementary files, run `python3 -B acceptance/undertaking-hours/companion/kit.py --out /path/to/new-folder`. Extract the resulting ZIP to get the campaign, cartridge, guide, journal and portable saves together.

## Repeat the browser checks

Use Python with PyBoy, Pillow, NumPy, Playwright and an installed Chromium browser. The recorded environment used Python 3.13.3, PyBoy 2.9.0, Pillow 13, NumPy 2.5.5 and Chromium 151 on macOS. Run from the repository root. The frame runner uses POSIX file locks. Give each run a new directory outside the checkout.

```sh
run_folder="$(mktemp -d)/hours"
python3 -B acceptance/undertaking-hours/companion/qa/replay.py "$run_folder" --workers 4
```

The runner accepts `--chromium /path/to/executable` if the browser is outside Playwright's installation. Pass `--sample` for a short selection of screens. A full run rebuilds and compares the ZIP, extracts it, drives the playtest, checks the alternate save in PyBoy and verifies all screenshots against the controller archive. Each check has a separate log under the selected directory. The replay reads the packaged symbols, so this check also works before compiling the game locally.

To inspect an existing full run again, use `python3 -B acceptance/undertaking-hours/companion/qa/verify.py --run "$run_folder"`. The [cartridge build procedure](../release/README.md#reproduction) covers compilation and the native qualification separately.
