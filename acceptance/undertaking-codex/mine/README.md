# ONO-088 · The working pit

[Mine entries](../../../mine/campaign/codex/entries/mine/index.mjs) cover all 39 keys in the first six shelves. The native House glyph check in `campaign/codex/pages/layout.mjs` measured 148 pixels on the widest body line. The 61 leaves contain 122 links. The 39 titles and 84 aliases include every old heading in `catalogue/shelf.mjs`.

Run `node acceptance/undertaking-codex/mine/check.mjs` at the repository root to compare the original headings, gauge plates, names and links against the completed catalogue.

## Finding the old folios

Paths in this table start in `mine/`. The headings follow the two halves of each page in `src/book.c`.

| Lines | Old headings | Article keys | Rule or reading |
|---|---|---|---|
| 32–39 | Till · Ore mined | till · ore_mined | src/hud.c 148–164, src/ui.c 1194–1248 |
| 42–44 | Crew · Threats | crew · threats | src/sim.c 473–491 and 580–586, src/sim.h 11 |
| 47–49 | Steam · Fuel | steam · fuel | src/sim.c 438–510 |
| 52–54 | Depth · Truck load | depth · truck_load | src/world.h 7–27, src/sim_freight.c 290–334 |
| 57–63 | Reserve · Spendable cash | reserve | src/sim.c 115–133, campaign/estates.c 191–207 |
| 66–73 | Credit covers · $48 credit cap | pit_credit | src/sim.c 131–191 and 331–372 |
| 76–78 | Recovery · Recovery route | recovery | src/sim.c 221–251, campaign/estates.c 101–136 |
| 81–83 | Placement · Tunnel face | placement · gallery | src/placement.c 81–156, src/world.c 72–112 |
| 86–88 | Freight · Freight route | ore_route | src/sim_freight.c 112–194 and 235–334 |

`house/story.c` 225–285 gives the drum exception. The first repair needs a signed agreement. `campaign/shifts.c` 136–204 handles delegated production separately from carts in command. `src/ui.c` 564–621 and 1194–1248 place Accounts on the second Economy page.

The gauges use both framed rows in field order. The two separate warnings in `src/hud.c` 16–17 and 162–163 occupy columns 1 and 16. See `campaign/codex/specimens/sources.mjs` for the GALLERY lamp, lit track and running drill. ROUTE pairs CART_G2 with CART_LOAD_HIGH, CAGE_G2 with LIFT_CARGO and CRANE_G2 with CRANE_LOAD.

## Following the advice on the cartridge

Run `"$PYTHON" -B acceptance/undertaking-codex/mine/pad.py /tmp/pit-proof` from the repository root with a campaign build and its symbols. It writes native captures, field readings, decoded menu text, orders and a frame-numbered pad trace in the output directory. The player uses only the pad. The observer checks the visible gauges, both warnings and conservation of every unit of ore.

The initial mechanics check used the private pre-Codex campaign build with SHA-256 `1a233a637cd6b1b804dd83139bc61792a4a2eb2dc6985529557f44c579b1c042`. Its symbol file has SHA-256 `ef106c53a9a86a682f83c5a34abb2b219e9a1dae6aec50b508a4210b811f7790`. These work ticks are observations on deed 51A7 with the Repair note. The final reader has its own capture and navigation tests.

| Tick | What the player did and saw |
|---|---|
| 32–47 | The drum burst at 32. Word reached town at 42. Signing and fitting restored work. The pit held $40. |
| 47–48 | Select, Down twice, A opened Mine Status. Right showed Keep $24 and Spend $16. The $18 Haulage order needed $2 more. Four ore had been cut and none sold. |
| 75–119 | After menus closed, six ore rode the cart at 75 and the lift at 97. At 108 the crane held four and the truck two. At 119 six had sold and $55 paid for Haulage, leaving $37. |
| 500–505 | All 48 had sold. A then Info at X7, depth 8, offered the Sell drill remedy. Draw surplus left $24. |
| 650–655 | The lift fell to 19 HP. Tunnel at X11 and X12, Lamp and Rail at X11 and Drill at X12 cost $23. Repair at X10, depth 4, used the last dollar and borrowed one. Both warnings appeared. |
| 658 | Sell drill at X7 returned $6. The pit kept $5. Only the threat warning remained. |
