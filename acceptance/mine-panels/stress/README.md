# Native stress under freight load

The pad selected seed `0002`, financed construction from ore sales and filled the 24-machine registry across four nominal freight levels. At depth 56 and camera offset 48, the mine had three live threats, a powered turret, two loaded carts and a loaded returning lift. The replay opened and cancelled a site panel in that state. It compared each opening frame to the field, verified that the canvas outside each phase stayed identical and restored every field pixel in five LCD frames after B. The cargo, topology and ledger matched their pre-opening state.

| Check | Observed | Limit |
| --- | ---: | ---: |
| Simultaneous-workload tick cadence across 19 intervals | 18 LCD frames at p95 | 24 |
| Visible cursor response across 24 LCD phases | 4 LCD frames maximum | 6 |
| Panel response and complete reveal | 3 and 11 LCD frames | 6 and 12 |
| Cancel and restore the full field | 5 LCD frames | 6 |
| Peak hardware OAM | 15 per frame, 10 per scanline | 40 per frame, 10 per scanline |
| Fixed WRAM margin | 281 bytes | Positive |
| Observed stack margin above fixed-bank boundary | 3,986 bytes | Positive |
| Mode-3 writes | 0 of 2,176 map bytes and 0 of 7,760 pattern bytes | 0 |

VRAM probes sampled the GBDK map writer and both writes in its 1bpp pattern upload loop. The timings and memory observations were recorded in PyBoy. A second complete cold run reproduced all seven generated stress JSON and PNG artifacts byte for byte.

[Stress results](stress-results.json) · [Raw samples and pad timeline](stress-raw.json) · [Loaded field](bottom-full-workload.png) · [Open panel](bottom-full-workload-panel.png) · [Restored field](bottom-full-workload-restored.png)
