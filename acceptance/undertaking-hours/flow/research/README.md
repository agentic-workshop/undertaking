# From a locked order to its foundation

A locked tactical order now names its study and rank. Selecting the study opens its patent page. A missing prerequisite links directly to the foundation. **B** returns to the source skill, even after the owner has made a purchase. The six branch lists name unmet studies. Each purchase preview explains the effect, price, remaining cash and time.

| Starting from the master of works | What happened on deed 51A7 |
| --- | --- |
| [Inspect Shaw’s orders](orders.png) | She was a Lieutenant who met the service requirement for [Lamp Round](lamp-round.png). The order still needed Ventilation I. |
| [Choose Ventilation I](ventilation-blocked.png) | Drainage I was missing. The owner could [open that study](drainage.png) immediately. Inspection cost nothing. |
| [Buy the two ranks](ventilation-unlocked.png) | Drainage cost $15. Ventilation cost $24. The House spent exactly $39 and two quarters. No second mine purchase was necessary. |
| [Return to Shaw](round-ready.png) | The owner signed Lamp Round. Her next [work order](in-service.png) showed it in service. The quarter completed the shift. A $1 receipt arrived and the [forecast](forecast.png) showed Darkness as unheard of. |
| [Reload the signed book](current-order.png) | Both patents and Shaw’s order survived. The selected skill’s help text led back to the same line. |

The native replay also followed [Armour to Haulage](armour-foundation.png) and checked the [rank V cart speeds](haulage-complete.png). The ordinary cart reaches 150% of baseline. Fitted sections reach 300%. Gunnery now shows its contribution to Wilds guard during patrols. The patent book and [wet plan quotes](../wet/README.md) explain the $1 floor per cut. The crane and Cargo Tally descriptions distinguish the away-shift bonus from field drill speed.

The [focused host controller](check.c) visited 100 study links, all 12 skills and 244 exact returns, measured 644 cards and 7,825 rows and found no layout errors. This fixture supplies rank extremes. The [native career fork](../../household/service.py) booted the actual signed House from `public-office`. Its two entries are `lamplight` and `lamplight-check` in [the controller archive](../../journeys/journals.zip).

```sh
sh acceptance/undertaking-hours/qualification/host/run.sh patents research talents
python3 -B acceptance/undertaking-hours/qualification/native/run.py --out "$OUT" science
```
