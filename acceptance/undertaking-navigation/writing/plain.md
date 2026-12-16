# Linked reader copy review

The [native catalogue](../../../mine/campaign/menu/entries) now explains what each price and warning means before the player signs. The field cost entry defines depth as the cursor's row from the top of the mine and shaft distance as the number of columns from X10. A tunnel costs $2 at X12 on row 8. At X13 on row 16, eight more rows add $1 and the third column out adds $1. The resulting $4 quote uses the mine till. [Build pricing and affordability](../../../mine/src/sim.c).

The expense line adds mine debt to one field payroll at $4 per employee. Two hands and $3 in debt put the line at $11. At that mine, cash is red below $11, amber from $11 to $16 and yellow from $17. The player can pay cash for an ordinary field purchase while the mine owes money. Spending below the line requires accepting the risk of unpaid wages. [Expense, warning and transfer rules](../../../mine/campaign/menu/cash.h).

Send spare cash and automatic transfers each keep one field payroll plus $6 when the mine has enough after costs. Send all can leave the mine empty, and work stops if the mine cannot pay the crew. Both manual options require the mine to clear its debt. The steward has a separate automatic repair check. A severity 4 incident costs $11 to repair on the spot, so the mine needs at least $17 to pay and leave $6 in the till. [Manual transfers](../../../mine/campaign/estates.c), [away sales](../../../mine/campaign/hours/shift.inc), [steward repairs](../../../mine/campaign/shifts.c).

## Link review

- Checked the generated links from Field order costs to Depth, Shaft distance, Shaft, Cut a tunnel, Mine till and Expense line. The words till, depth, shaft distance, patrols, next bills, send spare cash and send all resolve to the expected definitions.
- Scoped patent rank and officer rank, and removed matches that sent ore grades to officer Grade, the Bank's Growth promise to lease upgrades, Seal Court to the good, and the rail verb Commission to the Club offer. Removed similarly broad aliases for damage, fitting, office and standing. Phrases such as equipment damage, fitting slot, House offices and faction standing still work. Explicit illustrated article links are retained.
- Standalone Seal, Grade, Rank and Commission in ordinary prose need a supporting phrase or a direct link from the owning screen. This avoids assigning one definition to the other meanings of those words. The title index still lists the individual entries.

## Verification

Copied only `face.h` and `codex.json` from the Hours build to a scratch directory. Ran `python3 mine/campaign/menu/book.py` with that directory and inspected the generated `menu/reader.json`. It contains 208 terms, 116 illustrated articles, 542 reading panels and 1,737 links in 15 banks. The 184 alphabetic entries remain unique and sorted. All 24 heirlooms remain outside the public index and have empty alias lists. The copy has no arbitrary $24 or $28 reserve rule, 64-ticket shorthand or “first yellow dollar” wording. Handset timing and display remain for native replay.
