# Mine Enrichment state-machine replay

The final production trace matched **191,574 records** and **119 of 131 modeled edges**, with zero undefined events. It reached every panel, defence and drill retirement edge. The exhaustive fixture exercised all 131 edges and tested undefined events. The summary gives counts for each fixture and names the 12 edges that production replay did not observe. [Replay summary](summary.json)

The generated model defines 12 runtime machines and 101 transition IDs. Defensive equipment raises, launches, holds a locked target through travel, records impact, then lowers. Its trace includes loss of power before firing and in flight. Rejected retirement preserves gear and cargo. Confirmed retirement credits salvage, retains the site's fixtures and lets downstream freight continue. The renderer's derived settlement graph shares its stage and revenue constants with the production header. The host settlement fixture observes both staged growth and a direct Camp-to-Town update when the requirements were met offscreen. [State graphs](../../../references/mine-enrichment-state-machine.md) · [Model manifest](manifest.json)

`runtime.tsv.gz` records machine, prior state, event, result and transition ID. `table-fixture.tsv.gz` contains the exhaustive lookup trace. `summary.json` identifies the exact inputs and reports the executable traces separately from the table fixture. The manifest SHA-256 is `53b3ab8cb96e418345f2958efdbb7877548a5518bf7e0aee789eb7472f26d2a4`. [Source measurement](../measurement/ONO-032.json)

```sh
make -C mine model model-replay
python3 mine/tools/model/replay.py --check
```
