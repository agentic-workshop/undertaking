# ONO-243 · Player books

The [player kit](../release/Undertaking-First-Shift-185fe5a6.zip?raw=1) contains both volumes under `guide/`. Open `START-HERE.html` to choose a volume. Each book has its own page numbers. The [editable chapters](edition/) and the [build instructions](SOURCE.md) are here for the next revision.

## How the guide teaches

Each lesson names a task and shows what to press, what to look for and how to recover. Use the menu text the player sees. Put conditions and costs before confirmation. Explain a number using its unit, the screen it belongs to and a decision it changes. Quill and Inez introduce the problem. The instructions work even when a reader skips the dialogue.

- **Pages 8–9.** The truck brings $30. The Bank takes $7. Cash in the pit rises from $38 to $61. The following page moves surplus to the House.
- **Pages 26–28.** Ore at the drills falls as the crew cuts it. Ichor held is stock in the warehouse. A flashing square can be water. Move the white corners to it, press A and choose INFO. The worked example has 19 units of copper at $8 each. Put the heavy drill on row 32, one square above the copper.
- **Pages 45–65.** Players can settle the widow’s claim before the Red Abbey lease. Show the fuel needed to come home. The [early verdict checks](../lessons/early-widow/README.md) include two different starting balances and a return with and without an extra coal order.
- **Pages 97–115.** A single change in Union standing can affect the vote at Glassworks. [Two complete runs](../lessons/verdicts/README.md) show when this saves a canvass. The second election example [replaces a pane of Glass](../lessons/replace-pane/README.md) before the climb.
- **Pages 116–131.** The Warden walkthrough includes a worked trial. The player can skip the answers. [Two other victories](../lessons/alternatives/README.md) use the same House. The save instructions explain how to keep a choice of paths or shorten a retry.

## Verification

| Check | Result |
| --- | --- |
| [Manual composition](checks/first-shift-check.json) | 136 pages, 136 bookmarks, 1,119 links and 254 image placements. Twelve fonts embedded. The five text labels over the giant encounter on page 68 are intentional. |
| [Instructions and page references](checks/manual-usage-check.json) | 350 numbered steps, 172 printed internal page references and ten lesson destinations. The check also confirms worked values, optional detours and references to the separate Atlas. |
| [Playthrough Atlas](checks/gazetteer-check.json) | 630 pages, 630 bookmarks and 7,657 links. The 100 journeys cover 1,017 screens and 25,536 presses. Each portrait shows the cartridge panel. There are 41 additional illustrations. |
| [Teaching route](../lessons/whole-route/README.md) | Deed 51A7, Tutorial On, Repair note. A controller replay starts with an empty battery and reaches Warden on Shift 35. The six stages use 1,693 presses and compare 64 native screens. |
| [Reader trials](../readers/README.md) | Independent readers checked the chapters in order and described what to do next. Their findings led to new examples, early warnings and direct routes back to the campaign. |

The writing check sampled 3,377 segments from the main text, headings, captions and help boxes. None of the sampled sentences exceeded 20 words. The count is an editing aid. Special tables, diagrams and the game’s own lettering also received visual review. The guide follows plain technical writing principles without claiming formal ASD-STE100 certification.

## Reproduction

A fresh extraction verified 2,686 source file hashes. The two PDF builds, all three reports, the source archive and the assembled player archive matched their reference copies byte for byte. The environment, required game checkout and macOS fonts are listed in [SOURCE.md](edition/SOURCE.md).

| File | SHA-256 |
| --- | --- |
| `Undertaking-Your-First-Shift.pdf` | `a126a50dcbd40cd3ab52ec47d5e03ff6492bc05ff822143d470be09be912f67f` |
| `Undertaking-Playthrough-Atlas-Expanded.pdf` | `429d10ac7d16d7bf82029527fa29a4334f3b33473d2e840679b4c4b3960b4d67` |
| `Undertaking-Field-Edition-185fe5a6.zip` | `9a5010350ce756610de4c0561e8fcaa9af6ec037c23760da9bc25118fe7c56f7` |
