# Work orders on disturbed claims

House of Hours v7, ONO-223. The [host trial](trials.c) checks the production campaign clock, construction and freight rules, and delayed post. The [recorded action trail](host.txt) includes the valid coordinate, native job number, cost and remaining mandate for each paid shift.

## Production model

Run from the repository root with a C compiler and Node.js.

```sh
sh acceptance/undertaking-hours/survey_trials/check.sh
```

The comparison uses deed `51A7`. The disturbed fixture sinks the shaft, excavates a neighboring gallery through the native placement system, and depletes the former target. Protection also faces a high-pressure state. The original 64-deed comparison, the Drainage I aquifer opening, and the two concurrent distant claims remain in the [mandate trials](../mandates/README.md).

| Plan | Seeded claim | Disturbed claim |
| --- | --- | --- |
| Thrift | Drill at (12, 8), $23 over five shifts | Drill at (12, 10), $21 over four shifts |
| Yield | Drill at (12, 8), $23 over five shifts | Drill at (12, 10), $21 over four shifts |
| Protection | Drill at (12, 8), $23 over five shifts | Staffed watch at (8, 8), $16 in one shift |
| Fuel | Coal rig at (8, 12), $31 over six shifts | Coal rig at (8, 12), $23 over five shifts |

- A depleted drill retained its hand while freight remained. After 34 field ticks, its buffer and active haulage cleared. The hand moved to the replacement rig without adding payroll.
- A cold, staffed mine completed the coal route with an empty bunker. Its crew hand-won four sacks at no House charge. The next shift consumed coal and both drills extracted.
- The wage clock created $3 in arrears. Both stops, below the pit reserve and in arrears, blocked construction. The owner cleared the bill, made two deposits and reopened the pit. The plan authorised a $10 boiler repair before further excavation.
- Standard placement filled all 24 machine slots. The refusal left the simulation and House expenses unchanged. At high pressure an intact staffed tower lifted the danger stop. The same intact tower with no assigned hand did not.
- Seat 12 carried Mme. Arno's rank and experience to another claim. Her original mandate stayed closed when she returned. After a separate signature, a prolonged remote fault killed her. Funding and lift service were restored while her death was in the post, yet no mandate work occurred. Delivery retired the authority, and a new recruit filled seat 12 while the work order retained Mme. Arno's name.
- At the Deep Pit, the selected pocket at (14, 56) contained Foxfire. The solver refused it without Extraction and priced it beyond the Thrift cap. Yield authorised nine legal jobs totalling $88, staffed the heavy drill and extracted from the previously dry claim.

The host stages the dry seam, capital, research, sustained incident risk and advanced shaft where needed. Orders, payments, work, freight and casualty delivery run through the game code.

## Native controller replay

The [controller script](replay.py) passed in 2,380 emulated LCD frames on ROM SHA-256 `eef7ce4a69220aec3b9f56cc071dd44d97395caa0c4bdd82c066a3b0ffdbe832`. It used the pad to retain and appoint Inez Shaw, hire a crew hand, sign Thrift, observe $5 of work, and revoke the order. The next shift left its spending and total House expenses unchanged.

```sh
python3 acceptance/undertaking-hours/survey_trials/replay.py /tmp/hours-survey-replay
```

[Replay data](lcd/results.json) · [Signed survey](lcd/thrift-signature-quote.png) · [Work under way](lcd/work-under-way.png) · [Revocation receipt](lcd/revocation-receipt.png)

The distant and deep scenarios are host-model evidence. This run used no browser or physical handheld.
