# Deed 51A7 through The Warden

The native replay starts with empty cartridge RAM, signs Deed 51A7 with **Tutorial On**, and keeps the same House through the Warden ending. The first five sittings boot from the 8 KiB journal signed in the previous sitting. The final sitting continues the Red Abbey House through the bakehouse guarantee, the Council election, the three summit trials and restoration of the signed summit.

[Qualified ROM, journals and outcome](qualified.json) records the linked build. Run from the repository root with PyBoy 2.9.0 and the ROM’s linked `.noi` file beside the cartridge.

```sh
python3 -B acceptance/undertaking-shift-clock/playtest/first-shift/replay.py \
  --rom /path/to/undertaking.gbc --out /path/to/new-directory
```

The script opens each ROM from bytes and sends all gameplay through the controller. It observes linked variables to check the game and export journals written by **Save to cartridge**. The fixed input timing in [opening.json](opening.json) covers the founding note, the lift repair and the first freight sale. The rest of the campaign uses page, focus and field checks to steer the route. House words and money values are checked at route milestones. The output includes the exact ROM and symbol SHA-256, original 160 × 144 LCD frames, input schedules with frame numbers, one trace per sitting, and the journals in `checkpoints/`. The `training/` subtree and `manual-frames.json` provide matching paths and provenance for the Field Edition source.

| Signed journal | The House at signing |
| --- | --- |
| Shift 2 | Inez Shaw posted at Nine Bells, two hands and $27. |
| Shift 4 | Two ore drills posted, four ore sold last shift and $31. |
| Shift 7 | Warmed the tally box after the Saint Orra market and the Haulage patent. |
| Shift 9 | Fitted a fast cart and set a standing bid up to $3 per sack. |
| Shift 13 | Leased Red Abbey, ran both mines and sent four sacks to Nine Bells. |
| Shifts 16, 19 and 22 | Guaranteed the bakehouse, returned home, raised city capital and won the Glassworks vote. |
| Shift 27 | Held one Glass, one Coil and one Seal. |
| Shift 32 | Repaired Engine Hall and recovered the third live vote. |
| Shift 33 | Reached Mount Orra with all three goods and 27 shifts left. |

The field replay pauses with Start, moves the reticle to X 11 at depth 8, cuts two tunnels, fits a lamp, lays rail and adds the east drill. Its $23 construction sequence uses the pit till. The rehearsal shows the short-purse fuel quote before drawing $28 and confirming the refill. At Saint Orra the unsigned Ichor and Cinder quotes leave the House accounts alone. Buying one Cinder at the bell leaves $5 at signature and $17 after the $12 delivery.

The canvass checks establish that the first A opens a preview. The House retains its cash, support and time until a fresh A signs. At the workshop, the receipt offers **Make another batch** with the next yield. The replay uses the repeated selection for consecutive Glass, Tonic and Coil batches. The final ledger shows 145 ore sold, 8 goods made, 5 resolve and $138 closing cash at Shift 35. **Return to saved shift** brings back the Shift 33 summit, all three tribute goods and 27 shifts left.

There are three disposable branches for manual illustrations. They reopen a freshly signed journal to show the gallery at 3×, optional first Glassworks visit, and Red Abbey travel and automatic coal delivery. They leave the main campaign journals intact.

## Optional stops

[Save before hiring the second worker](skip-hand/README.md) confirms the exact position at Shift 1 with 3/4 spent. [Dove Relay and the cold boiler](detours/README.md) covers the four additional screens on pages 46 and 64. [Putting in the coal rig](../lessons/coal-install/README.md) covers six more on pages 29–31.

[Paid work and the $24 deposit](paid-work/README.md) checks leaving the draw unsigned, working for cash, hiring, checking a deposit at 3/4, cancelling and trying again. [Two routes home from Vesna Baths](../lessons/baths-return/README.md) reach Nine Bells at Shift 5.
