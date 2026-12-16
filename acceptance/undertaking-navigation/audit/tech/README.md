# Patent tabs and linked study notes

Run [replay.py](replay.py) with PyBoy 2.9.0 from the repository root. Supply the linked Hours ROM with its sibling `undertaking.noi` and `menu/reader.json`.

```sh
python3 acceptance/undertaking-navigation/audit/tech/replay.py \
  --rom /path/to/build/undertaking.gbc --out /path/to/evidence/tech
```

The replay loads the *A House patent* journal and uses the pad in Quarter, Half and Full. It writes `report.json` with press frames, tab stages, selected links, return positions, and finance and research readings. Each layout has its own directory of 160 × 144 LCD frames. The emulator reads cartridge state for assertions and loads the shipped journal in memory.

- Open **Patents and research** from Core **Work**. The Workings tab rises by two pixels then one pixel. The changed pixels stay within the Workings tab. Send Left, Right and Left at the first ready frame during consecutive transitions. Down reaches the next Engineering study once. Up leaves the tab strip still.
- Open **Armour**, then **Ranks and requirements**. The inline Haulage link opens the Haulage notes. In **Study notes**, the dynamic **Rank 0/5** caption shows a next price of $28 and opens **Patent level**. **Requires Haulage rank 1** opens Haulage from both Armour folios. B restores the selected link and scrollbar. On the Half list, B returns to Armour at cursor 2, offset 1, and thumb coordinates 110–123. Return comparisons include the entire reader and the playable area below animated list art.
- Open **Review purchase** for Haulage. The quote displays the $18 fee, $21 after payment and a quarter shift. B cancels and restores the review command. Every settled step retains House cash of $39, shift 16 plus one quarter, all 24 study ranks, the legacy research field and both journal slots.

The `cards2` build (`1fca7821e969c5f9d4de832834dadcc113fedc2969c37417bfe6ff2e07922c64`) passed all three layouts.
