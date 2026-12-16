# Live mine spending warnings

A legal order that would leave cash below the next payroll and unpaid bills opens a warning with Cancel selected. The warning shows the price, cash after the order, expenses and shortfall. When an eligible repair draws credit, both the projected expenses and the borrow amount include the unpaid part of the price.

| Cash exactly meets payroll | Cash falls below payroll | Credit repair with arrears |
| --- | --- | --- |
| ![The ordinary quote shows $8 left after spending $16](equality.png) | ![Cancel is selected on the $16 expense warning](build-cancel-default.png) | ![The $8 repair quote accounts for $5 of new debt](repair-credit-warning.png) |

The [native replay](report.json) exercised construction, a direct shaft order, cash repair, and lift repair on credit. It verified that repeated directions, A+B, and a held back action did not commit a pending order. A held A after an explicit selection committed one purchase. When fixture damage changed the repair price during review, the revised warning selected Cancel again. When available funding became insufficient, the order stayed unspent and showed the additional cash or credit needed.

Candidate `c5e76811` passed Hours link verification. It used one additional fixed WRAM byte, 16,122 fixed ROM bytes and 1,156 bytes in bank 119. The unchanged timing replay stopped during dense-case setup when it tried to sink a shaft with $48 cash and $3 of unpaid bills. The 40 strict timing cases passed when the setup waited for freight to clear unpaid bills and explicitly accepted any spending warnings. The observed limits were 24 LCD frames per live tick, 33 objects in one frame and 10 on one scanline. The busiest 24-machine and mixed-threat cases ran before the setup change.

Integrated candidate RC1 `90a67c82` passed the native warning replay with the new funding rule and labels. A shaft order funded with $8 in mine cash had $4 in unpaid bills and $8 in payroll. The warning showed $12 in expenses and selected Cancel. The signed order spent exactly $8, deepened the shaft and left the $4 of unpaid bills. Opening Core from an armed warning and returning to the pit restored the warning with Cancel selected and the same funds. [RC1 report](report-rc1.json) [Cash-funded order with arrears](funded-arrears-rc1.png) [Signed shaft order](funded-arrears-signed-rc1.png) [Cancel on return from Core](core-return-rc1.png)

RC1 passed all 40 strict pacing checks, including 35 timed cases. The dense setup financed crew and coal with paid House work when unpaid mine bills blocked its spare-cash transfer. The inspection matched all 24 installed machines. For the 16 stopped surface turrets, it checked every tile of the body with the two stopped-machine tiles in place. The busiest frame again used 33 objects and 10 objects on one scanline. The slowest observed live tick was 24 LCD frames. [RC1 pacing report](pacing-rc1.json)

Run from the repository root with Python, PyBoy and Pillow. The ROM needs its matching `.noi` file. The pacing replay uses Node.js to generate the stopped-machine reference from the matching source. Use `--mine-source` if that source is outside this checkout.

```sh
make -C mine PYTHON="$PYTHON" campaign-hours-check
"$PYTHON" -B acceptance/undertaking-navigation/warnings/replay.py \
  --rom mine/build/campaign-hours/undertaking.gbc --out "$WARNING_OUT"
"$PYTHON" -B acceptance/undertaking-navigation/warnings/pacing.py \
  --rom mine/build/campaign-hours/undertaking.gbc --out "$PACING_OUT" --suite all --strict
```
