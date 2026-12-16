# ONO-318 mandate boundary tests

Run from the repository root with a C99 compiler and Node.

```sh
sh acceptance/undertaking-stewards/planner/check.sh
```

The fixture links the production campaign and mine code using the [trial runner’s compiler setup](../trials/model.sh). It constructs the initial conditions at the relevant boundaries, then calls production orders and shifts for all operation, spending, staffing and journal validation. The longer [paired model runs](../trials/MODEL-RESULTS.md) cover ordinary progression through three deeds and three mine banks. All six boundary groups passed on the production C model during Build 002 qualification.

| Test | Boundary checked |
| --- | --- |
| Lifetime ceiling and House reserve | With $1 too little left in the mandate, the boiler repair pauses. With $1 too little House cash, it also pauses. At the exact quote and reserve it repairs the boiler, leaves $12, exhausts the mandate and cannot repair the next fault. |
| Payroll | Matched shifts charge the same mine wages and sell the same ore. Construction debits the House separately. A mine with one dollar less than payroll records arrears even when the House has cash. |
| Staffing and occupied ground | A fully occupied roster remains on its productive station. An existing vacant drill can take a spare hand for $0. An occupied site keeps its turret and the mandate does not charge a replacement. |
| Cold fuel at an inactive mine | A standing Fuel order hews four coal from a staffed rig and credits the archived bunker. The order spends $0 on that shift, retains the crew and bid, and leaves the active mine state unchanged. |
| Authority | Opening the live field pauses the order. Withdrawal preserves prior paid work. Assigning a replacement and returning the original steward does not revive the mandate. |
| Journal tags | The production validator rejects invalid mode, work and result tags, overspending, exhaustion below the cap and a historical officer on a live order. It accepts an original one-project tag and exact exhaustion. |
