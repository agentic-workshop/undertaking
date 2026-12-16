# Intrusion field art

The 1× overview and 3× detail use native two-bit objects drawn from the [Reliquary](../concepts/Reliquary.png) and [Chasm](../concepts/Chasm.png) concepts. The [Reliquary](contact.png) and [Chasm](chasm.png) contact sheets enlarge every cel by a factor of three.

The [cartridge frames](native.png) show each plant strike in the same order as the table, with overview above detail. The [crowd frames](native-crowds.png) show three smaller creatures, two giants with a vine, and those three sharing a pad, in each lens.

| Intrusion | Field cue | Motion |
| --- | --- | --- |
| Fungus | Peaked cap, split gills, thread and root stilts | Steps in a shallow seesaw, closes its gills, pitches the cap on impact |
| Vine | Crooked green stalk, forked horns and a suspended ivory husk | Sways at the crown and reaches along the gallery |
| Ooze | Low ripples and a tilted porcelain fragment | Lifts the fragment in anticipation and lays it flat at contact |
| Bell mite | Lit brass rim around a vertical crack with thin jointed legs | Swings under its ring, raises the shell and drops it sharply |
| Flintback | Three flint blades over a low beak and folded ribs | Staggers the forelegs, crouches, then drives its beak forward |
| Giant fungus | Three ribs over an open central vault | Raises its cap and lowers the arch on impact |
| Giant ooze | Tall glass curl around multiple fragments of drowned masks | Draws back up its hollow crest and breaks forward into the gallery |

A mine seed and existing encounter slot select the manifestation. The detail lens conveys that choice with distinct fenestration, highlights and palette. The overview conveys it by palette. The renderer uses the plant hit timer for the forward cel and the posted hand’s hit signal for a short chill flash.

Both giant types use four overview objects and a 32×32 detail body. Their 16×32 crowd profiles preserve the full height. Fungus, vine and ooze use a 24×24 detail cut and a two-column cut in crowds. Bell mites and flintbacks use 16×24 detail cuts throughout. All five smaller types use one overview object.

## Reproducing the evidence

Run `node acceptance/undertaking-navigation/otherworld/actors/contact.mjs OUTPUT.svg` from the repository root. Add `--chasm` for the alternate sheet.

Build the Hours cartridge and run `python acceptance/undertaking-navigation/otherworld/actors/replay.py --mine PATH_TO_MINE --out OUTPUT_DIR` with PyBoy installed. The replay places controlled encounters around the original left drill and advances the cartridge. It checks the decoded live OAM and visible LCD pixels, including both giant silhouettes in one same-row crowd. Its JSON records the precise ROM hash.

The [verified trace](actors.json) covers 76 native scenes and 14 live approaches. The linked atlas used 644 of 1,008 detail OBJ patterns and 52 of 57 loaded overview tiles. The existing plant-signal replay also passed its overview, detail and crowd checks.
