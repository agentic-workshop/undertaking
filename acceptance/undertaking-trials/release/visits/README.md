# Eight saved decisions

[Open the paired visits](../Saved-shifts.html) · [Read the starting conditions](../../journeys/README.md)

The menu uses the cartridge's own glyphs and original LCD previews. Each of eight decisions has two routes. A pair may compare rules, two permit choices or different actions from one identical journal. The selector holds its saves in a private in-memory store. It cannot replace either the ordinary player's or the trial campaign's stored game. Saving and exporting are separate steps. A file contains a whole 8 KiB battery.

The persistent campaign is [Undertaking.html](../Undertaking.html). To continue a visit there, save in the House, export the file from the book icon, then import that copy into the full trial player. A player with no local storage can continue by exporting between sessions.

## Reproduction

From the repository root, after building the trial ROM and player, run with Node 22, PyBoy 2.9.0, Pillow, Playwright, and `chromium` on PATH. The tests use disposable saves and a fresh offline context. The shared test functions come from the earlier Pit Books visit check.

```sh
v=acceptance/undertaking-trials/release/visits
out=$(mktemp -d)
python3 -B "$v/native.py" --out "$out/native"
cmp "$v/native.json" "$out/native/native.json"
node "$v/build.mjs" --native "$out/native" --output "$out/Saved-shifts.html"
cmp "$v/../Saved-shifts.html" "$out/Saved-shifts.html"
python3 -B "$v/check.py" --player "$out/Saved-shifts.html" --native "$out/native" --out "$out/ui"
```

The desktop test inspects glyph fit, the rule pairing, route text, exact exported batteries, memory-only progress and recorded screens. The phone test opens each decision as a local file and sends touch controls through Resume. The book provides a second way to switch sides.
