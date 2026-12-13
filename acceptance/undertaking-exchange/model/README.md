# ONO-118 · Exchange orders

Run from the repository root with GBDK in `GBDK_HOME` and PyBoy available to Python.

```sh
make -C mine build/campaign/lots-test build/campaign/trade.o build/campaign/survey.o build/campaign/streets.o
mine/build/campaign/lots-test
python3 -B acceptance/undertaking-exchange/model/probe.py
```

## Host model

[lots_test.c](../../../mine/campaign/lots_test.c) uses controlled purse, stock and neighbourhood fixtures. GCC 14.2 and Clang 21.1 with packed structs, AddressSanitizer and UndefinedBehaviorSanitizer passed the same checks.

* **5,544 lots** matched the full campaign record after repeated single trades. This covers both directions, seven goods, counts 1 through 99, Heat 5 and 6, with and without a working Exchange privilege. Buying and selling the same quantity lost only the spread.
* **40,000 capacity checks** compared the maximum order with a unit-by-unit calculation across every pair of shelf counts, both directions and two budgets.
* **41,139 rejected orders** left the entire campaign record unchanged. The suite includes invalid goods, counts and commands, closed markets, changing terms, full shelves, short funds and wallet overflow.

The [51A7 controller sale](../../undertaking-reach/balance/README.md) supplies a separate fixture. Selling 23 Cinder, 16 Salt and 11 Ichor in three orders earned $323, leaving $439 on shift 64. This reproduces the accounting only. Controller timing requires a separate replay.

## Cartridge arithmetic

[probe.py](probe.py) links the build's trade, survey and street objects with a [diagnostic entry point](probe.c) in a temporary directory. Any call to the stubbed travel, workshop or shift functions fails the test. PyBoy 2.9.0 ran the probe twice with the same diagnostic ROM SHA-256, `fe965fe3c62a4c236e5ec55e55752592680681bd0414ef4574af678e09895e16`.

The probe uses a deliberately extreme $255 unit price. It refused a $25,245 purchase when the House was $1 short, accepted it at the exact price and settled the reverse sale for $25,047. Changing Heat reduced the maximum sale from 13 units to 12. Restoring the previous bid allowed the purse to reach $65,535 exactly. The next sale left the goods intact. These checks cover compiled arithmetic in emulation. No physical cartridge was tested.
