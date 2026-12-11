# The first ore sale at both scales

On seed `51A7`, the opening truck sells six units of ore for $30 at simulation tick 109. Each capture starts in a fresh mine. One stays in overview. The other uses the Mine Office to change to detail while the shift clock is held. Both graphs show the same selected site, equipment, cargo holders, accounts and threats at the sale.

[Overview snapshot](overview-sale.md) · [Detail snapshot](detail-sale.md) · [Readback and file hashes](comparison.json)

From the project root, reproduce both host observations with the production inspector. It accepts one-frame button presses and releases the pad between them.

```sh
python3 mine/tools/inspect/snapshot.py --seed 0x51a7 --tick 109 \
  --json /tmp/overview-sale.json --graph /tmp/overview-sale.md
python3 mine/tools/inspect/snapshot.py --seed 0x51a7 --tick 109 \
  --input 1:SELECT --input 16:UP --input 20:DOWN --input 24:A \
  --json /tmp/detail-sale.json --graph /tmp/detail-sale.md
```

The camera, request serial and displayed generation identify the view. The two ledgers, physical shipments and equipment states are directly comparable. The Markdown links back to the state-machine source depend on the directory used for the output.
