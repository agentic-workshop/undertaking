# ONO-136 · The Surveyors

[Watch the 59.5-second film](ce9aaf07/the-surveyors.mp4) or inspect its
[frame manifest](ce9aaf07/the-surveyors.json) and
[decoder report](ce9aaf07/colour-check.json).

Two signed R7 journals supply the starting points on cartridge build
`ce9aaf07`. This is an edited, silent PyBoy playtest. Hardware testing is
outside the scope of this recording.

| Start | What to watch |
| --- | --- |
| 00:02 | Compare the $35 express to Coal Hospice with a $20 connection at Dove Relay. |
| 00:08 | Follow the light across all three legs. A + B reveals the gap in the track. |
| 00:16.75 | Sign the cheaper petition and see the new line in service after reopening. |
| 00:24.50 | Switch to the Lamps journal. Walk west to C1 and trace the amber pins from C4. |
| 00:37 | Cancel the first offer with $61 still in hand. |
| 00:39.50 | Buy C3, C2 and C1 for $31 over three shifts. The held edge moves after each deed. |
| 00:54 | Reopen the journal, return to Harrow Avenue and check ownership and support. |

## Reproduce

From the repository root, use the campaign replay Python with PyBoy 2.9.0,
Pillow and NumPy. Rendering also needs FFmpeg with libx264, ffprobe and
the URW Base 35 OpenType fonts. Supply the directory containing
`route/route.json`, `approach/approach.json` and their boot directories.
The script reads the initial batteries from the original R7 paths recorded
in the tapes. Verify the archived film first, then render a separate copy
in a temporary directory if needed.

```sh
release=acceptance/undertaking-survey/release/ce9aaf07
film=acceptance/undertaking-survey/film
"$REPLAY_PYTHON" -B "$film/cut.py" --rom "$release/undertaking.gbc" \
  --proof "$release/checks" --out "$film/ce9aaf07" --verify
"$REPLAY_PYTHON" -B "$film/cut.py" --rom "$release/undertaking.gbc" \
  --proof "$release/checks" --out /tmp/surveyfilm
```

The first command replays the tapes, decodes the existing film and checks
the manifest and report without rewriting them. The second creates
`the-surveyors.mp4`, `the-surveyors.json` and `colour-check.json`.

## Evidence

The first pass runs the recorded buttons at their original times. The second
adds waits in multiples of 128 LCD refreshes before selected inputs. These
give the lantern, gears and streets time to animate while the viewer reads.
All 190 presses retain their order and duration. Each pass starts from the
Junction and Lamps saves and carries the resulting batteries through the
two restarts. All 59 reference images match byte for byte in RGBA on both
passes, and both saved journals match. The PNGs are comparison targets.
Every frame in the edit comes from the emulator.

The manifest lists waits by original refresh number, the resulting input
times, RGB hashes and the LCD refresh used at every edit point. The film
uses a 6× nearest-neighbour enlargement of the full 160 × 144 image, with
titles and captions outside it. The H.264 transfer is lossy. Decoding
all 1,428 frames at 24 fps gave 176 distinct source pictures and a mean
absolute RGB error of 0.9635 on a 0–255 scale at pixel centres. The worst
frame averaged 1.5838. Visual review covered all 24 captioned shots.
