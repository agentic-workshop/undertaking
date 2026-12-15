# House of Hours research reader

The [patent fixture](../patents/README.md) builds the native page model for six four-item branch tabs, 144 discipline and rank combinations, and 120 quotes. It checks that every discipline opens its matching Codex topic, that current and next effects differ on every available rank, and that only affordable and eligible rank transitions lead to a purchase review. Rank V displays completion. Inspecting the pages and quotes does not change the underlying campaign state.

The fixture also measures actual row text against the cartridge font advances, with the Hours brackets and information glyph. It checks prose within 150 pixels and actions within 138 pixels at shift 65,535 with a crisis clock. The last host run passed every view. GBDK separately compiled the reader and patent model for a dedicated 16 KiB ROM bank.

```sh
"$HOME/Library/Application Support/modretro-chromatic/toolchain/.local/gbdk/bin/lcc" \
  -DMINE_BANKED_ROM -DMINE_HOURS -DMINE_TRIAL -DMINE_HOUSE -DMINE_CAMPAIGN \
  -Imine/src -Imine/campaign -Imine/house -Imine/build/campaign-trial \
  -Wf-bo70 -c -o /private/tmp/hours-science.o mine/campaign/hours/science.c
rg '^A _CODE_70 ' /private/tmp/hours-science.o
```

## Native controller

The linked CGB cartridge with SHA-256 `9487d05719bdc4507b28d5454038946b17f1530cd2d9bacd1de8292b1ff398a4` opened all 24 studies through the six tabs on deed `51A7`. Back returned from a study, its Codex article and a cancelled quote to the same highlighted row. The replay compared the full packed Realm before and after reading or cancelling. Haulage I cost $18, took the House from $46 to $28, added one quarter to shift 1, and unlocked the Armour I quote. A cold restore retained Haulage I from the saved v7 journal.

After restore, the replay bought Extraction I–III and Haulage II–V through ordinary work and signatures. Insufficient cash hid the purchase action before work restored the funds. Haulage V displayed the completed patent and offered no sixth purchase. All campaign changes used the pad. The native capture is from the identified candidate, and the host font checks include the later wording changes for plan costs, Archives and Warding. [Controller transcript](native/patent-replay.json) · [Study notes](native/haulage-notes.png) · [Quote](native/haulage-quote.png) · [Receipt](native/haulage-receipt.png) · [Rank V](native/haulage-complete.png)

```sh
python3 -B acceptance/undertaking-hours/science/replay.py \
  /private/tmp/hours-patent-play --rom "$HOURS_ROM"
```

Use PyBoy 2.9 and the cartridge's matching `.noi` symbols. This replay covers the native CGB screen and emulated controller.
