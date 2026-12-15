# ONO-210 Permanent works

In *Undertaking, the House of Hours*, the Works tab offers four works at each of the nine holdings. The owner can build one work against Darkness or Wilds and one against Politics or Crime. The works cost $16–24 and remove 10–16 unscaled danger tickets for their hazard. The works, gear, patrols and stewards all feed the same incident calculation. The confirmation shows the price, the opposed work and all four odds before and after, including changes caused by the shared 64-ticket draw.

## House of Hours host observations

The [check](check.c) starts deed `51A7` with leases and cash supplied for a matched comparison. It signs each of the 36 site/hazard combinations through `campaign_act`. Each signature agrees with the confirmation, posts the cost to the House and holding, and takes one quarter. A short purse, repeat work, the opposed option and an unleased site all refuse without advancing the clock or changing the book. All eight installed refinery sockets survive every work and gear order.

The test enumerates the same 64 initial draws in each condition using the campaign RNG and actual incident resolver. Each pair below compares the bare holding with either of its opposed works. Rows are ticket counts per eligible incident check.

| Holding and hazard | Bare | First listed work | Second listed work |
| --- | ---: | ---: | ---: |
| Deep pit, Darkness | 24 | 13 | 29 |
| Deep pit, Wilds | 12 | 14 | 0 |
| Depot, Crime | 21 | 7 | 21 |
| Depot, Politics | 23 | 23 | 11 |
| Glassworks, Politics | 32 | 16 | 32 |
| Glassworks, Crime | 16 | 16 | 1 |

The v7 battery journal restored the pit's two installed works, an independently fitted Glassworks mode, all eight refinery sockets, the purse and three elapsed quarters. An illegal pair and an out-of-range gear setting failed save validation. The combined Works and [Gear](../equipment/README.md) fixture sampled 189 native row-builder cards. The widest prose was 129 pixels and the widest selectable row was 110 pixels. GBDK compiled `security.c` into 4,034 bytes of bank code.

## Reproduce

From the repository root, after generating the House of Hours build assets:

```sh
sh acceptance/undertaking-hours/investments/check.sh \
  "$HOME/Library/Application Support/modretro-chromatic/toolchain/.local/gbdk/bin/lcc"
```

The script uses temporary artifacts and the production C model. Omit the compiler argument to run the host checks alone. The width checks exercise the cartridge text compositor from the host. Controller, browser and physical hardware observations belong to the integrated qualification.
