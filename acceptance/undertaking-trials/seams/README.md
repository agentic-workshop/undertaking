# ONO-162 Longer seams

A new pit increases the remaining West starter deposit and the three charted East recovery deposits by half, rounded down and capped at 127. The Home Pit applies the increase after the founding lift repair. Remote pits apply it after their opening survey and construction. On deed `51A7`, the lift accident leaves 46 West ore in the seam and two units in freight. The trial increases those 46 units to 69, for 71 units in all.

The first sale at each pit uses the native rate. After a truck or desk crew posts that sale, a standard crew takes two ore per shift instead of three, and a heavy crew takes three instead of five. Field timing increases by half after the first sale, including the Foxfire interval. A pit that first sells through the desk enters personal command at the mature rate. The existing sales meter sets the pace on pit swaps and journal restores.

## Host replay

Run from `mine`.

```sh
make --no-print-directory -f Makefile -f ../acceptance/undertaking-trials/seams/seams.mk campaign-seams
```

The matched replay compares the accident, funded lift repair and first truck across the seven reference deeds `51A7`, `EC1C`, `FD10`, `0045`, `66D5`, `0000` and `FFFF`. It checks the complete simulator and lender state and the RNG state. It exercises field service interruptions, an abstract belt fault followed by paid repair, and ordinary and heavy rigs in both production modes. The three-pit case checks material and cash balances across shipments and verifies nine archive swaps. Legacy fixtures use the packed v4 and v5 journal layouts with matching checksums, then import all three claims and apply the requested pace. A separate fixture checks the ore sentinel and leaves empty and structural cells intact.

On deed `51A7`, a field policy that services the lift and machinery at one-third health delivers all 48 West ore by tick 499 in the control and all 71 West ore by tick 985 in the trial.
