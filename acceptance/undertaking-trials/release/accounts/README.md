# Undertaking Accounts · Balance trials

Open [Accounts.html](../Accounts.html) in a browser. It works offline and includes the evidence displayed in the book. Keep [Saved-shifts.html](../Saved-shifts.html) beside it to open the playable visits.

- **City ledger** follows deed 51A7 from shift 11 to 150. The same slider controls the combined and classic cash and spending curves. Choose a cartridge decision, then switch terms under the LCD to compare the captures at the same shift.
- **Mine life** compares longer seams and a Home permit with one reported service or with orders left to run. Two pits shows the effect of manual or permit opening on the waiting policies. The Exchange view uses the matched 21-Ichor lot from a separate imported journal.
- **Council** compares each of the 32 selections against the classic rules. The same 1,024 trial deeds and 128 held-out deeds support both the ordinary Warden route and the full-ownership Warden route. The book uses legal raw sales and the no-gift purse.
- **Cap sensitivity** compares after-purchase and early elections across six recorded cap pairs with all five terms enabled. The initial display uses the [complete 65,536-deed census](../../council/census/README.md). The 1,024-deed and 128-deed groups are subsets of it.

This edition uses the [earlier Accounts book](../../../undertaking-balance/book/) for its design and the original masthead. The LCD captures come from the campaign cartridge. The city curves are the last recorded settlement in each shift. The quote captures can represent an earlier point in that same shift.

## Build and check

Run from the repository root with Python 3.10 or newer.

```sh
python3 -B acceptance/undertaking-trials/release/accounts/pack.py
python3 -B acceptance/undertaking-trials/release/accounts/pack.py --check
```

The generator embeds 160×144 PNG captures after verifying their hashes and ROM identity. It balances the city receipts and expenses, checks both 140-shift ledgers and their paired capture shifts, verifies the shared Ichor lot and warrant snapshots, and checks the sampled and held-out Council and calibration rows.

Source evidence lives with the [cartridge city journeys](../../journeys/city/README.md), [matched Exchange replay](../../journeys/exchange/README.md), [permit replay](../../journeys/warrant/README.md), [Council matrix and cap calibration](../../council/README.md), and [workload cohorts](../../workload/README.md).

The browser check uses Python Playwright and headless Chromium with a temporary profile. It checks the controls and the captured values while the browser context is offline. Add `--player` to verify the adjacent player, or `--kit <directory>` to verify both files in an unpacked kit. The screenshots are optional and can go outside the repository.

```sh
python3 -B acceptance/undertaking-trials/release/accounts/check.py --out /tmp/ono-accounts-qa
```
