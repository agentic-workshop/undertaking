# Deed 51A7 from a new House to Warden

This controller fixture starts with empty battery RAM, signs Deed 51A7 with **Tutorial On** and completes **The Warden** at Shift 35 on the released Undertaking cartridge. Each of the five early stages writes its own journal through the game. The next stage boots the cartridge with those exact 8 KiB. The last stage starts from the resulting Red Abbey journal, plays through the ending and demonstrates restoration of the signed Shift 33 summit.

With PyBoy 2.9.0 installed, run from the repository root.

```sh
python3 -B acceptance/undertaking-first-shift/lessons/whole-route/replay.py
```

The runner checks the ROM and linked symbols from [release](../../release/) by SHA-256. It checks each stage's input and output battery hashes, v7 journal slots, 64 native 160 × 144 LCD checkpoints and selected read-only game state. The [controller schedule](controller.json) contains 1,693 presses in emulated frames. Each press is held for four frames. The runner keeps the battery journals in memory. Add `--out /path/to/new-directory` to export the verified LCDs and rehearsal saves. Add `--rom /path/to/undertaking.gbc` to point it at a copy of the same release with its matching `.noi` beside it.

| Stage | Route followed | Latest signed shift |
| --- | --- | ---: |
| First | Sign the Repair note, fit the lift drum, appoint Inez Shaw and hire a spare hand. | 2 |
| Ore | At the paused lift, press B, Right once and Down four times. See **DIG FACE, X 11 DEPTH 8** and **TUNNEL $2** after A. Cut two tunnels, fit one lamp, lay rail and build the east drill for $23. Post the spare hand, draw surplus and buy four sacks of coal. | 4 |
| Town | Read the bakehouse slate. Sign the sale of one Ichor for $7 before buying Haulage I for $18. Buy one Cinder for $13, return to Nine Bells and warm the tally box. | 7 |
| Cart | Buy four sacks, fit the fast cart for $10, sign the standing bid up to $3 a sack and work a gang. Save after previewing the road to Red Abbey. | 9 |
| Abbey | Refill at Nine Bells and work two local jobs before leaving. Sign the $53 Red Abbey lease, run a shift and manually buy four sacks for Nine Bells remotely. Red Abbey has a working drill and a vacant steward post. | 13 |
| Warden | Compare the debt books and **Guarantee the bakehouse** to receive **Aster’s Blue Tally**. Win the Glassworks vote and make Glass, Coil and Seal. Build support in Physic Row and Engine Hall. Repair Engine Hall and recover Glassworks support to reach three live votes. Stand for Lord Provost and bring all three goods to Mount Orra. | 33 |

At the Warden ending, the ledger shows Shift 35, 145 ore sold, 8 goods made, $138 closing cash and 5 resolve. The crisis clock has 25 shifts left. Restore the signed summit journal to return to Shift 33 with 27 shifts left.

The ore route uses the page 20 moves and a 16-frame pause on the selected square before opening its order. It reaches the same field tick and produces the same Shift 4 battery as the earlier exploratory replay. The faster rehearsal without the pause also signs the gallery and reports the same coal, sale and cash values at Shift 4, with the field clock one tick earlier.

The revised town journal and cart journal match their individual replays byte for byte. The carried Abbey journal differs from the earlier practice checkpoint by three bytes in each journal slot and reproduces all 31 Abbey LCDs from that run. In the carried route, Quill shows **A foothold** at the first Glassworks visit. Closing it takes one extra A press and 52 emulated frames. All 111 common named continuation LCDs and the eventual summit journal match the earlier continuation. The fixture follows the ore drill, manual coal delivery and bakehouse guarantee branches. Those choices carry into the Warden run.
