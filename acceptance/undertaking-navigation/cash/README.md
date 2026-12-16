# Mine cash and payroll

[ONO-274](../../../FEATURES/ONO-274-tie-the-mine-expense-line-to-its-actual-crew-and-debt.md) passed nine host checks on 2026-12-16. From the repository root, run the command below with a C99 compiler and Node.js. The runner generates the campaign dockets in a temporary directory and links the production cash, mine, and campaign code.

```sh
acceptance/undertaking-navigation/cash/host.sh
```

| Check | Observed result |
| --- | --- |
| Expense and cash bands | For 0, 1, 7 and 24 hands with $0, $17 and $48 of debt, the expense line is debt plus $4 per hand. Red ends below the expense line, amber covers the line through $5 over, and yellow starts at $6 over. |
| Signed transfers | One hand with $52 sends $42 and retains $10. Three hands at the selected Red Abbey retain $18. Send all clears the selected mine. Debt, empty tills and insufficient space in the House balance refuse the transfer without consuming time or changing either account. A $65,535 transfer fits an empty House. |
| Field purchase | A $2 tunnel refuses at $1, then spends exactly $2 and leaves $0 even with $1 still due. The worked tunnel prices are $2 two columns from the shaft on row 8 and $4 three columns away on row 16. |
| House deposit and coal | A $24 deposit debits the House once and credits the pit $24. The deposit can fit exactly at the journal limit and leaves existing arrears due. The House also buys coal when the pit has $0. |
| House-funded works | A lift repair for three hands refuses at $3 in the pit and succeeds at the $4 away payroll with sufficient House funds. The signed order leaves the pit balance at $4 and debits the repair once from the House. |
| Live payroll, credit and sales | Zero hands incur no payroll. Two hands with $2 incur $6 arrears. A $10 sale pays $2 on the founding note, settles the $6 and leaves $2. The $48 credit limit blocks an unfunded $49 shortfall and accepts an exactly $48 shortfall. A live sale near the journal limit conserves cash across the till and the pending remittance. |
| Automatic sales | The same bell pays $2 away wages for one hand and $4 for three. The selected mine retains $10 and the archived one $18, including when it opens with $65,535. |
| Automatic remittance | A sale below the transfer threshold keeps its proceeds locally. A nearly full envelope accepts only its remaining capacity, with excess kept in the mine. The House receives a pending letter once. |
| No crew and strike | A crewless mine draws no wages and produces no sale. A partial away payroll produces a strike. The next stopped shift accrues no further payroll. The optional relief order settles exactly $2 of wages and funds $24 from the House. |

The model fixtures set balances, crews, fuel and a copied drill layout to isolate settlement. Assertions exercise the live [expense and surplus helpers](../../../mine/campaign/menu/cash.h), [construction, payroll and field sales](../../../mine/src/sim.c), [signed transfers and relief](../../../mine/campaign/estates.c), [House-funded works](../../../mine/campaign/hours/plans.c), [away production](../../../mine/campaign/hours/shift.inc), and [mail](../../../mine/campaign/letters.c). These checks cover the model. Controller and LCD evidence belongs to the associated warning and meter packets.
