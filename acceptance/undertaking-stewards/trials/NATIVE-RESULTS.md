# Build 002 steward trials

A standing order can reopen a dry mine and repair a failed boiler or lift without a new signature. It still depends on usable plant, coal, payroll and a route the steward is allowed to build. It ends at its lifetime limit. A one-project order ends after finishing the work it surveyed.

At Nine Bells, all three trials began at Shift 2 with $27 in the House and eight ore already sold. Each trial used the same $4-per-sack standing coal bid. Each used **Run one shift** 60 times without personal wages.

| Work order | New ore sold | Gross ore sales | Mine wages paid | House cash at Shift 62 | Work spending |
| --- | ---: | ---: | ---: | ---: | ---: |
| No work order | 55 | $275 | $87 | $65 | $0 |
| Project Yield | 122 | $610 | $117 | $295 | $23 |
| Standing Yield | 160 | $800 | $174 | $306 | $54 |

The standing steward added a connected, staffed third drill at column 13, depth 8. The project mine went dry at Shift 41. Standing Yield cleared the same dry fault and resumed sales at Shift 43, then repaired a lift fault the next shift after it occurred. Four-hand trials demonstrated the opposite outcome. Their bigger payroll and exhausted coal reserve left both signed orders stalled on three machines, with $4 in wage arrears. Without a standing bid, both signed Yield orders sold 14 new ore before ceasing production. Repeating **Work a gang** instead earned the owner another $180 and left the same production and strike outcome.

Red Abbey produced 70, 128 and 211 new ore under the same three bid-funded setups. At Orphan Hill, Standing / Safer mining installed a turret and repaired both the boiler and the lift. It sold 84 new ore before the starter face ran dry. The project and no-order mines each sold 38 and stopped at the raid. On the two additional deeds, the standing steward repaired damage and opened a replacement face after a dry fault.

The away check changed both the owner’s location and the active mine to Orphan Hill. While Red Abbey was in its inactive mine bank, its standing steward installed a connected eastern drill, later added two connected western drills, and repaired the lift. The archived mine sold 195 new ore during the 55 shifts and spent $92 of its $100 limit. Returning through the normal travel route preserved the working installations and crew posts.

A cold Red Abbey shows what the separate Fuel priority does. Both orders spent $31 to sink, open and staff the same deep coal face. The completed project left the boiler cold and made no further sale. The standing order cut coal by hand, restarted the boiler and sold 22 new ore before wages fell into arrears.

The battery-save replay reopened the same signed instruction with $23 spent and the same crew and mine. On withdrawal at Shift 12, the drill stayed in place and the order stopped adding work. Recalling the steward at that shift also stopped the order and the mine displayed **Appointment ended**.

The extended Nine Bells replay reached **Lifetime limit used** at Shift 83 after the $100th dollar went to a lift repair. The mine had sold 199 ore at that point. Through Shift 132, no further construction changed the layout and total work spending stayed at $100. The existing installations sold another 15 ore before the mine went dry.

## Cartridge identity and evidence

The final cartridge SHA-256 is `07faf1b9efd4c6c9864aa0c93accc648d2909a384999734a2dcd8dee3136249c`. The matching NOI SHA-256 is `b4008e5374e52af37f38002f1ea95af024674689157575e0d1dea347ce5fe9a0`. PyBoy 2.9.0 completed all 30 controller routes, covering 1,630 away shifts, plus the 130-shift extension. Verification checked the ROM and symbol hashes, observed field clocks, order caps, machine positions, staffing, save and reload, and dormant-mine work. All 16 matched Build 001 control and project routes agreed on sales, wages, cash, fault history and construction. The preceding candidate, Ferryman, agreed with the final cartridge at every sampled game state. That comparison covered 1,756 snapshots in the main matrix and 134 in the extended run. The [production-model run](MODEL-RESULTS.md) separately covered 36,450 shifts.

The [checksum index](NATIVE-EVIDENCE.json) identifies each raw controller trace and the production model table. The [replay instructions](README.md) reproduce the traces from the linked ROM. Individual trace files contain the input timings, map cells, plant and roster records, and the resulting LCD captures.
