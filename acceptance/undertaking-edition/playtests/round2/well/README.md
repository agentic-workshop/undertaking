# Saint’s Well newcomer controller playtest

**Outcome.** Reached Saint’s Well from the full Saint Orra city map, opened **The Six Coats**, followed its leads to Dove Relay and Iron Depot, and registered two evidence steps. The case advanced to **Hear the six widows** at Ash Chapel.

The playtest used the perspective of a 15-year-old strategy player new to Undertaking. It began at Shift 7 using `back-from-town.sav` and the Build 001 ROM with SHA-256 beginning `5f47102372f434ce`. All gameplay observations came from the native 160×144 LCD and controller input in headless PyBoy. The player-visible **Menu controls** card supplied Select as the Core shortcut. No external material, source, or internal emulator state informed the route.

## Route and actual results

The numbered stages match [replay.py](replay.py). Linked screens are raw LCD frames.

| Stages | Control and expected outcome | Observed result |
| --- | --- | --- |
| 000–016 | Resume the House. Use Select to open Core, then **Go → City**. Move to the Well and expect the city to identify the square. | Resume opened Nine Bells. The city centered its cursor on Exchange. After looking at the adjacent blocks and returning to Exchange, one Up selected **E7 Saint’s Well**, labeled **Old God Investigations**. The city is browsable remotely. [City map](lcd/016-saints-well-city-map.png) |
| 017–022 | A on the Well should show what can be done from the current location. Open Casebook and read a report for a destination. | The Well said **Away from Saint Orra** and offered a journey, the Casebook, and heirlooms. The Bell tab contained **The Six Coats**. The file supplied **Take Corda’s crossing** at **Dove Relay** for **$2** and offered a direct route. [Remote Well](lcd/017-remote-well-actions.png) · [Rumour](lcd/020-six-coats-rumour-and-lead.png) · [Remote review](lcd/022-remote-testimony-review.png) |
| 023–027 | Choose **Route to Dove Relay**, review the journey, and press A on **Set out**. Reopen the lead and expect an action available at its destination. | The free two-hex journey advanced Shift 7 to 8 and reopened the file with **Read the case** selected. The route row disappeared. Moving to **Take Corda’s crossing** exposed **Ready to sign**. The regional map and Dove Relay actions independently showed **Here**. [File on arrival](lcd/024-dove-arrival-file-resume.png) · [Local review](lcd/025-local-testimony-review.png) |
| 028–034 | Browse Core → City from Dove Relay, choose the Well’s Saint Orra journey, and press B on the preview. Expect to stay at Dove Relay and return to the launching menu. | B restored the **Away from Saint Orra** Well actions. House remained $39 at Shift 8. **Heirloom treasury → Open the Casebook** also reached the file, with the local Dove Relay lead still ready to sign. [Preview](lcd/031-saint-orra-journey-preview.png) · [Cancelled](lcd/032-saint-orra-journey-cancelled.png) |
| 035–036 | A on **Sign** should register Corda’s statement. A on **Return to the file** should expose the next lead. | House Record showed **First testimony**, with House cash $37. The file advanced to **Salt the ticket stubs** at **Iron Depot**. [First testimony](lcd/035-first-testimony-record.png) |
| 037–045 | Review travel, take the Iron Depot route, then try to sign the next lead. Expect the file to surface any required input. | Traveller reached Iron Depot at Shift 10. The local review quoted **$3 and 1 Salt** and showed **Evidence missing from stores**. There was only a return action. The Terms tab repeated the requirement. [Missing Salt](lcd/044-iron-depot-missing-salt.png) |
| 046–055 | Check **Core → Trade → Exchange prices → Salt**. Visit Saint Orra if the seller requires it. Buy one unit. | Remote Salt details showed **For sale 11 / Held 0** and **Review ride to Saint Orra**. The ride arrived at Exchange on Shift 11. Local **Buy lot** let the player buy one Salt for $10 and confirmed **Held 0 → 1**. [Remote Salt](lcd/049-remote-salt-actions.png) · [Local purchase](lcd/055-local-exchange-salt-receipt.png) |
| 056–064 | From the city, enter the Well in person. Open Bell and return to Iron Depot with Salt. Sign and expect evidence to register. | The local Well showed **Choose an investigation** and the Bell, Stag, and Moth options. After arriving at Iron Depot and reopening the lead, the review showed **Ready to sign** and warned that signing would end the shift. House Record showed **Evidence taken** at Shift 13. The file advanced to Ash Chapel. [Local Well](lcd/057-local-well-investigations.png) · [Ticket stubs](lcd/063-ticket-stubs-evidence-record.png) · [Next lead](lcd/064-ash-chapel-next-lead.png) |
| 069–079 | Test B after committing to travel. Try returning toward the previous location through a fresh journey. | From Iron Depot, B during the visible Saint Orra carriage animation did not interrupt transit. Arrival still appeared at Shift 14. Selecting Dove Relay in the regional map and setting out went back west. B immediately after dispatch still ended at Dove Relay at Shift 15. The route offered cancel before departure and a fresh return trip after departure. No control labeled **Turn back** appeared. [Carriage](lcd/073-return-carriage.png) · [Arrival after B](lcd/075-saint-orra-after-back-in-transit.png) |
| 087–097 | At the remote Ash Chapel lead, use **Return to the book**, then separately test the rail plot preview and its cancel. | B and a settled A on **Return to the book** each restored **Hear the six widows** as the selected lead. A on **Plot rail line from here** after the highlight settled opened a map headed **From Ash Chapel**. B canceled plotting to the Ash Chapel regional tile. [Restored lead](lcd/092-return-to-casebook.png) |

## Findings

1. **Make the destination explicit on the first frame back in the case.** Setting out from a case jumps back to the file after travel. The route vanishes and focus moves to **Read the case**. The shift and cash can change, but the file gives no direct arrival confirmation. Show **Arrived at Dove Relay** and focus **Take Corda’s crossing**. Repeat the pattern for Iron Depot. [Dove Relay file on arrival](lcd/024-dove-arrival-file-resume.png)
2. **Point the Salt requirement at the Exchange.** The missing-material message can be read as missing evidence. **Needs 1 Salt from house stores** would tell the player what is missing. Offer a link to the remote Salt listing or a short **Sold at Saint Orra Exchange** hint. The regional route and live shop prices can still determine the decision. [Missing Salt](lcd/044-iron-depot-missing-salt.png) · [Salt listing](lcd/049-remote-salt-actions.png)
3. **Make available actions look available.** Lock-like marks appeared alongside remote **Casebook** and multiple playable case rows. A opened them. Use a book or inspect icon for a read action so a new player can distinguish it from something that requires travel. [Remote Well](lcd/017-remote-well-actions.png)
4. **Make the journey commitment clear.** B canceled a preview. A committed travel and B in the carriage did not reverse it. Keeping **A Depart / B Cancel** on the preview and marking the carriage as underway would make the limit visible. [Preview](lcd/031-saint-orra-journey-preview.png) · [Carriage](lcd/073-return-carriage.png)

Corda’s empty-coat story provides a concrete reason to leave the city. Buying Salt for the ticket stubs then gives the House economy a purpose inside the case, with a real choice about when to spend a trip. The next Ash Chapel lead keeps the trail moving. The biggest interruptions were recognizing that travel had already completed and finding the seller on a second trip. The city requires players to find Select before they can discover the Well, so the in-game controls card mattered on this start.

## Replay

Run from the workspace with Python, PyBoy and Pillow installed. This replay was verified with PyBoy 2.9.0 and Pillow 13.0.0. Pass the exact ROM used for the run. The script checks the cartridge and checkpoint hashes, copies both to temporary files inside the output directory, and verifies the 18 captured frames pixel for pixel.

```sh
python3 -B acceptance/undertaking-edition/playtests/round2/well/replay.py \
  --rom /path/to/undertaking.gbc \
  --output /tmp/undertaking-well-replay
```

The 98-stage replay matched all 18 native LCD captures.
