# Live freight replay

The independent Codex integration agent `freight_validation` exercised the shipped preview server, GB Studio runner, Binjgb WebAssembly, exact native cartridge, read-only telemetry bridge and freight view. The test drove the original key bindings from cold boot and compared the sale against a direct read of the running cartridge. The [replay receipt](live-replay.json) records the tested asset hashes and observed transitions.

| Simulation tick | Observed custody |
| ---: | --- |
| 18 | The first drill at (7, 8) held 2 Grade 1 ore. |
| 65 | The gallery cart departed with 6 ore. |
| 87 | The ascending lift held all 6 ore. |
| 98 | The lift placed 6 ore into the crane. The crane moved 2 aboard the truck in the same tick. |
| 101 | The crane moved 2 more ore aboard the truck. |
| 104 | The docked truck held all 6 ore. |
| 109 | Departure sold 6 ore at $5 each and added $30 gross to the ledger. Cash reached $62 after $8 in fuel and $4 in wages. |

The ore and cash ledgers balanced at every sampled state. Gross sales and sold quantity stayed at zero until departure. The view highlighted the current holder and handoff, rendered one $30 receipt, and kept it through further simulation. Opening the native Mine Status menu froze the simulation and custody view for 90 animation frames while telemetry continued. Confirming a new shift with seed `61A7` restored $44 cash at tick zero and cleared the completed receipt.

Two cold boots produced byte-identical evidence. Each run observed 1,777 settled samples, including 90 during the menu hold, and zero emulator memory writes. The machine graph highlighted the native truck departure edge and its destination state at simulated panel widths of 400 and 200 CSS pixels.

Run from the program root with Node 22 or later and Python 3.

```sh
node mine/tests/preview/live-replay.mjs
```

The runner reads the existing native build and starts a loopback preview server on a free port. It uses Node shims for the DOM, canvas, audio and animation clock. Browser layout, browser focus, touch input and physical Chromatic behavior require separate evidence.
