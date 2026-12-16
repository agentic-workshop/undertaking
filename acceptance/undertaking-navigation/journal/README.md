# Undertaking menu journal compatibility

Run the native PyBoy replay with the battery ROM and its matching sibling `.noi` file. The replay writes one `report.json` with cartridge and fixture digests, slot sequences, profile bytes and campaign values. It keeps ROM copies and SRAM in temporary storage.

```sh
"${REPLAY_PYTHON:-python3}" -B acceptance/undertaking-navigation/journal/replay.py \
  --rom /path/to/undertaking.gbc \
  --out /path/to/journal-results
```

- Start with blank SRAM, the earlier [A House patent](../../undertaking-first-shift/lessons/checkpoints/a-house-patent.sav) v7 journal and the documented [v4 through v6 migration fixtures](../../undertaking-hours/migration/README.md). Check Quarter on first use, then import and re-sign each older campaign.
- Select Half, Quarter and Full with the Game Boy pad. Check the selected text, Guide art allocation and identical Guide orders. Save, cold reopen each layout, change it without saving and use the in-game restore to retrieve the signed preference.
- Compare every packed campaign byte, including both owned mines, for the v7 saves. Check that each write retains the full previous slot and that browsing, cold resume and in-game restore preserve SRAM byte for byte.
- Damage each preference field on a disposable journal copy and check that the newest campaign opens in Quarter. Damage the newest campaign payload instead and check that the earlier shift opens in its own saved Half layout.
