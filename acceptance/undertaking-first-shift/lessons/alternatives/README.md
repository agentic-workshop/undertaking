# Crown a rival or open the gate

Start with the Shift 32 save from [Continue your own House](../continuation/README.md). In Saint Orra choose **Deed → City Council → Stand for Lord Provost → Sign**. The same $18 surety leaves $115, one Seal and 28 shifts. Both routes below start here on separate plays of deed **51A7**.

## Crown a rival · Usurper

1. Before leaving Saint Orra, buy a second Tonic. At the Exchange choose **Tonic → First to buy → A** for one at $25. This takes a quarter, rings the bell and leaves **Shift 33, T27, $99**. If the shelf is empty, buy one Salt instead. Open **Physic Row → Refine → Make one → Sign**. The batch uses one Salt and one Ichor, takes two quarters, and has a $0 fee at your leased workshop. This route worked at the same countdown.
2. Open **Select → Deed → The three paths → Usurper**. Check **2 Tonic**, at least **1 Cinder**, and **1 Seal**. Scroll down to **ROAD TO MOUNT ORRA**. Choose **Ash Chapel 1 shift → Set out**. At T26 choose **Oath 1 Tonic → The Bell Below → Sign**. The oath takes one Tonic and a quarter and grants one leverage. Keep the other Tonic for the first trial. [Usurper provisions](lcd/usurper-stock.png)
3. Open the **Usurper** planner again. It now shows **Oath sworn. One for trial** and lists **1 Tonic, 1 Cinder, 1 Seal**. Scroll to **Mount Orra 2 shifts → Set out**. Save at the summit (**Shift 36, T24**). Choose **Crown a rival**, then **Give 1 Tonic → Give 1 Cinder → Give 1 Seal**. The last ledger shows **THE USURPER**, Shift 38, T22, Resolve 6.

## Open the gate · Ascendant

1. After the election choose **Read the three paths → Ascendant**. Check **Ichor Need 2 Held 32** and **Seal Need 1 Held 1**. Both opening trials ask for Ichor on this deed. Go directly to the summit from Saint Orra. [Ascendant provisions](lcd/ascendant-stock.png)
2. Scroll down to **Mount Orra 1 shift → Set out**. Save at **Shift 33, T27**. Choose **Open the gate**, then **Give 1 Ichor → Give 1 Ichor → Give 1 Seal**. The last ledger shows **THE ASCENDANT**, Shift 35, T25, Resolve 5.

At the summit use **Start → Save to cartridge** before you start a rite. On each trial **A** spends the selected good immediately. The first two answers take a shift each. The third ends the story. If you choose a different rival or play another deed, read the planner again after waking and after any oath. It lists the needed ore and the time left.

## Replay

Verified using only controller inputs on the illustrated **185fe5a6** release in PyBoy 2.9.0. From the project checkout run:

```sh
python3 -B acceptance/undertaking-first-shift/lessons/alternatives/replay.py
```

The script checks timed inputs, LCD hashes, and signed summit RAM in memory. Use `--rom` and `--journal` for copies in another location. [Timed schedule](controller.json) · [Observed quotes and results](observed.json)
