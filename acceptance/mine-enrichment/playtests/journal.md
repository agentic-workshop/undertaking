# Prime Playtester journal

## Mine Panels baseline

The loopback preview at `http://127.0.0.1:8769/` served a 32,768-byte cartridge with SHA-256 `91df14a710e3402166a6c1f2d53c3c3174285416d205f0b9000bdd284b1cd301`. The telemetry metadata agreed with the downloaded bytes. The baseline source revision is `af2912f3931a821c7ce82aa651e1c552c748591e` and the power-on seed is `51A7`. [Measurement baseline](../measurement/README.md) · [First shift instructions](../../../mine/README.md)

### Visible play coverage

| Route | Cartridge controls | Expected observation |
| --- | --- | --- |
| Surface and economy | A on the shaft head, open Info, back out, Select then A, Right, Left | Site and Economy panels retain the field and HUD. The shift clock holds. Both Economy pages are reachable. |
| First sale and alternative shallow route | Let the field run until dispatch, sink at depth 8, then tunnel east twice. Attempt Rail without a Lamp and Drill without a connected Rail. Complete Lamp, Rail and Drill. | Six starter ore units earn $30. The two blocked orders leave spending unchanged. The completed route produces and ships ore. |
| Research and combat | Select then Research. Try Armour before Haulage, buy Haulage, observe an enemy attacking a newly built drill, then install a powered Turret and repair. | Armour shows its prerequisite. Haulage costs $18 and unlocks Fast Cart. Damage, defence and repair have visible effects and preserve cargo accounting. |
| Seed replacement | Start, Down, A. Use Select to copy `51A7`. A reviews and B cancels. A twice confirms. Repeat and edit one digit after Select. | Review leaves the running shift untouched until confirmation. Replaying `51A7` reproduces the starting state. The edited seed starts a distinct shift. |
| Landing and movement limits | On separate `51A7` shifts, extend the shaft and open the first deeper tunnel at depth 20 or 24. Try the alternate row after fixing one landing. Move to depth 63, press Down again, then return via Mine Office Surface. | The first cut fixes the cart landing. The unused row stays unavailable. The cursor and viewport clamp at the bottom while the HUD stays fixed. |

The visible view is the playtest surface. Build identity, seed, controller sequence, expected and observed outcome, and settled frame or tick are recorded below for each session as evidence becomes available.

### Playtester preview integration

The integration ran the same local Binjgb runtime and browser assets in the repository's simulated DOM. It used the shipped keyboard listener and observed settled cartridge frames. The memory-write counter stayed at zero throughout the run. Visible Codex tab observations are recorded separately when available.

| Seed and shift | Settled frame / tick | Observed outcome |
| --- | --- | --- |
| `51A7`, 1 | 73 / 0 and 136 / 1 | A, Up, A opened Lift Info and held the tick for 24 LCD frames. Select, A, Right, Left cycled the Economy pages. B twice closed each branch. |
| `51A7`, 1 | 1758 / 109 and 2154 / 117 | Six ore units paid $30. The till read $62. Cancelling Sink and confirming the two denied construction orders charged $0. Paid Sink, Tunnel, Tunnel, Lamp, Rail and Drill totalled $31. |
| `51A7`, 1 | 4235 / 255 and 4349 / 255 | Six east ore passed from cart to lift and sold. Revenue reached $120. Armour required Haulage, which then unlocked Fast Cart for $18. |
| `51A7`, 1 | 7871 / 488 and 8451 / 519 | The wave reduced the east drill to 10 HP. The new Turret fired, the wave retired and Repair restored 12 HP for $5. |
| `51A7`, 2 | 8531 / 0 and 11344 / 168 | Start, Down, A, Select, A, B, A, A confirmed a fresh `51A7` shift after a cancelled review. It sold its first load at tick 109 again. Building at depth 20 fixed the cart landing. The depth-24 site showed only Info. |
| `51A8`, 3 | 11772 / 0 and 14629 / 172 | The previous sequence with Right three times and Up after Select started `51A8`. This shift committed the depth-24 landing and the depth-20 site showed only Info. |
| `51A7`, 2 and `51A8`, 3 | 11661 / 187 and 14974 / 193 | The depth limit held at 63 with scroll 48. Select, Up, A returned the reticle to the surface and scroll 0. |

### Existing Codex preview tab

The supervising agent activated the playtester on the existing `:8769` tab for the released ROM. The tab showed **Take control** and the active **Start the baseline seed** checkpoint. Further visible checkpoint rows are pending capture.

### Released ROM, independent native controller passes

Fresh PyBoy sessions ran cartridge `91df14a710e3402166a6c1f2d53c3c3174285416d205f0b9000bdd284b1cd301` from cold boot. The passes used cartridge buttons and idle frames. Read-only samples recorded state at the VBlank wait. Observations include the rendered 160 × 144 LCD, and frame numbers are local to each pass. [Native replay procedure](../../../mine/README.md)

| Route | Controls and observed result |
| --- | --- |
| Surface and accounts | A → Info at the lift showed `HP 20/20` and `ORE LOAD 0`. B returned through Site to the field. Select → Economy, Right, Left cycled `MINE STATUS 1/2`, `ACCOUNTS 2/2`, `MINE STATUS 1/2`. The HUD stayed visible and the tick held in each panel. |
| Starter freight | The `51A7` field ran to truck dispatch. A 6-unit shipment paid $30 at frame 1797, tick 109. Accounts showed `SOLD 6` and `ORE SALES $30`. Cash after fuel and wages was $62. |
| East recovery route | At depth 8, Sink quoted $8. After cancellation with B, a second review could confirm it. East Tunnel × 2, Lamp, Rail and Drill cost $23. Early Rail refused with `NEEDS A LAMP`, and early Drill refused with `NEEDS ROUTE TO SHAFT`. Both left cash and topology intact. The east drill connected at tick 117, extracted at 135 and loaded six units into the cart at 203. The batch reached the lift at 221, the crane at 232 and sold by truck at 255. |
| Research and defence | Armour showed `NEEDS HAULAGE RESEARCH`. Haulage cost $18 at tick 255. A hostile dropped the east drill from 12 to 10 HP at tick 488 and the Site panel foregrounded Repair. The new $16 Turret first fired at tick 490. At tick 514, the drill was back to 12 HP with six units still in its buffer. The HUD still showed `FOES 1` during the destroyed threat's retirement animation. |
| Seed replacement | Start, Down, A, Select copied `51A7`. A opened `RESTART SHIFT?` and B returned to the editor with the shift held. Confirming `51A7` twice produced the same starting mine. In the separate boundary pass, Right × 3 and Up edited the copy to `51A8`. Review and cancellation held the previous shift at tick 168. A twice started `51A8` at frame 3182, tick 0, with $44, fresh infrastructure and different ore placement. |
| Landing and funds | Separate `51A7` shifts opened a first deep landing at 20 and at 24. In the boundary pass the depth-20 quote read `LANDING 20 / CLOSES DEPTH 24`. With $32 on hand the next $11 Sink showed `LOW CASH` at tick 114, preserving the $24 reserve. A later starter sale funded it. The reachable alternate row at x11/depth 24 then showed `ROCK` and `INFO` only at tick 167. A `51A8` pass that chose depth 24 showed the reciprocal result at x9/depth 20, tick 182. |
| Arbitrary-depth tunnel baseline | After Sink extended the shaft from depth 8 to 12, A at x11/depth 12 showed `ROCK` and `INFO` only at frame 414, tick 5. The player could inspect the face and had no Tunnel order. This is the released-ROM observation for the pending arbitrary-depth tunnel feature. [ONO-034](../../../FEATURES/ONO-034-open-two-cell-tunnels-at-any-supported-shaft-depth.md) |
| Bottom viewport | Holding Down reached depth 63 and viewport offset 48. A further Down held both bounds. Opening the Site panel retained the bottom reticle and `DEPTH 63`. Select → Surface returned to x10/depth 4 and viewport offset 0. |
| Paid full load | A separate `0002` shift used normal orders to fill all 24 machine slots. At frame 35151, tick 1990, three live threats, a powered depth-56 Turret, loaded deep carts and a returning loaded lift ran together. The nine native stress checks passed. |
| Shaft and machine caps | A at the depth-56 shaft tip followed by review displayed `BEDROCK LIMIT` for the $20 Sink at frame 35170, tick 1990. After extending the lit gallery to x13/depth 56, A → Build → Turret displayed `MACHINE LIMIT` for the $22 order at frame 35266, tick 1992. Both reviews charged $0, kept all 24 machines and left the selected cells intact. |

### Released ROM, independent Chromium controller pass

An isolated Chromium session opened the loopback preview. The browser bridge verified the loaded Binjgb cartridge as `91df14a710e3402166a6c1f2d53c3c3174285416d205f0b9000bdd284b1cd301`. The session used keyboard input and observed read-only settled samples from the page's bridge. [Browser controls](../../../mine/README.md#first-shift)

The browser accepted Z → Down → Z at the shaft head. `LIFT` Info opened at browser frame 61, tick 0. The tick stayed at 0 through a 900 ms wait. X twice returned to the field. Shift → Z → Right → Left navigated Mine Office, Mine Status, Accounts and back to Mine Status. Paging held tick 1. Canvas captures showed the mine and fixed HUD around the floating panels.

Closing the Office and letting the field run produced the browser Sale receipt at frame 1876, tick 109. It showed `6 ore from this load · 1 shipment` and `6 ore × $5 = $30`. Reopening Accounts at frame 1938, tick 109 showed `SOLD 6`, `ORE SALES $30`, `WAGES $4`, `COAL PAID $8`, and $62 in the HUD. [Browser receipt capture](baseline/first-sale.png)

A second isolated browser pass extended the shaft with the $8 Sink, moved to x11/depth 12, and opened the site at frame 239, tick 11. The cartridge showed `ROCK` with `INFO` as the sole action. Pressing Z selected Info, with spending held at $8. The same pass used Start → Down → A → Shift → Right × 3 → Up → A to review `51A8`. X cancelled with the previous ledger held at tick 12, and two Z presses confirmed a fresh shift at frame 502, tick 0, with $44. [Depth-12 site capture](baseline/depth-12-site.png)

The floating panel covers the selected tile and reticle at the shallow depth-8 and depth-12 sites. The site header gives the coordinates, and the HUD stays visible. At depth 63, the reticle remains below the panel. This is a visual design observation. At shallow sites, comparing the selected tile with its neighbors requires closing the panel. [Depth-12 site capture](baseline/depth-12-site.png)

After the manual seed change, clicking **Start playtester** switched the button to **Take control** and logged its first checkpoint. At frame 597, tick 0, the harness reported changing seed `51A8` to `51A7`, opening shift 3 with fresh accounts, and moving to the surface-lift check. A trusted ArrowRight keypress from Chromium restored the **Start playtester** button and produced `Keyboard takeover. You have control.` The checkpoint count held for the next 800 ms. [Keyboard takeover capture](baseline/keyboard-takeover.png)

A west-side browser pass opened the two-cell-high tunnel at x6/depth 8 for $3. The inherited starter lamp lit the new site. Reviewing Rail there at frame 264, tick 10, displayed `NEEDS ROUTE TO SHAFT` and left order spending at $3. At x7, the adjacent Site panel identified the starter Drill between the new tunnel and the rail towards the shaft. This is a released-ROM case for rail continuity through equipment. [ONO-028](../../../FEATURES/ONO-028-build-continuous-rail-through-working-machinery.md)

A full wall-clock playtester run in an isolated Chromium session completed the first east route under `51A7`. Its log recorded the completed $31 build at tick 117, six east units sold and Haulage unlocked at tick 255, drill damage at tick 488, and full 12 HP restored for $5 at tick 519. At browser frame 8530 it confirmed the same seed and recorded a fresh shift at tick 0. Clicking **Take control** then returned control successfully. The route passed with no mismatches.

## Provisional enrichment playthrough

This pass checks the playtester against the 64 KiB development ROM `ac39ebbea9f0b8987a6b5dc5f0ac6a87e3fb9588d0ddca6900816180148007b5` and its matching state model in Binjgb. The ROM predates final visual assets and salvage. It ran on an isolated loopback port with a simulated DOM. The shipped keyboard handler accepted the controller traces and the memory-write counter stayed at zero.

| Seed and shift | Settled frame / tick | Observed outcome |
| --- | --- | --- |
| `51A7`, 1 | 2907 / 171 | The first two sales funded Sink, two row-9 cuts, Lamp, Rail and Drill. Rail installed on the drill pad for $4 and the drill stayed connected. |
| `51A7`, 1 | 4513 / 277 and 4552 / 278 | A free cart took six ore at tick 232 and released its row when the lift took the load at tick 251. The truck paid by tick 277. Down, Left, A, A on the overlap below the drift refused excavation under the roof guard. The rejected order had no debit. |
| `51A7`, 2 | 4636 / 0 and 6611 / 117 | Start, Down, A, Select, A, B, A, A replayed the same seed. East depth 10 opened before the overlapping east depth 8 was refused under the floor guard. West depth 11 opened independently. |
| `51A8`, 3 | 7136 / 0 and 9813 / 164 | Right × 3 and Up changed the copied seed. The $62 first-sale till paid $18 Haulage and $10 Fast Cart. A starter cart crossed one cell in three ticks with research and two once the equipment was installed. |
| `51A7`, 4 | 10358 / 0 | Right × 3 and Down restored the original seed. Both preceding routes exercised depth 63 and the Mine Office Surface shortcut. |

### Same-seed spending comparison

Two further Binjgb shifts ran the provisional ROM from identical `51A7` starts with controller-only inputs. The first sale cleared $62 cash in both at tick 109.

- **Build first.** Sink $8, Tunnel $2 twice, Lamp $3, Rail $4 and Drill $12 left $31 cash at frame 1799, tick 112, with the second drill installed and six units sold so far.
- **Logistics first.** Haulage $18 and Fast Cart $10 left $34, then Sink $8 and the first $2 Tunnel reached the $24 reserve. Reviewing the second Tunnel at frame 3634, tick 112 showed low cash and held spending at $38. The $2 cut went through at frame 4360, tick 159 after the next sale. The journal keeps the reserve-guard refusal separate from the paid build.

**Balance hypothesis.** These first-sale paths trade early production for faster pilot freight. A player can commission the whole row-9 drill route immediately or reach the second receipt with faster carts and a partly opened route. This pass measured the opening decision. It did not measure lifetime return on either path.

### Provisional enrichment ROM, independent Chromium controller pass

The separate browser preview verified the loaded 65,536-byte probe ROM as `ac39ebbea9f0b8987a6b5dc5f0ac6a87e3fb9588d0ddca6900816180148007b5`. On seed `51A7`, the $8 Sink reached depth 12. At x11/depth 12, the Tunnel quote showed `TWO HIGH / DEPTH 12` and charged $2 on confirmation at frame 292, tick 13. The next $2 cut extended the same row to x12 at frame 371, tick 15. At x11/depth 10, reviewing Tunnel displayed `NEEDS ROCK BELOW` at frame 465, tick 19, with cash and construction spending unchanged. A $2 cut then opened the west shaft face at x9/depth 11 at frame 597, tick 24. The field showed the east and west drifts at independent elevations. These observations apply to the provisional probe ROM. [ONO-034](../../../FEATURES/ONO-034-open-two-cell-tunnels-at-any-supported-shaft-depth.md)

## Integrated candidate playthrough

An independent native pad replay and the full three-shift Binjgb playtester passed on the 64 KiB integrated candidate `41ff275862cf01531c1a36a7b34aa85cc867dfcf990fe905ec35aee29e52c642`. The browser test used exact copied ROM and linker symbols, its generated native replay, and the matching state model. The starter sale, connected free-depth freight, both buffer refusals, split east/west elevations, logistics purchases, seed replacement and bottom bounds all passed without emulated memory writes. This check predates the full combined qualification.

In the separate PyBoy sequence on the same bytes, the first sale paid six units at frame 1802, tick 109. The player-built east route shipped by frame 4551, tick 255. A live threat damaged the east drill at frame 8272, tick 488. The new Turret fired at frame 8437, tick 491, and the repaired drill and cleared wave were verified at frame 8873, tick 517. Start and the seed editor reset the same mine at frame 8964, tick 0, before both deeper routes and bottom bounds were exercised.

## Final cartridge playthrough

The frozen 65,536-byte cartridge `bfeb1caedf37601e3855d4db62092af8ff1e78289eb5defa3eab485c84f8d308` and symbol file `ab89d7207ae95e1cd2b23456c6bb8ba019ec1527c2086842ba9c6582a9b87073` passed a fresh native pad replay and all six playtester tests. Binjgb used the shipped keyboard handler and recorded three completed shifts with zero emulated memory writes. The five input tests also checked exclusive control, visibility and manual takeover. [Playtester replay](../../../mine/tests/preview/prime-playtester-replay.mjs)

| Seed and shift | Settled frame / tick | Observed outcome |
| --- | --- | --- |
| `51A7`, 1 | 1763 / 109 and 2924 / 172 | The first six ore paid $30 into a $62 till. The two cuts, Lamp and connected Drill established row 9. An additional Rail shared the drill pad. |
| `51A7`, 1 | 4528 / 277 and 4568 / 278 | Cart pickup was tick 232, then the lift freed the temporary cart slot at tick 251. The shipment sold by tick 277. The attempted lower cut failed the roof guard with no debit. |
| `51A7`, 2 | 4653 / 0 and 6639 / 117 | Start → Down → A → Select → A → B → A → A replayed `51A7`. An east depth-10 cut blocked the overlapping upper depth-8 cut under the floor guard. The west cut opened independently at depth 11. |
| `51A8`, 3 | 7170 / 0 and 9853 / 164 | Three Right taps and Up edited the copied seed. The first sale paid for $18 Haulage and $10 Fast Cart. The cart crossed in three ticks after research and two after fitting the rail. |
| `51A7`, 4 | 10407 / 0 | Three Right taps and Down restored `51A7` through the seed editor. Both preceding paths clamped at depth 63, offset 48, and returned to the surface with Mine Office → Surface. |

In PyBoy on the same frozen bytes, the east route completed its sale at frame 4560, tick 255. A live attack damaged the drill at frame 8283, tick 488. Its Turret fired at frame 8451, tick 491. The cleared wave and repaired drill were verified at frame 8890, tick 517. The subsequent same-seed shift opened at frame 8981, tick 0.

### Integrated enrichment candidate, independent Chromium passes

The independent browser preview verified 65,536-byte ROM `41ff275862cf01531c1a36a7b34aa85cc867dfcf990fe905ec35aee29e52c642`. A manual `51A7` shift confirmed the $2 east cut at x11/depth 12 at frame 282, tick 12, and the $2 same-height extension at x12 at frame 361, tick 15. At x11/depth 10, the visible `NEEDS ROCK BELOW` refusal at frame 454, tick 18, left spending unchanged. A $2 west cut opened x9/depth 11 at frame 587, tick 24. The separate elevations were visible when the panel closed.

In a fresh browser session, the opt-in playtester reached the $30 starter dispatch at tick 109. At tick 171, it finished the depth-9 recovery route and laid a further Rail on the operating Drill pad. The cart took six ore at tick 232, the lift freed the cart slot at tick 251, and the shipment sold at tick 277. A lower overlapping cut failed the roof guard and cost $0 at tick 278. Same-seed review, cancellation and confirmation opened shift 2 at frame 4643, tick 0. Clicking **Take control** returned control. The route passed with no mismatches. [ONO-028](../../../FEATURES/ONO-028-build-continuous-rail-through-working-machinery.md) · [ONO-034](../../../FEATURES/ONO-034-open-two-cell-tunnels-at-any-supported-shaft-depth.md)

### Final enrichment ROM, independent Chromium passes

The browser verified the final 65,536-byte ROM `bfeb1caedf37601e3855d4db62092af8ff1e78289eb5defa3eab485c84f8d308`. In the manual `51A7` shift, the $2 quote at x11/depth 12 showed `TWO HIGH / DEPTH 12` at frame 261, tick 11. The cut committed at frame 282, tick 12. An adjacent $2 cut extended the east gallery to x12 at frame 360, tick 14. At x11/depth 10, the order showed `NEEDS ROCK BELOW` at frame 454, tick 18, and charged $0. The opposite shaft face accepted a $2 cut at x9/depth 11 at frame 585, tick 23. The field showed the staggered cuts, with $28 in the till and $14 spent on construction. [Depth-12 quote](final/depth-12-quote.png) · [Staggered tunnels](final/staggered-tunnels.png)

The opt-in playtester completed its first recovery shift in a separate browser session on the same final ROM. The starter truck paid $30 at tick 109. At tick 172 a second Rail shared the built Drill pad at depth 9. The cart took six units at tick 232, the lift took custody and freed the cart slot at 251, and the truck sold the load at 277. At tick 278 the overlapping lower cut failed the roof guard with $0 charged. The harness reviewed, cancelled and confirmed a same-seed restart, recording shift 2 at frame 4653, tick 0. Clicking **Take control** stopped the run. No checkpoint mismatched. [First recovery shift log](final/first-recovery-shift.png)
