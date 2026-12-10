# Mine Enrichment inspector snapshots

Fourteen host captures run the production frame loop with the fake GBDK pad and video boundary. Each JSON stores the input intervals, elapsed frame or tick, exact source hashes, menu text, world ledger, and active state-machine instances with counters. A second run reproduced all 14 JSON and five graph files byte for byte. [Snapshot hashes](manifest.json) · [Inspector guide](../../../mine/tools/inspect/README.md)

| Observation | Checkpoints |
| --- | --- |
| Cold start and first shipment | All four cart slots start unassigned. Six units of ore sell for $30 at tick 109 and leave $62 cash. [Camp](camp.json) · [Sale](pilot-sale.json) |
| Menu while freight is running | The panel opens at tick 250 while the lift holds six ore. The fixed window and selected viewport remain in place. [Snapshot](held-panel.json) · [Graph](held-panel.md) |
| Rare ore visible before excavation | Seed 3 shows Cleavable Copper at drill pad (14,24) and four ore per heavy stroke. Seed 58 shows Foxfire at (12,56), grade 3, eight extra stock and two extra cutting ticks. [Copper](cleavable-copper.json) · [Foxfire](foxfire.json) |
| Settlement development and restart | The first paid research after a sale presents Workshop. Two research advances, $150 in shipped revenue, and a second installed boiler present Town. Restarting the same seed clears the revenue and presents Camp. [Workshop](workshop.json) · [Town](town.json) · [Town graph](town.md) · [Restart](restarted-camp.json) |
| Paid drill salvage | The depleted starter shows a $6 quote. Confirming at the same tick credits $6 once while ore revenue stays $240. [Quote](retirement-quote.json) · [Commit](retirement-commit.json) · [Commit graph](retirement-commit.md) |
| Paid turret protection | Three cuts, a lamp and a turret built with pilot proceeds expose the defence at (13,8). The next wave shows acquisition at tick 463, flight at tick 465, impact at tick 466 and the lowered state at tick 467. [Rising](defence-rising.json) · [Flight](defence-in-flight.json) · [Impact](defence-impact.json) · [Impact graph](defence-impact.md) · [Lowered](defence-lowered.json) |

`requested` and `input` in each capture have the seed, target and controller tape needed to repeat it. For example, this command repeats the Cleavable Copper survey.

```sh
python3 mine/tools/inspect/snapshot.py --seed 3 --frame 167 \
  --input 1:DOWN:105 --input 110:RIGHT:29 --input 141:A --input 151:A
```
