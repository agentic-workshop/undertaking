# ONO-159 · Shelf demand at the Exchange

The trial prices each piece against the public shelf immediately before that piece arrives. Raw goods use bands of four. Finished goods use bands of sixteen. The final band runs up to the 99-piece shelf limit. The counter shows the next single bid, and the lot ticket shows the first and last bids, proceeds, and cash before and after signing. Shift 22 of deed 51A7 uses the same opening stock, ask and purse as the [recorded R8 sale](../../undertaking-balance/market/README.md).

| Rule | Ichor sold | First and last bids | Proceeds | House cash |
| --- | ---: | ---: | ---: | ---: |
| Signed control | 21 | $19 to $19 | $399 | $323 to $722 |
| Shelf demand | 21 | $19 to $4 | $208 | $323 to $531 |

The shelf starts at eight and ends at 29 in both cases. The trial pays four pieces each at $19, $15 and $9, then nine at $4. Sales leave the shift, crisis clock and random state intact.

## Reproduce the checks

Run from the repository root with Python 3, Make, Node and a C99 compiler.

```sh
python3 -B acceptance/undertaking-trials/market/run.py
```

The driver builds the native campaign model and Exchange page with the cartridge's packed record layout. It checks 34,650 lots against repeated single sales and 20,000 buy and sell limits across all shelf and warehouse pairs with varied purse headroom. Other cases cover a refused 92-piece Cinder lot, the $238 sale that fills the shelf with 91 pieces, the $65,535 purse ceiling, a two-piece Glass receipt under heat and sponsored frontage, and the unchanged quotes and effects of family freight and lending. The layout checks use the cartridge font advances.

The changed cartridge objects fit in their original banks. Trade adds 735 bytes to bank 18 and the Exchange page adds 407 bytes to bank 24. The control objects compiled without the trial define match the signed source after accounting for the temporary source filename. The previous market study still produces its published results across all 263 deeds when compared without its archived source-file hash. Cartridge playback and redraw timings are covered by the integrated trial qualification.
