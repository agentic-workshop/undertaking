# The illustrated Field Codex

**Backlog brief · 12 December 2026** · [Fifteen work packets](../../../FEATURE_DECOMPOSITION.md#illustrated-field-codex) · [Acceptance gate](../../../gates/UNDERTAKING-CODEX.md) · [One-to-one sheet](proof.png)

A player is halfway through extending a railway. The truck is empty. Is the cart still down there, or has the seam run dry? The book should show what the loaded cart looks like, tell the player where to check next, and leave the pending order exactly as they found it.

JC requested a separate submenu, wiki-style navigation, consistent page design and the game’s own sprites and illustrations. The controls, chapter names and composition below are design proposals. This feature is planned separately from the [handheld checkpoint](../../../acceptance/undertaking-campaign/README.md).

[![Six layout studies using the game’s type and artwork. The top row goes from Contents to Freight to Ore route. The second row shows underground creatures, an officer and rail travel.](view.png)](proof.png)

These are design studies rendered from the source art and lettering. Each image is 160 × 144. The sheet above uses integer enlargement. The in-game implementation and physical review have their own packets.

## A lookup from the pit

1. Press **Start**, choose **Info / Codex**, then **Freight**. The selected row shows the cart as it appears on the working mine.
2. Choose **Ore route**. Compare the cart, cage and crane. A small field icon below each drawing ties the two views together.
3. Choose **Stalled loads**. Follow **Lift** to distinguish damage from a wait for cargo. Follow **Steam** if the cage lacks power.
4. **B** steps back through exactly those links, restoring the focused row and page. **Start** goes straight back to the order. No shift has passed and no order has been signed.

A second route starts at the House. Look up **No dividend** in the alphabetical index, follow **Dated statements**, then **Dove Relay**. Read about the delay without remotely refreshing the pit or acknowledging unread news.

## Three entrances, one set of controls

| Button | Proposal |
| --- | --- |
| Up / Down | Move the marked row in a list or among the links below an article. |
| Left / Right | Turn the indicated leaf or list page. Show boundaries and current position. |
| A | Open the selected section, entry or related topic. |
| B | Retrace one step. At Contents, return to the title, mine pause menu or journal with the opening row selected. |
| Select | Go directly to Contents. Keep a way back to the previous reading position. |
| Start | Close in one press. Resume the prior mine view or restore the title or journal. |
| A+B | Ignore in the reader. The mine’s zoom command remains available on return. |

The title has no deed. It shows general rules and safe examples. Keep the current **Read Codex** choice. In the House, retain journal functions and give the reader its own named row. An article may explain how to save, borrow or ride. No link can perform the action. A future **Under the cursor** shortcut should resolve to the same article ID as the subject list.

## Editorial map

The studies show eight initial rows. The final shelf can have further pages and an A to Z directory with jump ranges. Store terms, synonyms and symptoms as references to one article. Preserve the selected link even across a cycle. If a longer trail runs out of room, keep the root and newest steps and expose a clear shortcut home.

| Find by subject | Find by symptom or term | Follow the link to |
| --- | --- | --- |
| First shift | Broken lift, drum, how to return | Opening agreement, reserve, post an officer |
| Gauges | What does the exclamation mark mean? | Pit arrears, threats, Accounts |
| Mine works | No steam, dark tunnel, seam exhausted | Boiler, lamp, gallery, research, recovery |
| Freight | Empty truck, stuck cart | Rail, cage, crane, ore grades, sale |
| Threats | Fungus, vine, ooze | Warning, damage, repair, escalation |
| Money | No dividend, two debts, missed payment | Pit till, lending, signed statements, city credit |
| The House | Officer on duty, absent Regent | Hire, appoint, expertise, dispatch, journal |
| Travel | Why is the report old? | Journey length, depot, relay, sites and inquiries |
| Saint Orra | No Glass, inactive workshop, no vote | Cinder, Salt, staffing, fee, support, election |
| The mountain | Tremors, oath, provision | Known signs, terms of a pact, remaining time |

**Keep the old answers.** The [nine original folios](../../../mine/src/book.c) cover Till / Ore Mined, Crew / Threats, Steam / Fuel, Depth / Truck Load, Reserve / Spendable Cash, Credit Covers / $48 Credit Cap, Recovery / Recovery Route, Placement / Tunnel Face and Freight / Freight Route. Preserve all eight icons and the separate warnings. Reconcile the [House guide](../../../mine/campaign/desk.c), [recipes](../../../mine/campaign/borough.c), [credit](../../../mine/campaign/finance.c) and [mountain](../../../mine/campaign/conclusion.c) with those entries.

## A worked article

> **Where is my dividend?**
> The statement says Report 32. It is shift 34. The next post is two shifts away.
> Six ore sold for $30. Wages and coal took $4. The rider carries $26 and two Salt.
> On shift 35 the old statement still stands. At 36 the rider brings report 33 and the proceeds.

This example follows the Orphan Hill replay on deed 51A7. Print the second and third lines on later leaves. Label the numbers as an example. A live lookup must never disclose the contents of a message still on the road.

**Check the names on the buttons.** Replace the obsolete Funds instruction with **Select → Mine Office → Economy → Right → Accounts**. A pit’s operating credit, an opening agreement and a city note are different debts. Distinguish the cost per batch from stock held. Show which account pays a steward’s bill. Verify the rules against the reviewed ROM after balancing.

## Art and layout

| Native study | Source & treatment | Object estimate · peak per line |
| --- | --- | --- |
| [Contents](01-index.png) | Paper banner, glyph beside each row, enlarged selected object | 18 · 5 |
| [Freight](02-freight.png) | Rail engraving, topic list and loaded cage | 18 · 4 |
| [Ore route](03-route.png) | Three masked 24 × 24 cargo poses, corresponding small sprites and two related links | 31 · 9 |
| [Threats](04-threats.png) | Cave scene, three detailed specimens and their field marks | 27 · 9 |
| [Officer](05-inez.png) | Portrait, short caption and links to posting and the desk | 1 · 1 |
| [Rail travel](06-travel.png) | Express banner and the journey engraving | 31 · 10 |

The last study already occupies a full scanline of objects. Keep the cursor and ornaments on other rows. These counts come from composing the studies. Verify them against the LCD and actual object table when the reader runs.

- Use a five-row banner for lists and ordinary articles, a ten-row plate for portraits and a fixed final control row. Brass headings, cream type, a marker as well as a highlight, and occasional neon detail tie the screens to the House. Prioritise a legible example over an extra line. A portrait should not speak while the reader is silent.
- Draw from the [vignettes](../../../mine/campaign/art/vignettes.mjs), [officers](../../../mine/campaign/art/portraits.mjs), [field icons](../../../mine/campaign/mine/overview.mjs), [detailed equipment](../../../mine/campaign/mine/actors.mjs) and [creatures](../../../mine/campaign/mine/stamps.mjs). Detailed machinery is composed into the mine background. Use its masks and decoded tiles, since the ordinary object table can contain no pieces for those poses.
- Do not pass an ore icon off as a regional trade good. Give an unfamiliar good a clear name beside the correct workshop. Use a generic landscape at the title. A portrait shared among several officers must not give away the current roster. Avoid hidden images, ending names, unseen reports and the chosen power even in links and indexes.

First implement the [catalogue](../../../FEATURES/ONO-083-index-the-codex-by-subject-and-by-name.md) and independent interaction and art studies. Consult [architecture](../../../ARCHITECTURE.md#illustrated-field-codex) before allocating memory. The [reader gate](../../../gates/UNDERTAKING-CODEX.md) defines the later measurements.

## Regenerate the studies

From the repository root, use Node to rebuild the six PPM files from the existing art tools. The [study script](layouts.mjs) checks glyphs, pixel bounds, palette capacity and object slots.

```sh
out=$(mktemp -d)
node references/undertaking/codex/layouts.mjs "$out"
```
