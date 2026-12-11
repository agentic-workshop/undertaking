# Undertaking zoom browser candidate

Run from the project root with the frozen cartridge, linker symbols, exact native replay and state model under `acceptance/undertaking-zoom`. The Node tests load the shipped preview and actual Binjgb WebAssembly. They supply DOM and animation-clock shims and use the same keyboard handler as the manual preview.

```sh
node --test mine/tests/preview/*.test.js
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s mine/tests/preview -p test_symbols.py
for route in overview detail mixed; do
  node mine/tests/preview/zoom-replay.mjs "$route" > "acceptance/undertaking-zoom/browser/$route-live.json"
  node mine/tests/preview/zoom-replay.mjs "$route" --step > "acceptance/undertaking-zoom/browser/$route-step.json"
done
node mine/tests/preview/zoom-replay.mjs --compare acceptance/undertaking-zoom/browser/{overview,detail,mixed}-{live,step}.json
```

The manual preview is served on [port 8773](http://127.0.0.1:8773/). Shift is Select, Z is A, X is B, Enter is Start and the arrow keys move or change the selected row. To change scale from the field, press Shift, Up, Down, Z. The same sequence returns from detail to overview. Step mode and Next handoff hold the emulator after a settled frame. Resume live returns control to the cartridge.

`overview` uses the 1× launch view. `detail` changes to 3× before observing the first cart and stays there. `mixed` switches both ways during loaded haulage, opens a panel over the cart and repeats the loaded-cart switch on the paid row-9 route. The fixtures check actual scroll registers, WY, reticle, panel, HUD, generation, cart/lift sprite roles and OAM coordinates at settled sample boundaries. Step mode also checks the native clock and framebuffer remain unchanged across repeated RAFs and separate transfers from one frame.

The comparison checks exact identity and common starter simulation hashes per tick, paid order sites and charges, and paid shipment transfer quantities. Paid construction may occur at different ticks when mode switching consumes a different number of LCD frames. The independent native tests cover the broader matched-tick economic and world-state matrix.

The frozen cartridge passed all six zoom runs and matched 110 starter simulation ticks. The starter and paid gallery shipments each sold six ore for $30. The six gallery orders cost $31 at the same sites in all runs. The stepped overview, detail and mixed runs recorded 19, 19 and 21 holds. Browser code made zero emulator memory writes. The separate live and stepped opening runs checked all nine Codex pages from both title and pause. Prime completed three routes through the same preview keyboard handler. [Exact browser identity and evidence](browser-qualification.json) · [Replayed equivalence](paired-replay.json)

An input probe sent A and B in successive LCD frames at depths 4 and 8. When the native pad poll sampled B, Site Orders closed. A one-frame B pulse could fall entirely between native polls and leave the menu open. The readback records a handled pair and a between-polls miss for both the superseded and frozen cartridges. [Adjacent button traces](adjacent-input-readback.json)

The 64 KiB Mine Field Guide and 128 KiB Undertaking opening passed both live and stepped replays under their original preview schemas. Set `MINE_PREVIEW_REPLAY_ROM` to the corresponding frozen ROM and use `enrichment-replay.mjs` with `--undertaking` for the Undertaking opening. [Legacy replay results](legacy-compatibility.json)
