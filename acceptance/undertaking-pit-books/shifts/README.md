# ONO-150 Ore and cargo through one and three shifts

The archived Surveyor's R8 and the clarified Pit Books candidate matched at 27 account checkpoints. On deed `51A7`, the old Nine Bells summary showed `Ichor 46` beside the pit till. A shift reduced that reading to `Ichor 43` while the warehouse received its first sample. The candidate shows `Ore at drills 43  Ichor held 1` on one line. [R8 after one shift](r8/one-mine.png) · [Candidate after one shift](candidate/one-mine.png)

| Action or observation | Shift | Last signed report | Live ore | Signed ore | Ichor held | House |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Resume at Nine Bells | 0 | 0 | 46 | 46 | 0 | $0 |
| Run one shift | 1 | 1 | 43 | 43 | 1 | $36 |
| Choose Visit in person from the statement | 1 | 1 | 43 | 43 | 1 | $36 |
| Run three more shifts | 4 | 4 | 34 | 34 | 4 | $60 |
| Inspect Nine Bells remotely from Saint Orra | 5 | 4 | 31 | 34 | 4 | $60 |
| Receive the shift 5 statement, one sample and $8 | 6 | 5 | 28 | 31 | 5 | $68 |
| New mail still one shift away | 7 | 5 | 28 | 31 | 5 | $68 |
| Receive the shift 6 statement, one sample and $8 | 8 | 6 | 28 | 28 | 6 | $76 |
| Return to Nine Bells and see the current statement | 10 | 10 | 28 | 28 | 6 | $76 |
| Sell the last ore and retain the final sample | 23 | 23 | 0 | 0 | 16 | $139 |
| Next shift declares the seam dry | 24 | 24 | 0 | 0 | 16 | $139 |
| Run three shifts with the exhausted rig | 27 | 27 | 0 | 0 | 16 | $139 |

- At the pit, one shift sold 3 ore and delivered one Ichor sample immediately. The three-shift order sold 9 ore and delivered three samples. Its statement reports the most recent shift, which sold 3 ore. The first shift remitted $36 from production and existing pit cash, leaving the drill crew's $28 reserve. The next three raised House cash by $24. [Same-pit visit](candidate/same-pit-visit.png) · [Three-shift orders](candidate/three-orders.png) · [Signed statement](candidate/three-statement.png) · [Warehouse](candidate/three-warehouse.png)
- From Saint Orra, the shift 5 dispatch waited one shift with a sample and $8 in transit. The remote statement still showed shift 4 and 34 ore. Delivery updated the signed ore to 31 and Warehouse now to 5 while actual ore had fallen to 28. `Brought` records the delivery on the signed statement. [Pending statement](candidate/mail-unsent-to-warehouse.png) · [Delivered statement](candidate/mail-delivered-statement.png) · [Delivered stock](candidate/mail-delivered-warehouse.png)
- The player restored service after the recorded breach and worked the original seam dry. The last unit added the 16th Ichor sample. Three subsequent shifts left the warehouse and House cash unchanged. After leasing Red Abbey, one shift reduced its reserve from 67 to 64 and raised Cinder held from 0 to 1, alongside the existing 16 Ichor. [Last shipment](candidate/last-sample-statement.png) · [Dry mine](candidate/dry-mine.png) · [Dry statement](candidate/dry-three-statement.png) · [Red Abbey](candidate/red-abbey-one-mine.png) · [Both goods in the warehouse](candidate/red-abbey-warehouse.png)

## Reproduce or resume

From the repository root, run the following with PyBoy 2.9.0 and a native campaign build. The replay requires the matching `.noi` beside each ROM and verifies the archived R8 ROM and symbol digests. `--candidate` selects an alternate built candidate. `--out` keeps new output separate from the recorded evidence.

```sh
python acceptance/undertaking-pit-books/shifts/replay.py \
  --out /private/tmp/ono-150-replay
```

The [receipt](receipt.json) contains both ROM and symbol digests, controller inputs and frame positions, screen text, account readings, and original 160×144 screenshot hashes. The two runs used the same inputs and produced identical balances, ore, dates, cargo, and signed save bytes. Financial and ore readings use read-only observation of the cartridge with its matching symbol file. All game changes came from controller inputs in headless emulation. The exhausted-rig check used natural depletion. Physical cartridge behavior is outside this replay.

The [shift 0 journal](nine-bells-shift-0.sav) is an 8 KiB version 5 battery save, signed through the cartridge menu after choosing the Growth Note and restoring the lift. Both exact ROMs cold-loaded it at Nine Bells. Import it into an isolated player session and resume the House at shift 0 to repeat the one- and three-shift comparison. [Signed save screen](candidate/journal.png) · [Cold resume](candidate/restored.png)
