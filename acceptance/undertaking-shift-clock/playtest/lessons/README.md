# Your First Shift · Supplementary native captures

The 27 controller routes use 3,845 button presses and reproduce 93 native 160 × 144 LCDs from deed 51A7 for the illustrated manual. They cover the fourth-wave watch, copper survey, third worker and coal route, Red Abbey protection, Otto Dorn, Lamp Round, trade and making Glass, both widow’s verdicts, the Council rehearsal and its alternative audience, the Warden lesson, Warden provision replacement, two alternate ascent planners, Vesna Baths and in-game restore. The main six-stage campaign has its own replay under [first-shift](../first-shift/).

Each route starts with a fresh in-memory copy of a signed cartridge journal. The coal-face starter is the Shift 8 journal signed at the end of the earlier coal-drill lesson. The other routes use journals already archived with the earlier First Shift and House of Hours evidence. The manifest gives each journal path and hash. The newer capture schedules for changed screens came from playing the current menus and field. Selected page, cash and shift readings were compared on the carried-forward schedules. The replay sends the D-pad, A, B, Select and Start.

## Verify or export

Use Python 3 and PyBoy 2.9.0. The `--rom` path accepts the linked `.gbc` and uses the adjacent `.noi` to identify its matching build. Omit it to use the release under `acceptance/undertaking-shift-clock/release/`.

```sh
python3 -B acceptance/undertaking-shift-clock/playtest/lessons/replay.py \
  --rom /path/to/undertaking.gbc --out /path/to/lesson-captures --jobs 4
```

The verifier checks the ROM, symbols, starter journals and native RGB pixels. Drop `--out` to verify in memory. Add route names such as `watch-plain`, `council` or `warden-lesson` to run only those routes. When checking a later build, use `--record --out /path/to/candidate-captures` to export the screens and identity log for review.

The two turret routes reach Wave 4 from the same saved gallery. Once the fungus is gone, Mine Readings shows `WAVE 4   PASSED`. The original turret falls from 14/14 HP to 5/14 and returns to 14/14 on repair. The Arc Turret retains 20/20. The copper reticle checks column 13, depth 33 and identifies Grade 2 with 19 ore remaining.

The coal route opens the posted stations with three workers. Its road arrives in Saint Orra at Shift 11 with $45 in the House. The Cinder transaction quotes $17, leaving $8 of the $25 on hand at that counter. At the Council, the $14 Glassworks canvass opens a quote, and choosing **Sign** advances the shift. The canvass takes the House to $120 and starts the 28-shift crisis. Both widow’s verdicts reach the Shift 31 vote register. The coin route qualifies after the $9 Engine Hall repair. The bakehouse route needs one more Glassworks canvass and qualifies at Shift 32.

The Warden lesson signs the summit at Shift 51 with 27 shifts left, finishes at Shift 53 with Resolve 5, and restores the summit journal for another attempt. The manual uses the trip quote, save menu and first trial from that rehearsal. The replacement-pane fork checks the $21 Exchange quote and reads all three goods held on Warden after buying the pane.

## Review and sign at Vesna Baths

Both routes read their offer, cancel with B, reopen the quote and choose **Sign**. Reviewing and cancelling preserve the cash, clock, goods, notes and inquiry state. The public quote offers $9, two Ichor and one note. The private quote charges $5 for one Tonic and closes the way to the full inquiry bonus. Both consume one shift after signing. The public receipt shows $41, five Ichor and one note. The private receipt shows $27, three Ichor and one Tonic. Running one shift without settling delivers $5 and one Ichor from Nine Bells and leaves the inquiry open.

The state-aware check uses the linked symbols and the same replay dependencies as the [main campaign](../first-shift/). The `--held` variation holds the first A for 90 frames and checks that the quote stays open without signing.

```sh
python3 -B acceptance/undertaking-shift-clock/playtest/lessons/vesna.py \
  --rom /path/to/undertaking.gbc --out /path/to/vesna-held-check --held
```

## Extra detours

The [coal installation replay](coal-install/README.md) covers the six construction and hewing pictures. The [ferry and boiler replay](../first-shift/detours/README.md) supplies four more. These checks are additional to the 27 routes above.
