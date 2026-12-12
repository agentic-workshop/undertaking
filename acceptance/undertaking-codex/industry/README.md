# ONO-090 · Money, goods, workshops and Saint Orra

The [31 entries](../../../mine/campaign/codex/entries/industry/index.mjs) use general rules and labelled examples. Nothing in the book reads a live ledger. The examples below were checked against the trading and Council screens in PyBoy 2.9.0 using a clean, private build of the campaign before linking the new reader. The reader and physical cartridge have separate acceptance passes.

| File | SHA-256 |
| --- | --- |
| `undertaking.gbc` | `d000a433e855309543f4794b0932a8418dd8e552b3f644b780d98fab88e34423` |
| `undertaking.noi` | `b50544a36306e4f71dc652c48e995807eb79b782500ed85532f9074ff48cd300` |

## Repeat the paid examples

Run [replay.py](replay.py) with the campaign test environment after building a campaign cartridge. It accepts the path to a private copy of `mine` and uses that copy's ROM and symbol file. All actions are ordinary button presses. It reads memory to verify the resulting balances.

```sh
python3 -B acceptance/undertaking-codex/industry/replay.py /path/to/mine
```

Start on Growth, draw the surplus, ride to the city and visit the Bank. In both examples, $32 becomes $80 against $56 of city debt. Lend $26 to the Glassworks family and buy Cinder. Choosing **Make one** without Salt leaves both cash and Cinder untouched. Buy Salt, return to the bench and pay $4 to make one Glass as a guest. The family pays four shifts later and the House earns one leverage. Four $4 bank deductions leave $40 owed.

| Deed | Family repayment | Cinder | Salt | Cost of one Glass | House after making |
| --- | ---: | ---: | ---: | ---: | ---: |
| 51A7 | $37 | $11 | $9 | $24 | $30 |
| 51A6 | $34 | $10 | $15 | $29 | $25 |

The second route starts a fresh 51A7 House and earns wages until it can buy both remaining pits. In Saint Orra it reads the **Stand for Lord Provost** quote and declines it each time. With three leases throughout, the last signed statements show two open pits on shift 14, one on 22 and none on 27. The displayed bond is respectively $0, $18 and $36. This checks the quote independently of eligibility to sign.

## Sources checked

Paths are relative to [mine](../../../mine/).

| Question | Model | Screen or independent check |
| --- | --- | --- |
| Who pays for the drum, fitting, first note and arrears? | `house/story.c`, `src/sim.c`, `campaign/estates.c` | `house/screen.c`, `campaign/land.c` |
| When are the loan, fine and family note collected? | `campaign/council.c`, `campaign/trade.c` | `campaign/finance.c`, `campaign/lending_test.py` |
| Which pit, ingredient, study, price and destination? | `campaign/survey.c`, `campaign/trade.c`, `campaign/letters.c` | `campaign/borough.c`, seven goods and eight recipe edges linked in both directions |
| Why did Glass stop? | `campaign/trade.c`, `campaign/socket.c` | `campaign/socket_test.c` covers all 256 fitting combinations over 2,048 batches, missing stock, absent or dead staff, closure, lack of cash, full shelves and space reserved for mail |
| Which wards vote and what bond is due? | `campaign/shifts.c`, `campaign/council.c`, `campaign/survey.c`, `campaign/sleeper.c` | `campaign/borough.c`, `campaign/finance.c`, the three-pit route above |
