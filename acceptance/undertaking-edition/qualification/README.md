# Build 001 verification

**Pass for the numbered cartridge and standalone player.** The [signed-off inputs](../release/verification.json) bind 77 suites to ROM `7ff2f4da26597593316c11bb064f44ec0e46ab8bc1adb4a04a95c0a17f90ce8c`. The [checks archive](../release/Undertaking-Build-001-7ff2f4da-checks.zip) contains their reports, the separate build proof, images used in the field guide, and link information. The [play kit check](../release/kit-qa.json) and [PDF check](../release/guide-check.json) were run after packaging.

| Starting journal | States | Transitions | Forms | Faults | Pending |
| --- | ---: | ---: | ---: | ---: | ---: |
| Early | 2,483 | 5,423 | 359 | 0 | 0 |
| Civic | 2,928 | 6,580 | 435 | 0 | 0 |
| Staff | 2,727 | 6,049 | 404 | 0 | 0 |
| Total | 8,138 | 18,052 | 1,198 | 0 | 0 |

The [queue sweeps](../audit/routes/README.md) ran to exhaustion within their defined safe navigation actions. Totals add the three fixtures. The same page can occur in each. A separate set of 966 direct render probes covers civic, growth and court conditions. It checks tab labels, row geometry, focus, scroll and artwork height. A path that requires construction, a payment or an encounter has a separate witness. The sweeps do not claim all possible campaign histories.

| Question | Recorded evidence |
| --- | --- |
| Does Select always give the same destinations? | 25 Core matrices, 123 destination checks and 68 captures. Six routes cover the two phases of the opening, the two primary maps, offices, retainer, remote orders, statements and held B. All 75 timed tab taps arrived at Work. |
| Does A use the selected location? | The targeted replay exercises 143 city cells and 221 region cells in both lenses, including away inspection. Actual journeys land at cells 58 and 84. A model tests 65,536 seeds at three development stages. Four opening deeds run in the emulator. |
| Does a case keep its progress? | The Bell route obtains two pieces of evidence and reaches Ash Chapel. A separate Moth mission earns the Iris Plate. The current lead, inventories, signature costs, local venue, reputation and treasury are checked. All-solved and verdict fixtures exercise alternate states. |
| Do rail quotes agree? | 54,720 Hours comparisons across 48 maps and six Logistics ranks plus 9,120 original comparisons. One native route pays $14 for Logistics I, reduces a $20 line to $19, earns $1 per shift and recovers $6 when deliberately removed. Tests include a reversed line and 58 glossary visits. |
| Does mine navigation preserve the correct asset? | Both lenses cover staffing, relief, fuel, fitting and inspection. The second lease leaves the home crew unchanged. Native text-pixel comparisons confirm the two facts under the selected machine and officer. A payroll risk requires an explicit choice. |
| Can a player trust a return or a save? | Held-B exits, A+B, stale buttons during repaints, unsigned paperwork, damaged newest slots, three prior style values and journal versions 4 through 7 are covered. The browser reopens eight practice journals without overwriting prior storage during import. |
| Does the game fit? | 128 ROM banks, 206 linked objects, 2,008 cross-bank calls checked. The fixed allocation ends at `$CFFA`, leaving **6 bytes** before the banked region. Keep the fixed-data guard in the next build. |
| Do both lenses keep pace? | 35 pacing scenarios. Worst measured field tick 24 frames, worst directional response 6. Peak 34 objects and 10 per scanline. The two camera runs match for 124 ticks. These are emulator measurements. |
| Does the kit match? | 22 paired cross-emulator LCDs and 32 packaged encounter captures matched. The PDF has 26 pages, 70 full LCD images, five clock crops and 145 working internal links. Each picture is checked against the same ROM’s verification run. |

## Reproduce

Use the [source instructions](../release/source.md) first. Run local checks in the full repository with PyBoy, Pillow, Playwright Chromium, Node, the C compiler, FFmpeg and GBDK available. Use a fresh output directory with sufficient space outside the project build. The kit testing script opens the extracted player locally.

```sh
python3 -B acceptance/undertaking-edition/history/audit.py
python3 -B acceptance/undertaking-edition/verify.py --out /path/to/proof --jobs 5 --except-for player practice
python3 -B acceptance/undertaking-edition/verify.py --out /path/to/proof --only player practice --chromium /path/to/chromium
python3 -B acceptance/undertaking-edition/verify.py --out /path/to/proof --collect
```

The clean archive rebuild checked 380 inputs. It reproduced the ROM, symbols, linker report and player exactly. Six incremental tests changed and restored the build number, menu text, creature artwork, dialogue, portrait and machine artwork. All four files matched again after each restoration. [Build proof and compiler warnings](../release/build-proof.json)

**Limitations.** SDCC reports eight optimizer notices and one unreachable-code warning at the rail preview. The plotted build, linked-line removal and refund branches were exercised. The hardware limit of ten objects per scanline was reached in stress tests. This is a local branch build. Web publication, a full physical playthrough and verification of every save combination are outside these checks. A successful USB write is recorded separately from emulator testing.
