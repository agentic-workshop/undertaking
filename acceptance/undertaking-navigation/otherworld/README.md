# Otherworld art production and evidence

The [Chasm](concepts/Chasm.png) and [Reliquary](concepts/Reliquary.png) sheets are original ImageGen concepts made from the saved [Chasm prompt](concepts/Chasm.txt) and [Reliquary prompt](concepts/Reliquary.txt). They use the supplied game art as a palette and atmosphere reference. Each sheet contains eight concepts. The moth is a concept only. The game has seven species and two manifestations for each, making 14 bestiary forms.

The [native bestiary assets](../../../mine/campaign/menu/bestiary/) are 48 × 48 indexed pixel plates. The conversion samples the seven relevant concept crops, selects limited tile palettes and applies explicit native-pixel finishing marks. The source concepts remain creative references, while the checked-in indexed JSON is the game input. The [creature evidence page](../creatures/README.md) describes the surviving motifs and the cartridge checks. Field art is separately drawn as smaller native objects, with [contact sheets and motion evidence](actors/README.md).

## Reproduction

From the repository root, with Node installed, generate into a new scratch directory. The explicit output argument is essential because the converter defaults to the game asset directory. The converter expects an existing output directory and the original concept dimensions.

```sh
scratch=$(mktemp -d /tmp/undertaking-art.XXXXXXXX)
node acceptance/undertaking-navigation/otherworld/plates/convert.mjs "$scratch"
cmp "$scratch/reliquary.json" mine/campaign/menu/bestiary/reliquary.json
cmp "$scratch/chasm.json" mine/campaign/menu/bestiary/chasm.json
```

The converter writes both JSON files and a five-times nearest-neighbour proof to that directory. [Conversion](plates/convert.mjs), [finishing marks](plates/finish.mjs) and [PNG reader](plates/png.mjs) define the deterministic process. Matching files demonstrate reproducibility with the current inputs and tools. They do not establish visual approval or hardware compatibility.

For the native card replay, install Pillow and PyBoy and use the exact built ROM under review. The replay writes captures and a report in a new output directory.

```sh
mkdir -p "$scratch/cards" "$scratch/actors"
python3 acceptance/undertaking-navigation/otherworld/plates/replay.py --rom PATH_TO_ROM --out "$scratch/cards"
python3 acceptance/undertaking-navigation/otherworld/actors/replay.py --mine mine --out "$scratch/actors"
```

The observed proof run used ROM SHA-256 `49d1a0f7c05f2cb5da0dceb700c09ce6f79b9df1a07854e83335e97f4e901b24`. Its [card report](../creatures/lcd.json) passed 28 native views, covering both manifestations at both lenses. It compared each 48 × 48 portrait with decoded tile data and checked the linked page return and field identity. The [actor report](actors/actors.json) records 76 controlled scenes and 14 live approaches. The [conversion proof](plates/proof.png) shows both sets of seven in their native colours. Hardware play and other possible crowds remain outside these emulator checks.
