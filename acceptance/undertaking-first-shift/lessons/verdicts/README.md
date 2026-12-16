# The widow’s claim and the Warden

On deed **51A7**, either verdict can reach the Warden. **Demand wages in coin** earns the Pit Union’s backing, which can save you a shift at the Council.

## Choose a verdict

Load **The widow’s claim** at Red Abbey. Travel to Saint Orra and go to **Deed → Casebook & relics → Petitions → Bread on the Tally**. Sign **Compare the debt books** for $3. It uses the last quarter of Shift 14. You can read both offers on Shift 15 with $66 in the House. Press **B** to leave an offer. Reopen the one you want and choose **Sign**.

| Offer | Price and time | Pit Union | Eberl at Glassworks | House cash after signing |
| --- | --- | --- | --- | --- |
| [Demand wages in coin](lcd/01-offer-coin.png) | $5 and one quarter | 58 to 65, Allied | 50 to 46, Wary | $61 |
| [Guarantee the bakehouse](lcd/02-offer-bakehouse.png) | $3 and one quarter | 58 to 55, Open | 50 to 56, Open | $63 |

With coin, the widow buys bread in her own name. With the guarantee, the baker returns her boots and can change the price again next week. Both verdicts give **Aster’s Blue Tally**. Keep it until you can use it on a city loan at Saint Orra. The original lift note at Nine Bells is separate. Both routes show it paid at Shift 16, with $76 taken and $0 due.

## Take the coin verdict through the Council

Follow the same route through making Glass, Tonic, Coil and Seal. At Glassworks the lease costs $32. The first two canvasses cost $12 and $14. Both verdicts earn the first vote at Shift 22. The coin House has $197 and the bakehouse House has $199. They finish the tribute supplies on Shift 27 with $104 and $106 respectively.

After two canvasses at Physic Row and two at Engine Hall, open **Council → Compare ward support** at Shift 31. The [coin register](lcd/13-coin-shift-31-register.png) shows Glassworks and Physic Row both at 3/5 and holding their votes. Engine Hall is 3/5 with a **Raid**. The [bakehouse register](lcd/14-bakehouse-shift-31-register.png) shows the same Raid and a lost Glassworks vote at 2/5. The **Guard** tab reads 4 on the coin route and 3 on the bakehouse route. The allied Pit Union adds one point of vote guard. At this count the filed ward tills match in both runs at $38, $22, $19 and $0. The coin House has $135 and the bakehouse House has $137.

At Engine Hall, open **Service & patrols → Review repair bill** and sign for $9 and one quarter. Recheck the Council. If you now have three live votes, skip the extra Glassworks canvass and **Stand for Lord Provost** on Shift 31. If your Glassworks sheet reads **Needs 3**, canvass to restore its vote before standing. The tested bakehouse route pays $14 and takes one shift to regain that vote. The coin route still wins if you do that extra canvass, which costs $16 at 3/5 support.

## Take the Warden path

After paying the $18 bond on the shorter coin route, take the one-shift road to Mount Orra. Save at the summit on Shift 32. The House has $118 and the crisis clock shows 27. Choose **Seal the mountain**. Give one Glass, one Coil and one Seal, in that order.

The [earned summit checkpoint](checkpoints/coin-mount-orra-shift-32.sav) is ready to resume before these trials. Make a copy before playing. The shorter coin route ends at Shift 34 with Resolve 5, 25 shifts on the clock and $141 closing cash. With the extra canvass, the coin route ends at Shift 35 with $134 and the bakehouse route ends at Shift 35 with $138. Both have the same Resolve and time left. To replay the trials after the ending, choose **Another undertaking → Return to saved shift → Restore the House**.

## Verify the playthroughs

With PyBoy 2.9.0 installed, run `python3 -B lessons/verdicts/replay.py` from the root of the First Shift release. The script opens `release/undertaking.gbc` and `lessons/checkpoints/the-widows-claim.sav` relative to its own location. Use `--rom` and `--starter` if you keep those files elsewhere. Run `--route coin-cold-summit` to verify only the finale from the included checkpoint.

`controller.json` contains four schedules. The script replays the bakehouse route, the same orders with the coin verdict, the shorter coin route, and a cold boot from the earned summit journal. It checks the released ROM, input saves, included images, each captured native LCD’s RGB pixels and the resulting journal. The replay uses controller presses and the cartridge’s Save and Resume screens. The summit checkpoint is the in-game signed journal from the shorter route.
