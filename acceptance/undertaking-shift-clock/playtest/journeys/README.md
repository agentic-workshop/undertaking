# Clock Edition campaign replay

[Candidate H comparison](candidate-h/comparison.json) · [Controller captures](candidate-h/lcd/) · [Held-A trace](candidate-h/canvass.json) · [Survey trace](candidate-h/survey.json) · [Last bell trace](candidate-h/last-bell.json) · [Decision trace](candidate-h/decisions.json)

The final release build, Candidate H (`546c5bca`), passed all 100 native pad routes on PyBoy 2.9.0. The runner starts with deed `51A7`. Each child boots a fresh emulator and checks the full recorded state restored from its own parent's journal before issuing any orders. The archive contains 1,017 captures, 25,543 inputs, 407,035 LCD frames, and 199 verified signed v7 slots. Thirty-three branches leave their parent battery byte-identical.

The verified release archive has SHA-256 `1a0d9cc157fb532d7f6f57571c0015c8835b65068be9c9b9587a5b8045433bbf`.

| Route | Observed result |
| --- | --- |
| Pit and town | The deed led to Shaw's orders, a second lease, Saint Orra and both Bread on the Tally verdicts. The public and private branches each signed the election. [Shaw's officer sheet](candidate-h/lcd/shaw.png) · [Cato interview](candidate-h/lcd/cato-interview.png) |
| Canvass | On the qualified First Shift checkpoint, holding A for 96 LCD frames left the $14 quote open. Full Realm bytes stayed equal through the preview and cancellation. B restored the ward and cursor. A reopened the quote and a fresh A signed. Support rose from 2/5 to 3/5, Shift 49 became Shift 50, and awakening left 28 shifts. [Held A](candidate-h/lcd/canvass-held-a.png) · [B cancellation](candidate-h/lcd/canvass-cancelled.png) · [Awakening](candidate-h/lcd/canvass-signed-wake.png) |
| Wild-country survey | At Vesna Baths, holding A for 96 LCD frames opened the public inquiry quote. B returned to the same offer with the full Realm unchanged. Separate A presses reopened and signed it. A control that waited one shift isolated the filing reward from the bell’s normal production. The filing paid $9, two Ichor and one note. [Quote](candidate-h/lcd/survey-held-a.png) · [Receipt](candidate-h/lcd/survey-filed.png) |
| Gallery and depths | Cold boots restored the posted crew, working galleries and the pre-giant watch. The giant appeared naturally. The sentry survived, the lift kept its health and the western aquifer cut cost $4. [Gallery](candidate-h/lcd/working-gallery.png) · [First natural wave](candidate-h/lcd/first-natural-wave.png) · [Cavern watch](candidate-h/lcd/cavern-watch.png) |
| Oath and summit | Three Stag histories signed an oath at Ash Chapel. The campaign produced two Warden, three Usurper, three Ascendant and six Empty Chair ledgers. One Warden attempt ended on the deadline with positive resolve. Taking the Still Clock on the other branch left six shifts at completion. [Oath](candidate-h/lcd/ash-chapel-offers-an-oath.png) · [Usurper with tribute](candidate-h/lcd/usurper-with-tribute.png) · [Deadline](candidate-h/lcd/warden-at-deadline.png) |
| Last bell | Ten checks imported earlier signed checkpoints. They exercised a final quarter order, whole-shift consignment, market lot, elapsed clock, note collection and all four summit outcomes. The consignment showed $444 before order, $478 at signature and $482 at last bell. [Closing receipt](candidate-h/lcd/closing-receipt.png) |

## Comparison with the signed Hours archive

All stage parents, endings, economic action streams and capture names and pages match. Ninety-six batteries match byte-for-byte. The four Gallery and Depths batteries differ at the sampled field timings, where the live simulation advances with LCD polls. The exact differences in final Realm readings are confined to the following stages. The historical construction, topology, natural combat, cold-boot and solvency assertions pass on this build.

| Stage | Signed Hours → Clock Edition |
| --- | --- |
| Gallery inspection | Shift 31 → 32, Shaw loyalty 83 → 84 and corruption 20 → 19 |
| Depths checkpoint | Shaw XP 49 → 48 |
| Depths inspection | Extracted 183 → 177, Ichor 69 → 68 and Shaw XP 50 → 48 |

The Clock Edition required a signature on canvass. Four routes changed their controller sequences, namely the two Council branches, Bell Rolls and Moth Evidence. All opening, travel, order and ending assertions run with Python assertions enabled. The protection adapter checks the revised on-site display against the actual patrol balance and verifies that quiet tickets plus the four hazard odds total 64. The Express adapter requires the new “Family stamp spent.” text on both receipt and waybill. The historical spent flag, repeat-booking guard, fee, revenue, standing and freight assertions still run. The adapters reuse the original pad routes. [Published route checks](../../../undertaking-hours/journeys/README.md)

## First wave and comparison with Candidate G

The final revision added a warning to a pit transfer that would close a shift. The [paid-work route](../first-shift/paid-work/README.md) opens that particular quote at 3/4. The 100 campaign histories show the same 1,017 pictures, economic actions, presses, final readings and complete batteries as G. Only the duration of Depths changed, from 18,902 to 18,910 LCD frames. [G to H comparison](candidate-h/comparison-g-to-h.json) · [Earlier comparison](candidate-g/comparison-f-to-g.json)

The Depths replay detects the first natural wave on arrival. It takes the picture one settled simulation tick and six LCD frames later. The live attacker is visible at frame 9129. A separate replay matched all 21 Depths and Depths-check captures in Binjgb at their recorded frames. It also verified both journals and exports. [Depths](candidate-h/depths-binjgb.json) · [Depths cold boot](candidate-h/depths-check-binjgb.json)

## Reproduce

From the repository root, use the Clock Edition sources and a linked ROM with its adjacent `.noi`. Set `PYTHON` to a Python installation with PyBoy 2.9.0, NumPy and Pillow. Use a fresh directory and keep Python assertions enabled.

```sh
py=${PYTHON:-python3}
journeys=acceptance/undertaking-shift-clock/playtest/journeys
hours=acceptance/undertaking-hours
rom="$PWD/mine/build/campaign-hours/undertaking.gbc"
work=$(mktemp -d)

make -C mine PYTHON="$py" campaign-hours-check
env PYTHON="$py" OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 \
  sh "$journeys/run.sh" "$work/routes" "$rom"
"$py" -B "$hours/journeys/archive.py" verify "$work/routes.zip"
"$py" -B "$journeys/canvass_hold.py" "$work/held-a" --rom "$rom"
"$py" -B "$journeys/survey_review.py" "$work/survey" --rom "$rom"
"$py" -B "$journeys/../../controls/decisions/verify.py" "$work/decisions" --rom "$rom"
"$py" -B "$hours/last_bell/replay.py" "$work/last-bell" --rom "$rom"
```

The route folder contains the 16-visit manifest, comparison report and newly timed controller traces. Each trace binds its own capture frames, image hashes, ROM identity and both journal slots. Use these timings for the offline player and screenshot exports. [Candidate H file hashes](candidate-h/SHA256SUMS)
