# Restored founding portraits

ONO-247. Ten full-width House and candidate scenes, each 160 × 80 LCD pixels. This archive contains the commissioned [city sheet](art/city.png) and [candidate sheet](art/cast.png), their [city prompt](art/city.txt) and [candidate prompt](art/cast.txt), the [crop and animation coordinates](tools/plates.json), and the tools that reproduce the game's [native asset module](../../../../mine/campaign/art/restored/plates.mjs).

The city sheet holds Inez Shaw, Lady Vale, Mr Bell and the station master in reading order. The candidate sheet holds Mlle Voss, Herr Kurz, Dame Aster, Abbé Rill, Miss Cato and Lord Fenn in reading order. Each city crop uses 887 × 443 pixels. The 887-row sheet has a single center row between those crops. Each candidate crop uses 724 × 362 pixels. The compiler resizes each complete crop to LCD dimensions.

## Reproduce from the repository root

The recorded run used Node 25.9.0 and ImageMagick 7.1.1-47 Q16-HDRI. Both scripts use ImageMagick through the `magick` executable. The checker compares the result directly with the cartridge's asset module. The tools write the generated module, decoded frames and reports into the new directory.

```sh
restoration="$PWD/acceptance/undertaking-shift-clock/art/restoration"
proof=$(mktemp -d)
(
  cd "$restoration"
  shasum -a 256 -c SHA256SUMS
)
(
  cd "$proof"
  node "$restoration/tools/compile.mjs" .
  node "$restoration/tools/check.mjs" .
  cmp validation.json "$restoration/validation.json"
)
```

The check confirms that a clean rebuild produces identical native asset bytes, independently decodes 40 frame images from the cartridge tile data, and verifies the 24 × 24 upper-right clock region is clear of animation patches. The [validation record](validation.json) gives the tile counts, palette assignments, and changed-pixel bounds for each plate. Plates use 186–211 of 216 patterns and 7–12 of 24 animation patches.

## Native visual review

The [comparison sheet](contact-native.png) runs from the previous portrait to the restored base, blink, background highlight and secondary highlight from left to right. The images are 1× RGB555 tile renders. The three upper city scenes have the same base and secondary highlight because their scene timing emits masks 1 and 2.

The portrait fit leaves room for shaded lids, eyes and costume detail within the seven custom four-ink ramps and shared House brass ramp. Local accent weights preserve Kurz's green goggles, Aster's emerald raven eye and jade drop, Rill's emerald lenses, and Fenn's ruby mechanism. The cast retains its silhouettes against the wires, furnace, conservatory and other established settings.

I reviewed all ten restored bases and their motion masks at native size. Each blink edits 15–58 pixels around the visible human eye or eyes. The master and Fenn blink the uncovered eye while their artificial lenses keep their shape. Vale and Rill blink above fixed spectacles. Aster's profile retains one readable eyelid. The environment mask shifts the brightness of small lamp, fire and scenery details. The secondary mask adds a reflection to glass, metal or jewelry where the scene runs that mask. Tile locations and palette attributes stay fixed.

The evidence covers the scene art before drawing the clock, dialogue and menus.
