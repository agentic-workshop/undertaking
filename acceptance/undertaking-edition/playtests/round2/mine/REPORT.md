# Undertaking mine playtest

The route exercised a standard drill, a heavy drill purchase, crew posting, coal pricing and a second mine. This was a blind, simulated newcomer pass through the title screen's Build 001, using Game Boy buttons and the visible LCD. Nine Bells started from `four-ore-sold.sav`. The Red Abbey route used a fresh runtime with `a-second-mine.sav` so its prices and staffing were checked separately.

## Route and outcomes

| Step | Expected control or outcome | Observed result |
| --- | --- | --- |
| Find a drill at Nine Bells | Open **Enter live mine**, use the D-pad to navigate underground, and use A on a machine. | The D-pad moved a tile cursor. A identified adjacent air, rock, rail and shaft tiles before identifying drills at (7, 8) and (12, 8). The live-map HUD showed numbers and occasional notices. The map itself gave no persistent movement or inspect prompt. Select opened Core and Start opened Journal. A on Journal's first row selected the in-game save on the scratch cartridge. [Map](lcd/01-nine-bells-map.png) · [Drill actions](lcd/02-drill-context.png) |
| Check whether it works | Open an inspection that identifies the selected machine and its current activity. | **Inspect cutting** showed (12, 8), 12/12 condition, Staffed, Ironstone and Cutting. The same inspection on the upgraded drill later showed **Waiting for haulage** while it remained staffed. [Cutting](lcd/03-drill-cutting.png) · [Waiting](lcd/11-heavy-waiting.png) |
| Review and cancel the upgrade | Reveal the full amount and cancel before either charge. | **Heavy drill $14** appeared after scrolling past **Study extraction**. A opened Extraction, where **Fit + rank $38** broke out into a $24 House rank and $14 pit fit. The default row opened rank details. **Review purchase** showed the $24 charge. B through the review returned to the heavy-drill offer with House still $31. [Total](lcd/05-total-upgrade.png) · [Review](lcd/06-rank-review.png) · [Returned offer](lcd/07-cancelled-review.png) |
| Buy and verify | Sign a purchase and confirm the machine changes. | The rank receipt showed $24 paid and House $7. Closing it returned to Extraction. Returning to the map context and pressing A again opened a pit warning for a $2 shortfall after the fit expense. B canceled the fit review. Reopening and choosing **Spend anyway** completed the fit. Inspect then showed **Heavy drill**, 18/18 condition and Cutting. [Rank receipt](lcd/08-rank-receipt.png) · [Pit warning](lcd/09-pit-warning.png) · [Heavy drill](lcd/10-heavy-cutting.png) |
| Find the fuel price | Drill **Mine coal orders** should show this holding's rate and a quote. | Nine Bells showed $2 per sack. **Buy coal x4** quoted $8 from the House and showed insufficient cash at $7. The order was canceled. B returned to the originating drill action. [Quote](lcd/12-nine-bells-coal.png) |
| Hire and post a hand | Use the contextual crew screen to hire, then assign to the target machine when vacant. | **Relieve this post** opened Crew with the machine already posted. **Hire an idle hand** cost $3, and the receipt showed three retained and two assigned. In **Stations**, signed **Unstaff Heavy drill 12,8**, then **Staff Heavy drill 12,8** for $0. Assigned count went 2 → 1 → 2. The heavy drill then offered **Unstaff** again. Selecting **Condition** in Crew opened a generic health note with a creature example. The Stations footer still identified Drill 7,8 when Heavy drill 12,8 was highlighted. [Health note](lcd/04-health-field-notes.png) · [Hire](lcd/13-hire-receipt.png) · [Post review](lcd/14-heavy-posting-review.png) · [Staffed](lcd/15-heavy-staffed.png) |
| Check Red Abbey | Visit and open a separate mine, then repeat drill inspection and pricing checks. | From Select → **Holdings**, chose Red Abbey, reviewed the journey and set out. At the $53 lease review, $51 cash triggered **Find work**. Worked a paid gang shift, returned with $83 and signed the lease. Red Abbey's starter drill at (7, 8) showed Staffed and Cutting. Rank and fit still totaled $38. Red Abbey's coal was $3 per sack from both the mine sheet and the drill context. [Lease](lcd/16-red-abbey-lease.png) · [Drill](lcd/17-red-abbey-cutting.png) · [Coal](lcd/18-red-abbey-coal.png) |

## Recommendations

- Put a compact control hint on entry to the live mine. When the cursor is on a drill, show its name and current activity before opening the action list.
- Show the $38 combined cost and two funding sources on the locked heavy-drill offer. After the rank receipt, return to the selected drill's fit review or provide a direct action to reopen it.
- Make the selected station's identity, staffing and condition follow the highlight in the Stations footer. Use the same machine-specific condition details from the Crew row.
- Put the house funding source and current rate beside the bunker buy options so the quote and the pit's operating balance are easier to reconcile.

## Replay

Run from the workspace with Python, PyBoy and Pillow. Supply the tested ROM as `/absolute/path/undertaking.gbc` and choose an output directory.

```sh
python -B acceptance/undertaking-edition/playtests/round2/mine/replay.py \
  --rom /absolute/path/undertaking.gbc --workspace . --output /tmp/undertaking-mine-replay
```

Tested ROM SHA-256 `5f47102372f434cef137ad89f17bbe90999c9275e16c61726f6369621095d0fb`. The replay uses scratch copies of the ROM and checkpoints. All 18 captured PNGs are native 160 × 144 frames compared byte for byte against the blind run.
