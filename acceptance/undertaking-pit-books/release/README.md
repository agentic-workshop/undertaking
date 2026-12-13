# Undertaking · Pit Books

**Local playtest 6de07564** · [Offline kit](6de07564/Undertaking-Pit-Books-6de07564.zip) · [Seven playable visits](visit/Saved-shifts.html) · [Full campaign](6de07564/Undertaking.html) · [Battery ROM](6de07564/undertaking.gbc) · [Hashes](6de07564/SHA256SUMS)

The mine menu and shift orders now distinguish ore still under the drills from goods held in the House warehouse. After a local order the receipt shows how much ore sold and how the named good changed over the whole order. The dated pit statement still describes the latest reported shift. Its new **Warehouse now** line gives the current balance. The field guide explains the difference and the $28 working reserve on crew shifts. No change was made to production, loan terms, market prices, rents, campaign clocks, outcomes or journal format.

## Try it

[Watch the 49-second cartridge replay](../film/Ichor.mp4) · [See the recorded frames and timings](../film/README.md)

Open [Saved-shifts.html](visit/Saved-shifts.html). Choose **Nine Bells** with Z. At the game title choose **Enter**, then **Resume**. Run one shift, press Shift to open the desk, choose **Run the works**, then run three. Ore goes from 46 to 43 to 34. Stored Ichor goes from zero to one to four.

Reload and try the two **Physic Row** visits. Each begins at shift 23 with five Ichor, five Salt and no ore under the drill. Leaving the post vacant keeps both ingredients in storage. Putting Miss Finch in charge uses four of each in four shifts. The first Tonic arrives by shift 27. [See both receipts](../orders/README.md) · [Inspect the warehouse](../../undertaking-balance/book/Accounts.html#ichor)

Each visit starts with a private copy of a signed journal. To keep your changes, save in the game and export from the book before you reload. The separate full campaign uses ordinary browser storage. The ZIP includes both players, the account book, matching cartridge, seven journal copies, a guide and internal checksums. Extract it before opening the HTML. [Controls and routes](visit/README.md) · [Start here](START-HERE.txt)

## Build and limits

| Item | Candidate |
| --- | --- |
| ROM SHA-256 | `6de07564ae20804f8bd833fcb6365c115cd89cf8a468b8da2c53501bc9b44c74` |
| Cartridge | CGB only, MBC5, 1 MiB image, 8 KiB battery RAM |
| Linked code and data | 619,012 bytes. The local R8 toolchain used 617,834. The clearer books added 380 and whole-order receipts added 798. |
| Fixed space left | 20 bytes in fixed ROM, 39 bytes in fixed WRAM |
| Structures | Album 1,600 bytes and Realm 1,008 bytes, unchanged |
| Journal | Version 5, tested bound 3,993 of 4,080 payload bytes. Version 4 migration and interrupted writes exercised. |

The [link comparison](../footprint/README.md) describes the intermediate readout builds. The [final receipts](../orders/receipt.json) include the four additional screens changed by order totals. [R8](../../undertaking-survey/README.md) remains available in its original form. [Platform comparison](../../undertaking-balance/rebuild/README.md) explains why builds should be compared with the same compiler distribution.

The [qualification run](checks/README.md) passed all 38 campaign suites, the offline player and album, and 19 Codex checks. The [seven-visit comparison](visit/browser.json) matched all 46 LCDs on their original frames and confirmed zero writes to the ordinary journal or backup. The separate four-ending run matched 134 of 136 LCDs at the same frame. The other two matched an adjacent frame and a mine animation offset. The [orders replay](../orders/README.md) measured the action latency increase. All seven rebuilt products matched their originals.

**Physical Chromatic qualification remains open.** No cartridge was written or erased for this playtest. The hosted Site and the R8 archive were left unchanged.

## Verify a copy

Run from the repository root. The first three commands need only Python 3.10 or later. They use the checked-in files and do not touch a device, editor profile or personal save.

```sh
p=acceptance/undertaking-pit-books
python3 -B "$p/release/kit.py"
python3 -B "$p/orders/check.py"
python3 -B acceptance/undertaking-balance/book/pack.py --check
```

For a clean source rebuild use the [check instructions](checks/README.md). To regenerate the portable files from a verified build, run `python3 -B acceptance/undertaking-pit-books/release/kit.py --assemble "$(mktemp -d)"`. The ZIP changes only the account book's relative link to the saved player. The two players, cartridge and signed files are byte-identical to their checked-in sources. The [unpacked book test](../../undertaking-balance/book/README.md) follows the link through to the first visit with networking disabled.
