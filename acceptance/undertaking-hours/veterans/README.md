# ONO-236 · Veteran dispositions

Tested on the Undertaking, the House of Hours edition with the v7 journal. An officer earns a disposition on the work that reaches 48 XP. An inherited veteran first earns one on completed service. The name and its two effects appear on the officer's Work sheet. Each officer keeps their original specialty and level-2 quirk.

| Work that earns the disposition | Disposition | +1 authority | −1 authority |
| --- | --- | --- | --- |
| Home pit | Pitwise | Mine | Regency |
| Red or Deep pit | Shaft hardened | Mine | Ward |
| Iron Depot | Yard marshal | Rail | Mine |
| Dove Relay | Wire keeper | Rail | Ward |
| Any city ward | Ward broker | Ward | Rail |
| City regency | Chamber hand | Regency | Mine |

Run `sh acceptance/undertaking-hours/veterans/check.sh` from the repository root.

- All ten appointments earned their expected dispositions. Live authority and filed authority showed the gain, drawback and two unaffected workplaces. The model kept the same RNG value on service. Transfers carried the disposition and original specialty to the new post.
- The field fixture credited freight through the field bell. The regency reached 48 XP on a full campaign shift. A stopped pit, an idle pit and travel during a vacancy left progress at 47 XP until ward service resumed it.
- A legacy officer entered with nine credited rescues and 54 XP. Their first productive Relay shift committed the traits. An oversized award stopped at 255 XP.
- A payable incident credited the rescuer before the report was delivered under another officer's signature. A v7 save and restore preserved the veteran. Filed authority remained available through the undelivered death report, then dropped to zero on receipt.
- Retiring a peer preserved the veteran's disposition. Retiring the veteran cleared their seat, preserved their signature and gave the next hire a fresh career.
- The Work sheet showed the name, effects and Regency authority. It stayed within the native row widths. A opened the Quirk article and B restored the exact Work tab, leaf and selected row for each named disposition. Reading preserved the entire Realm.

The host check passed. GBDK compiled the two modified modules into 1,649 bytes of banked code for careers and 7,570 for profiles. The field and legacy fixtures set a freight counter and an inherited rescue tally before exercising their normal production handlers.
