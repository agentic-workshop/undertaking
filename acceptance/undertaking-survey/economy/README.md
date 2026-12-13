# The survey book

**[Download the offline reader](Survey-Book-ce9aaf07.zip?raw=1)** · [Railway tables](rail/README.md) · [Glassworks tables](city/README.md) · [Try the playable cartridge](../README.md)

Unzip the book and open the HTML in a recent browser with gzip DecompressionStream support. Enter a four-digit hexadecimal deed or use the two arrows. Change the proposed investment to see the route, cost, income and timetable. Select a column under the map to visit a deed in that price range. The reader uses the same deed when switching between railway and city. It works without a network and never opens your game save.

## Three decisions worth comparing

- Start on **51A7**. The extension to Dove Relay costs $20 against $35 for a direct line. Compare the deliveries over 60 shifts before taking the saving. Open **The missing link** in the [saved shifts](../release/ce9aaf07/Undertaking-Saved-Shifts-ce9aaf07.zip?raw=1) to try the same junction in play.
- In Glassworks, visit **EC1C**. A distant address takes seven deeds costing $91. Spending $46 locally over the same seven shifts yields the same $16 in rent.
- Now visit **FD10**. Both first offers cost $11. The far address ends up $11 cheaper.

## What the maps tell us

The railway trial gives the House the Coal Hospice to Vein Abbey and Vein Abbey to Dove Relay lines. Connecting the city through Dove Relay wins on 64,233 of 65,536 deeds. Removing that spur makes the direct line cheapest or tied on 32,802. Existing track strongly shapes the decision. The trade is capital against speed and freight throughput. The [rail experiment](rail/README.md) explains tie breaks and road travel.

The city trial gives the House one working Glassworks in a mature city. Acquiring the most distant accessible lot costs $14.55 extra on average. Matching the number of purchases locally produces identical rents and final support on **every** deed in the funded comparison. Reaching out sometimes secures more useful frontage on civic offices. The [city experiment](city/README.md) also tests whether $48 and an ordinary political calendar allow the same purchases.

A useful next balance test would give a working frontage a specific customer, such as a station that buys refined goods. Compare earnings after freight and upkeep against the low-cost local route. The existing cartridge retains its original rules.

## Provenance and limits

These are paired scenarios run with the R8 campaign C code on the host. They use prepared starting positions and cover every 16-bit deed. They measure the choices under those conditions. Actual Houses have their own cash, obligations, station networks and politics. The reader shows a diagram and comparison of recorded choices. It cannot issue a command to the game.

The two experiment pages give commands for rebuilding the compressed tables. To join those tables to the native terrain, ownership and purchase traces, run from the repository root with the same R8 source. Use a private working directory for intermediate files.

```sh
d=acceptance/undertaking-survey/economy
work=$(mktemp -d)
make -C mine -f Makefile -f "../$d/plan.mk" campaign-survey-plan FIELD_TMP="$work"
python3 -B "$d/pack.py" --maps "$work/plans.bin" --out "$work/book.html"
python3 -B "$d/check.py" "$work/book.html"
python3 -B "$d/archive.py" "$work/book.html" "$work/Survey-Book-ce9aaf07.zip"
```

The browser checks require Python Playwright and Chromium. They verify the decoded table digest, redraw and itinerary, price examples, keyboard input, deed wrap, histogram, presets and both views at 1350, 390 and 320 pixels wide. Every request beyond the delivered page fails the test.

The checked reader has 25,690,112 decoded data bytes. SHA-256 of that table is `44e3b4f396b16409b62c5350133c2d916847fd3317734f62535f6f0bf61217e2`. The ROM tested is `ce9aaf07efed81a9b4362e77c9c06b5f5b2396a8bd9aff733fdc33cd663c1d68`.
