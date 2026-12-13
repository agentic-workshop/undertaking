# ONO-083 · Two ways to find a rule

At the title choose **Read Codex**. In Contents, choose **Freight → Lift** to see the cage. The same article opens from **A to Z → A B C → Cage** and **A to Z → J K L → Lift stopped**. If the truck is empty, try **Empty truck** instead. That opens a diagnosis with a link to Lift.

## Repeat the check

Run from the repository root with Node. The first command prints a summary. The second adds a coverage table keyed by stable article name, including the rule source, home, title, leaf count and every route.

```sh
node acceptance/undertaking-codex/catalogue/check.mjs
node acceptance/undertaking-codex/catalogue/check.mjs --paths > /tmp/codex-paths.json
```

Each route starts in fresh Contents. Each pair is **[leaf, selectable row]**, counting from one. Turn Right to the leaf, move Down to the row, press A and repeat. For example, `[[1,5],[1,6]]` opens Freight and its sixth item, Lift. No route depends on another article's links or an existing deed.

The check links [the live catalogue](../../../mine/campaign/codex/compiler/link.mjs) in memory. It pairs the displayed rows with their actual destinations, checks alphabetical order across pages and ranges, and requires every title and alias to open the same record as its single subject listing. It counts later alternate text on the original leaf. It also checks the ordered related links on each leaf. The [editorial fixture](../../../mine/campaign/codex/catalogue/shelf.mjs) tests two leaves, a cycle and empty ranges. A second pass gives the fixture a 128-pixel title, “Where did the loaded cart go?” The [two-core replay](../secondcore/README.md) checks real controller input and LCD output separately.

## Old mine folios

The heading pairs come from [book.c](../../../mine/src/book.c) and are checked against the [published campaign](../../undertaking-campaign/cartridge/). The [pit evidence](../mine/README.md) traces readings and prices to the simulation. Both headings in a row can share one article.

| Folio | Original index terms | Subject | Article keys in order |
|---|---|---|---|
| 1 | Till · Ore mined | Gauges | `till` · `ore_mined` |
| 2 | Crew · Threats | Gauges | `crew` · `threats` |
| 3 | Steam · Fuel | Gauges | `steam` · `fuel` |
| 4 | Depth · Truck load | Gauges | `depth` · `truck_load` |
| 5 | Reserve · Spendable cash | Pit accounts | `reserve` |
| 6 | Credit covers · $48 credit cap | Pit accounts | `pit_credit` |
| 7 | Recovery · Recovery route | Mine works | `recovery` |
| 8 | Placement · Tunnel face | Mine works | `placement` · `gallery` |
| 9 | Freight · Freight route | Freight | `ore_route` |

**Warning marks** in Gauges separates the till and threat indicators. **Funds** in A to Z leads to Accounts and gives the current Mine Office route.

## Old campaign guide and journal

The published cartridge keeps the four Field Guide labels together at file offset `0x592DA` and the Journal at `0x59AE1`. Next objective occurs in both. The check verifies the cartridge digest and reads the strings from the original groups. Each label must still open one of the articles covering its rule. The summary's `campaign` field gives the exact destination.

| Original group | A to Z term | Where to read the rule today |
|---|---|---|
| Field Guide | Time | Command and shifts covers mine ticks. Travel time covers rides, study, paid work and paused menus. |
| Field Guide | Direct command | Command and shifts, Field controls and Back to the House |
| Field Guide | Appointment | Posting an officer, Authority, City Regent and Escalation. The pit or House pays the bill. |
| Both | Next objective | First shift, Broken lift and Opening agreement. Later goals continue through Ward leases, Election and Mount Orra. |
| Journal | Controls & time | Field controls and Travel time |
| Journal | Refinery recipes | Recipe map and Hand batch |
| Journal | The three paths | Mount Orra and Resolve. The title keeps later details sealed. |

## Subject map

Every subject in the [brief](../../../references/undertaking/codex/README.md#editorial-map) remains a Contents row. Pit accounts, Goods and Workshops give the longer topics their own lists.

| Contents | Try in A to Z |
|---|---|
| First shift | Broken lift, Drum, How to return |
| Gauges | Exclamation mark, Debt warning |
| Mine works | No steam, Dark tunnel, Seam exhausted |
| Freight | Empty truck, Stuck cart, Lift stopped |
| Threats | Fungus, Vine, Ooze |
| Money | Two debts, Missed payment |
| The House | No dividend, Absent Regent, Dispatches |
| Travel | Late post, Freight charges, Survey leads |
| Saint Orra | No vote, Canvass, Stand for office, Frontage, Civic privileges |
| The mountain | Tremors, Oath, Shifts left |
| The Reach | Plot a line, Passenger fares, Charter register, Observatory |
| Pit accounts | Funds, Pit arrears |
| Goods | Glass, Salt, Cinder |
| Workshops | No Glass, Inactive workshop |
