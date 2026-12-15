# ONO-211 Register, service and survival audit

Edition under test is the native *Undertaking, the House of Hours* campaign with `MINE_HOURS` enabled. The audit runs the current production campaign, field simulation, journal, Codex and album controller on the host. It substitutes display and pad hardware. The fixture funds a working deed, sets the opening shift and uses the production PRNG to find starting states for exact draws. Incidents, mail, officer orders, travel, repairs, payroll and journal checks run through production handlers.

Run from the project root. The script generates the case text and font metrics in a scratch directory. The passing output is in [host.txt](host.txt).

```sh
sh acceptance/undertaking-hours/audit/check.sh
```

## Forecast from the register

Each row exhausts all 64 possible cause tickets. The player enters Risk from the holding sheet, reads the four published figures and returns to the same highlighted choice. The observed cause totals match the numbers on the page. The check also opens the Hazards article and returns to the source line.

| Holding and cover | Darkness | Wilds | Politics | Crime | Quiet |
| --- | ---: | ---: | ---: | ---: | ---: |
| Founding pit, vacant | 9 | 8 | 4 | 8 | 35 |
| Founding pit, Shaw posted | 1 | 4 | 0 | 4 | 55 |
| Founding pit, Shaw and patrol | 0 | 0 | 0 | 0 | 64 |
| Founding pit, Shaw recalled | 9 | 8 | 4 | 8 | 35 |
| Founding pit, lamp rail and lock boxes | 0 | 8 | 7 | 0 | 49 |
| Glassworks, leased | 0 | 0 | 16 | 11 | 37 |

A countdown shift uses no patrol and consumes no incident draw. A quiet check uses one of the two purchased patrols. The lamp rail and lock boxes reduce the total chance of an incident from 29 to 15 in 64. In the fitted fixture, Politics alone expands by three tickets.

## Repair, mail and survival

- On deed `51A7`, a severity-five Darkness incident cost $13 when the pit held $19. The identical draw with $18 caused a stoppage, disabled the lift and left the till untouched. The comparison isolates the $6 reserve with the same trained steward. In the matched $19 case before Crisis Command, authority four was too low for the severity-five incident.
- The paid repair earned Shaw her repair credit in shift 11 while an older statement was in transit. The merged statement sealed under her successor in shift 12 and arrived in shift 14. Shaw retained the only repair victory and the successor received normal service experience.
- On deed `0001`, a severe fault was sealed at shift 11 and the first warning arrived in shift 14. The two-shift trip arrived immediately after the fifth unresolved shift had killed Shaw. Both report tabs offered a recall when the warning arrived. Signing it before taking the same trip saved Shaw. The $13 local repair restored the lift, wages and ore sales.
- The unreported death removed live authority while the filed estimate and last delivered cause remained visible. A journal write and restore preserved the outstanding letter, draft death and filed cause. The successor was appointed before the death dispatch could be sealed. The death dispatch identified Shaw and the accompanying statement listed the surviving successor.
- At a two-boiler pit, the first raid disabled the starter. Production resumed on the spare. A second raid disabled the working spare and stopped production.
- Crisis Command stayed with Shaw when she transferred to Glassworks. The lamp rail and lock boxes stayed with the founding pit. A journal round trip recovered the appointment, training, works, fitting and exact forecast after subsequent changes to the live book.

The [sheet qualification](../sheets/README.md) contains the pad-only emulator replay and native LCD captures for the broader register. This audit exercises the signed recall and article navigation through the host controller. Its observations apply to the host campaign and simulated pad. Browser and physical Chromatic evidence are separate.
