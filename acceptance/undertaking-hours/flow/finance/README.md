# House of Hours finance

The Exchange Bank, Cinder Club and Marquis show the advance, repayment and term before a signature. The Loans book keeps separate Debts and Advances tabs. Family notes state the first-note rate or the basis for a repeat advance. A filing backed by delivered output shows any Banking premium, while an unbacked repeat returns $22 on a $26 advance. The return stays fixed after signing.

The Club commission now opens a ticket with the ware, payment, leverage and one-shift cost. An exhausted stamp leaves the commission available to read. Short funds lead to local paid work, study refusals open the Patent Book, and a refused drill order at its active lease leads back to its survey and work orders.

## Verification

```sh
sh acceptance/undertaking-hours/flow/layout.sh acceptance/undertaking-hours/flow/finance/check.c
sh acceptance/undertaking-hours/flow/layout.sh
```

- The focused fixture checked 29 cards, 294 occupied rows, 84 exact returns from articles and 13 free cancellations. It found zero layout failures or dropped marks. The widest option in the fixture was the $255 writ row at 141 pixels, including the option inset.
- The fixture signed and settled each city lender's note, checked the posted amount for first and backed family notes, and checked the price of an unbacked repeat. It exercised a warehouse theft and hearing dismissal, then refused an out-of-stock commission without changing the realm. It signed a stocked commission, verified its payment, time and leverage, and confirmed the used stamp removed its signature.
- The full host sweep checked 26,142 cards and 253,626 rows with zero layout failures. The finance cards used the production row compositor and controller in these runs.

## Native object

```sh
work=$(mktemp -d)
lcc="$HOME/Library/Application Support/modretro-chromatic/toolchain/.local/gbdk/bin/lcc"
"$lcc" -DMINE_BANKED_ROM -DMINE_HOURS -DMINE_TRIAL -DMINE_HOUSE -DMINE_CAMPAIGN \
    -Imine/src -Imine/campaign -Imine/house -Imine/build/campaign-trial \
    -Wf-bo25 -c -o "$work/hours-finance.o" mine/campaign/finance.c
awk '/^A _CODE_25/{print}' "$work/hours-finance.o"
```

The Hours finance object occupied `0x2767` bytes in bank 25.

The legacy comparison used the same compiler and bank. It compiled `3902f10:mine/campaign/finance.c` and the working copy under the same filename with `MINE_HOURS` unset, omitting `MINE_TRIAL` for v5 and retaining it for v6. Each complete finance object was byte-identical to its previous version under `cmp`.
