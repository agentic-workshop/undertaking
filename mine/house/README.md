# Undertaking · The first journey

A playable opening for the existing 160 × 144 Game Boy Color mine. Your savings bought a lease. Can the pit keep running while you go to Saint Orra?

[Offline playtest ZIP](../../acceptance/undertaking-house-zoom/Undertaking-first-journey.zip) · [Cartridge](../../acceptance/undertaking-house-zoom/undertaking-house.gbc) · [3× zoom test record](../../acceptance/undertaking-house-zoom/ONO-057.json) · [Original playtest record](../../acceptance/undertaking-house/ONO-056.json) · [Design direction](../../PRD.md#the-house-and-the-mountain)

![The market road](../../acceptance/undertaking-house/saint-orra.png)
![The stationmaster](../../acceptance/undertaking-house/kessel.png)
![Lady Vale](../../acceptance/undertaking-house/vale.png)
![The Beneficiary](../../acceptance/undertaking-house/beneficiary.png)

## Play

Unzip the offline playtest and open `Undertaking.html` in a browser, or load `undertaking-house.gbc` into a Game Boy Color emulator. Both use the same cartridge.

1. Choose **New Game** with A. Listen to Inez Shaw. Take the train or stay and work the pit. At the surface lift, A opens the site menu with **House and Town**. You can also reach it through Select in the Mine Office, below Zoom.
2. In town the D-pad snaps the reticle to four destinations. A visits, B points to the station, Select opens the travelling ledger. On the first trip, let a few seconds pass on the street. Conversations, orders and ledgers hold the clock.
3. Check when the message was sent and when it arrived. Read offers at the Exchange Bank, Cinder Club and Saint's Well. Up and Down select an answer. A opens the terms. B backs out before signing. A on **Sign the note** or **Give my word** commits the House.
4. Ride back. At the lift choose **Repair**, review the fitting charge and confirm with A. Watch the first truck leave. Check **House and Town** again to see the deduction. You can appoint Shaw or put spare cash towards clearing your note. Ride out once more to see what she can handle.
5. Try getting home ahead of the courier. Or keep the pit running before your first visit and pay the full bill yourself. To compare layouts, return to the mine, press Start, choose **New Shift** and edit the seed. Try `51A7` and [`57A7`](../../acceptance/undertaking-house/foundry.png).

The offline player uses arrows or WASD, Z or J for A, X or K for B, Shift for Select and Enter for Start. Touch controls send the same buttons. **160 × 144** switches from an integer enlargement to one CSS pixel per LCD pixel. This trial has no battery save. Reloading starts fresh.

## Terms under test

For the opening lift, the drum costs $52 and fitting costs $12. A signed agreement pays the supplier directly and credits the surplus to the till. The ordinary operating line cannot pay for the missing drum. The standard reserve, wage and fuel rules still apply.

| Source | Advance | Creditor's claim on seed 51A7 |
| --- | ---: | --- |
| Bank, disclose the repair | $64 | One quarter of each sale up to $76 |
| Bank, declare another drill | $80 | One quarter up to $88, plus $40 if an inspection finds no additional drill |
| Club | $88 | One half up to $128 |
| Well | $80 | The entire value of the next three truckloads |

Cash collections round down to whole dollars with a $1 minimum on a positive sale and stop at the outstanding amount. After repairs, **Pay off note** in the home ledger lets you retire the balance in full if you can keep $24 in reserve. The well accepts only shipments. Credit conditions vary with the seed. Odd seeds inspect the expansion claim on the second sale. The inspection compares installed drill counts at signature and inspection. The game accepts either declaration up front.

The first breakdown happens on the third tick away. A dispatch takes 9–16 ticks. Its numbers date from departure. Each game tick takes 15 simulation frames before rendering overhead. The usual seed starts with $44, spends $2 on coal and reports the failure at tick 13. The opening repair loan leaves $42 after fitting. Shaw costs $8 above the cash reserve. She can settle a later $5 boiler repair while cash permits. A $7 repair exceeds her authority.

All names, timing and rates are provisional. This trial has one mine, two street drawings in two orientations, five speakers, one contract and one appointment. The broader House campaign is described in the product brief.

## Comparing the offers

[Matched runs](../../acceptance/undertaking-house/balance.csv) compare the same 256 seeds for 500 mine ticks after each repair. One set leaves the works alone. In the other, the player spends $23 to open and equip the backup seam as soon as the reserve allows. These runs assume immediate orders, no other purchases and no early settlement. The till column shows cash before paying any remaining balance.

On `51A7`, the repair note leaves $178 in the till and $20 still owed if you work only the first seam. With the second drill, the growth loan leaves $307 and the well leaves $305, both fully settled. The difference is when you can spend. The bank leaves most of each sale in the till. The well keeps the first $90 on this route and could take considerably more if you bring up richer ore.

## Build and verify

Use the [mine toolchain](../README.md), GBDK 4.5.0, Node.js 22 or later, Python 3 and a C99 compiler. Run these from the repository root with `GBDK_HOME` set to the SDK. Set `REPLAY_PYTHON` to the interpreter containing PyBoy 2.9.0 and Pillow.

```sh
make -C mine house
make -C mine house-test
make -C mine house-player
```

* `house` builds `mine/build/house/undertaking-house.gbc` in its own directory. It never replaces `mine/build/ono-sendai-mine.gbc`.
* `house-test` exercises the host economy and drives five native replays. The tests inspect the ROM header, switchable calls, sampled stack, sprites, transactions and all 15 House pages. The fresh evidence goes under `mine/build/house/playtest/`. To reproduce the comparison table, run `mine/build/house/story-test | sed -n 's/^BALANCE //p'`.
* `house-player` embeds the exact ROM and the existing [Binjgb WebAssembly emulator](../../SignalLostResearchStation/build/web/js/README.md) into `mine/build/house/Undertaking.html`. Open that file in a modern browser. No server is required. With Playwright, Chromium and Pillow available, run `cd mine && python3 house/player_test.py` after the other checks to compare the browser with the native replay offline.

Run the 3× timing replay against the linked build directory so it can inspect the ROM, matching symbols and link objects. The SHA-256 values below identify the archived sprite fix. The output directory must be new.

```sh
python3 mine/house/zoom_timing.py \
  --rom mine/build/house/undertaking-house.gbc \
  --expected-sha256 ba6aaaa68c4cc9badd069a4fd9504df781f0006ee7ee36d2dad8a7cc859b94d0 \
  --expected-noi-sha256 f7a763775e7a4732ebd0f64eeb096abbf304ca2052778f19983641806a39cf76 \
  --out mine/build/house/zoom-timing
```

The replay checks a west-shaft pan, the first fungus spawn, and input response and simulation cadence under paid freight load. [Timing evidence](../../acceptance/undertaking-house-zoom/house-zoom-timing.json.gz)

The native artwork is in [art/](art/). Edit strokes, individual pixels, colour ramps and animation frames there. The exporter generates tile data during the build. It also checks for overlapping animation patches, text and interleaf tiles. Each portrait has 160 × 80 pixels above its dialogue. Saint Orra has 160 × 112 above the street controls.

This development target has its own opening replay. The regular mine preview, automatic freight observer, qualification scripts and Sites deployment continue to use the released mine.
