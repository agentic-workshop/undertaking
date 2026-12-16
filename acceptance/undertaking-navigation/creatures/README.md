# Creature art and evidence

The game has seven species. Each has Reliquary and Chasm forms, yielding 14 distinct 48 × 48 bestiary plates. The [original ImageGen concepts and conversion process](../otherworld/README.md) explain their origin. The moth on each concept sheet is an eighth study and is not a game species. The [decoded cartridge plates](portraits.png) show both forms for each species.

| Species | Motifs carried into native art |
| --- | --- |
| Fungus | Red peaked cap, pale gills, green light and root stilts |
| Vine | Crooked stalk, forked branches and suspended pale husk |
| Ooze | Low blue-green pool and pale face fragment |
| Bell mite | Brass bell, dark split, green clapper and jointed legs |
| Flintback | Low beaked body and upright flint blades |
| Giant fungus | Large red cap and pale cathedral-like root vault |
| Giant ooze | Rising blue crest with pale mask fragments |

The two forms retain different details and palettes. A mine seed and encounter slot select the manifestation. The native card draws 36 background tiles with up to four four-colour palettes. [Game art source](../../../mine/campaign/menu/bestiary.mjs) · [Field notes](../../../mine/campaign/menu/entries/creatures.json) · [Species order](../../../mine/src/sim.h)

The [field actor sheets](../otherworld/actors/README.md) show two gait cels, brace and strike, plus crowd profiles. At overview scale the five smaller species use one object each and each giant uses four. At detail scale the giants have 32 × 32 bodies and 16 × 32 crowd profiles. Fungus, vine and ooze have 24 × 24 detail cuts and two-column crowd cuts. Bell mite and flintback use 16 × 24 detail cuts. Detail conveys the form through shape and palette, while overview uses palette. The renderer uses the plant hit timer for the forward cel and a posted hand hit signal for a brief chill flash.

The [recorded card replay](lcd.json) passed all 28 combinations of species, form and lens, comparing every portrait pixel with decoded cartridge data and checking return navigation and field identity. The [actor replay](../otherworld/actors/actors.json) recorded 76 controlled scenes and 14 live approaches, including two giants and a vine sharing a pad. It checks live object attributes and visible pixels under the staged conditions. The results belong to ROM SHA-256 `49d1a0f7c05f2cb5da0dceb700c09ce6f79b9df1a07854e83335e97f4e901b24` and do not prove visibility in every possible crowd or on physical hardware.

For safe reproduction in a new scratch directory, use the commands on the [production page](../otherworld/README.md). The `verify_art.py` default writes previews into this directory. Its `check(write=False)` function performs its checks without updating those files.
