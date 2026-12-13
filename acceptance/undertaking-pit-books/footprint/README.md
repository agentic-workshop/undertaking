# Two pages, two copies

The first build put the new readout beside the common lettering helpers. SDCC emitted it in eighteen translation units. Moving the helper into [pit_stock.h](../../../mine/campaign/pit_stock.h) keeps one copy with the mine menu and one with the shift orders. Both need local strings because they draw from separate switchable ROM banks.

| Image on this Mac | Linked bytes | Difference from local R8 |
| --- | ---: | ---: |
| R8 from the same toolchain, `b9ea36a2` | 617,834 | 0 |
| First readout, `e07b4d25` | 620,230 | +2,396 |
| Scoped readout, `aa9d72d8` | 618,214 | +380 |

Sixteen unused copies of 126 bytes account for the 2,016-byte reduction. Against the local R8 build only banks 22, 23, 27 and 59 changed size. The fixed bank still has 20 bytes free and fixed WRAM has 39 bytes free. The 1 MiB image uses the existing 8 KiB battery format. See [bank sizes and hashes](link.json) and the [platform comparison](../../undertaking-balance/rebuild/README.md) for the 106-byte difference between the two R8 toolchains.

The [shift comparison](../shifts/receipt.json) records the first candidate. Repeating its 27 account checkpoints on the smaller build produced an identical report after substituting the two new binary digests. Every saved pixel and the complete battery file matched. The longer Warden replay also matched the first candidate at all 88 common captures. The 89th capture in the final comparison is a reading of the first truck sale. Against R8 all accounts matched and four of the 89 captures changed, three mine menus and one pit statement.

Run these commands from the repository root after building the campaign. The verifier checks the linked section sizes and compares the complete fresh receipt to the earlier one.

```sh
out=$(mktemp -d)
python3 -B acceptance/undertaking-pit-books/shifts/replay.py --out "$out"
python3 -B acceptance/undertaking-pit-books/footprint/check.py "$out"
python3 -B acceptance/undertaking-balance/pad/replay.py --compare mine/build/campaign/undertaking.gbc
```
