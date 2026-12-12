# What the mountain reveals

[ONO-091](../../../FEATURES/ONO-091-reveal-the-mountain-without-spoiling-the-deed.md) · [Eight entries](../../../mine/campaign/codex/entries/mountain/index.mjs) · [Catalogue checks](guard.mjs) · [Cartridge comparison](disclosure.py)

The public notebook treats the crew's stories as folklore. Foxfire has a grade, a stock bonus and an extraction cost. The House receives regional samples with the post. A rumour confers no new status on an ore or good.

Six leaves have a second version of the body text. The public awakening is the only condition. No portrait of a power, named ending, combination of trial payments, estate report or actual seed belongs in either version. The home subject, index terms, number of pages, illustrations, controls and destinations stay the same.

| Leaf | Before the notice | After the notice |
| --- | --- | --- |
| Ash Chapel 2 | The closed book | Tonic and extra time |
| Awakening 2 | A sealed notice | Where to reread the public name |
| The clock 1 | What T denotes | The starting count and its cost |
| Mount Orra 2 | Spoiler warning | Three approaches and the oath |
| Resolve 1 | Preparation | Reading the loss against each choice |
| Resolve 2 | Spoiler warning | Goods, leverage and withdrawal |

## Sources checked

- The local grade table, rare seams, loads and damage follow `src/world_ore.c`, `src/minerals.h`, `src/sim.c`, `src/sim_combat.c` and `src/ui.c`.
- The House goods, samples, symptoms and machinery follow `campaign/borough.c`, `letters.c`, `desk.c`, `estates.c`, `trade.c` and `socket.c`.
- The signed offer and its costs follow `campaign/finance.c` and `sleeper.c`. The journey, public notice and trials follow `campaign/land.c`, `conclusion.c` and `sleeper.c`. The record remains the two-slot version 4 format in `campaign/journal.c`.

## Reproduce

Use a completed campaign build, its matching symbols and the project's PyBoy environment. From the checkout root run the following commands with a new scratch directory.

```sh
node acceptance/undertaking-codex/veil/guard.mjs mine/build/campaign/codex.json
python3 -B acceptance/undertaking-codex/veil/disclosure.py /tmp/undertaking-veil
```

The guard checks every linked record, the exact index terms and destinations for this chapter, the visible body text and the unchanging rows around it. It rejects four deliberately bad copies containing a hidden alias, a private portrait, an unknown destination or an ending heading.

The pad replay opens the book on a clean title. It then runs three deeds through the Council using [Run](../../../mine/campaign/playtest.py). In each deed it reads the book before and after a public awakening, saves to cartridge and opens the resulting journal in a new emulator. It checks the cold title before loading, resumes and reads again. In the first resumed session it also starts a different deed and checks the public text returns. A separate cold load rides back to the first pit, pauses and checks all six revealed pages against the same pages at the House. Returning with B must restore the paused screen exactly. The saved bytes must remain untouched.

[Reader](../replay/crawl.py) checks the actual letters, links and cursor on the LCD. Each pass captures both Contents leaves, A to Z, every index page referring to the chapter, its directory and all 17 leaves. Both animation phases of the cave creatures count, regardless of which appears first. The comparison hashes native RGB pixels including the art, page count and links. Any difference outside body rows 7 through 14 on a marked page fails. The test also requires all six new bodies to appear after the announcement and match across all three powers.

In `disclosure.json`, `distinct_powers` must be 3. The four title screens must match both on boot and after selecting Read Codex. The eight public traversals must share one `frames_sha256`, and the six post-awakening traversals must share a different one. Each digest covers the sorted page keys and hashes of the raw 160 × 144 RGB captures. The six paused-mine comparisons are reported separately under `mine_pause`.

The scratch directory holds `disclosure.json`, full-resolution captures, per-screen hashes, the actual 8 KiB journals and the frame numbers of every input. The first post-election journal at `deed-1/live/awake.sav` can also drive the separate reader crawl. No emulator save state, game memory writes or per-article flags are used.
