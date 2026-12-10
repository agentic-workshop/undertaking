# Native capacity stress

The seed `0002` replay used public pad orders and consignment revenue to install 24 machines. At tick 1,895 and offset 48, three threats were live, the deep turret was powered, two carts held eight ore, and the returning lift held six ore. In that condition the replay opened and cancelled the panel, preserved cargo and accounts, and restored the exact field pixels. [Loaded field](bottom-full-workload.png) · [Open panel](bottom-full-workload-panel.png) · [Restored field](bottom-full-workload-restored.png)

| Check | Observed | Limit |
| --- | ---: | ---: |
| Steady tick cadence across 50 simultaneous-workload intervals | 18 LCD frames at p95 | 24 |
| Visible cursor response across 24 loaded input phases | 5 LCD frames maximum | 6 |
| Panel first response and complete reveal | 3 and 12 LCD frames | 6 and 12 |
| Cancel and restore the full field | 6 LCD frames | 6 |
| Peak OAM | 15 per frame, 10 per scanline | 40 per frame, 10 per scanline |
| Fixed WRAM margin | 288 bytes | Positive |
| Observed stack margin above fixed-bank boundary | 3,979 bytes | Positive |
| Mode-3 VRAM writes | 0 of 2,324 map and 0 of 7,056 panel-pattern writes | 0 |

The stress runner used PyBoy’s execution probes only in the bounded measurement sections. The save-state input trials used an unpatched cartridge. The raw record includes the paid pad timeline, sampled frames and input sweeps. A second complete stress run reproduced all seven artifacts byte for byte. [Stress results](stress-results.json) · [Raw observations](stress-raw.json) · [Matching cartridge identity](../integration/rom-identity.json)
