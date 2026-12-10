# Independent handoff replay

**Automated acceptance verdict: PASS.** The independent integration agent `handoff_verify` operated the shipped preview controls against the exact native ROM running in Binjgb WebAssembly. The replay checks the linked ROM and symbol hashes, native RAM, renderer sprite attributes, canvas pixels, graph amounts, and overlay positions. [Handoff replay and asset hashes](handoff-replay.json)

| Tick | Selected handoff | Holder markers |
| ---: | --- | --- |
| 18 | Drill starts filling | Drill 2 |
| 65 | Drill to cart | Cart 6 |
| 87 | Cart to lift | Lift 6 |
| 98 | Lift to crane, first transfer in the frame | Crane 6 |
| 98 | Crane to truck, second transfer in the frame | Crane 4, truck 2 |
| 101 | Crane to truck | Crane 2, truck 4 |
| 104 | Final crane batch | Truck 6 |
| 109 | Truck departs and pays for 6 ore | All physical marks cleared, $30 receipt |

Both tick-98 stops used LCD frame 1470 and the same canvas hash. The cartridge was already settled at crane 4 and truck 2 in both views. The first marker and graph show the intermediate transfer from the lift and explicitly identify the shared frame. The second press changed only the displayed custody state. The native clock, emulator execution count, and framebuffer stayed fixed. The replay also checked six to 125 idle animation frames at each stop, including holds beyond the stale-signal threshold. The preview made zero emulator memory writes.

During seek, the cart marker moved through world cells `(8, 8)` to `(10, 8)` and the lift marker followed the shaft from row 8 to row 4. Native pad input scrolled the newly tracked drill above the view, brought it back at the correct screen row, and covered the map with the native Mine Status menu. A withheld animation callback triggered the telemetry timeout. The overlay withdrew its marker until a fresh cartridge sample restored it.

The first sale recorded 6 Grade 1 ore at $5 each, $30 gross, and $62 cash after operating charges. Ore and cash reconciled across all 3,571 settled samples. Resume live retained the receipt and advanced the same emulator. Restart with seed `61A7` cleared old cargo, markers, and receipt at tick zero. The replay confirmed that Resume live cancels an in-progress seek and that Next handoff after a completed load picks up a new observed drill fill at tick 126 of the same shift.

The default live preview replay observed 1,777 settled samples and zero memory writes. It reproduced the same initial shipment, the 90-frame native pause, and the truck departure highlight in wide and compact machine graphs. [Live regression](live-regression.json)

Two cold runs of each replay produced byte-identical JSON on Node 25.9.0. The 14 preview unit checks and two symbol checks passed. The replay uses a Node DOM, audio and animation-clock shim with actual WASM and canvas RGBA data. Browser layout and focus are covered by separate browser evidence.

```sh
node mine/tests/preview/handoff-replay.mjs
node mine/tests/preview/live-replay.mjs
node --test mine/tests/preview/*.test.js
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s mine/tests/preview -p test_symbols.py
```
