# Production-model comparison

The 405 branches completed all 36,450 scheduled shifts across three deeds and three mines. Every branch stayed within the signed cap, maintained its existing roster and coal-bid preference, and kept the owner’s active mine index stable during archived work. The rerun against the final Build 002 production source produced the same TSV bytes as the earlier candidate-model matrix. Its SHA-256 is `00e82393bff1f8cb6a164fc9cc1c4d4b64eba856eeb5cc74771691083d88e68e`.

## Matched tests

The figures compare standing against the corresponding one-project mandate for the same deed, mine, starting funds, crew and coal rule. Each row contains nine deed-and-mine pairs. House and wages are totals across the nine pairs.

| Mode and funding | Pairs with increased sales | Additional units sold | House cash difference | Additional mine wages |
| --- | ---: | ---: | ---: | ---: |
| Yield, two hands, $4 bid, no paid jobs | 6 | 807 | +$2,347 | $750 |
| Yield, two hands, no bid, no paid jobs | 2 | 16 | +$36 | $45 |
| Yield, four hands, $4 bid, no paid jobs | 6 | 847 | +$2,472 | $900 |
| Safer mining, two hands, $4 bid, no paid jobs | 9 | 754 | +$1,834 | $843 |
| Fuel, two hands, $4 bid, no paid jobs | 5 | 283 | +$557 | $444 |

All nine two-hand, no-bid Standing Yield cases ended in wage arrears. The two-hand, bid-funded Standing Yield cases ended without wage arrears. All had stopped by the end of the model horizon, chiefly when a seam exhausted or an incident fell outside usable authority or funds. Nine Bells on deed `51A7` sold 72 units with a bid alone, 139 with Project Yield, and 260 with Standing Yield. The latter expanded from three to seven machines and spent $92 of its $100 lifetime cap. On deed `1629`, Nine Bells sold 15 under Project Yield and 233 under Standing Yield. This standing order spent exactly $100 and finished at a dry seam.

The unchanged one-project/control model accounts, installations, faults and payroll matched the earlier model baseline across 20,475 shift and opening observations. Three observations differed in the target coordinate stored before any new job was executed on a Protection project. The physical mine and accounting variables still matched. Exact native output is recorded separately using the linked cartridge and its symbols.

Run the model and produce the machine-readable summary with the commands in [the trial runner](README.md).
