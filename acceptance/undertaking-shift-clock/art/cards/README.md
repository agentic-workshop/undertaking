# Admission cards

ONO-247 restored the five-row cards for Inez Shaw, Mlle. Voss, Herr Kurz, Dame Aster, Abbe Rill, Miss Cato and Lord Fenn in hiring ID order. Each card uses a continuous 32 × 40 bust with one four-ink RGB555 ramp per 8 × 8 tile. The House uses the same portrait for the interview and the personnel record.

The [city sheet](../restoration/art/city.png) supplies Shaw. The [candidate sheet](../restoration/art/cast.png) supplies the other six. The fitter applies the recorded silhouette outlines and crops, samples the continuous image at cartridge resolution, and fits the tile ramps and pen numbers. All seven portraits share the approved staff renderer. Some hat crowns and headwear reach the edge of the original drawings.

## Compare the linked ROMs

The [release evidence](rom-report.json) compares the signed First Shift ROM (`185fe5a6`) with the recorded Shift Clock candidate. The checker follows each ROM's linker symbols and linked renderer instructions to the portrait tables. It decodes the actual compressed and literal tile bytes, row strips, flip bits and palettes.

- All 49 First Shift exports matched their signed [native card report](../../../undertaking-first-shift/portraits/native-report.json). All 49 Shift Clock exports matched the current source renderer.
- Each of the seven established portraits changed. All 52,480 pixels across the 41 approved 32 × 40 busts matched exactly. Differences on those 41 cards were confined to LCD columns 104–154 around the repositioned vocation ornaments.
- The full 160 × 40 House seal, ID 48, matched pixel for pixel.
- The repositioned shield and spray end at column 135. The print area under the 24 × 24 clock is the same across all candidates below the two top moulding rows.
- The linked portrait banks use 12,021 and 15,033 bytes of 16,384 each.

The linked data covers the portrait layer before the game draws the clock, title and menus.

## Visual evidence

- [Seven admissions before and after, at 4×](admission-before-after-4x.png) shows each First Shift card beside its restored card.
- [Seven admissions beside the approved staff, at 4×](admission-and-approved-staff-4x.png) shows admissions 00–06 on the top row and approved sitters 07–13 directly below.
- [All 49 cards at 1×](all-shift-clock-cards.png) shows the full linked cards in ID order, with the House seal last.

## Reproduce from the repository root

The recorded run used Node 25.9.0 and ImageMagick 7.1.1-47 Q16-HDRI. Set the ROM path to the Shift Clock cartridge to check, with its matching `.noi` linker symbols in the same directory. The fitter and checker write results to scratch. The fitter reads the shared source sheets from their archive and the roster from the current game source.

```sh
cards=acceptance/undertaking-shift-clock/art/cards
proof=$(mktemp -d)
rom=path/to/undertaking.gbc

node "$cards/fit.mjs" "$proof"
cmp "$proof/portrait-founders.mjs" mine/campaign/hours/portrait-founders.mjs
node "$cards/check-rom.mjs" "$rom" "$proof"
magick "$proof/admission-before-after.ppm" -scale 400% "$proof/admission-before-after-4x.png"
magick "$proof/admission-and-approved-staff.ppm" -scale 400% "$proof/admission-and-approved-staff-4x.png"
magick "$proof/all-shift-clock-cards.ppm" "$proof/all-shift-clock-cards.png"
```

The checker writes 49 individually numbered PPM exports in each of `first-shift/` and `shift-clock/`. Its ROM report records the full SHA-256 of both ROMs and the hashes and changed-pixel bounds of every export. The reader recognizes the linked GBDK/SDCC instructions from this release. A compiler or renderer change that alters those instructions requires updating the reader's layout checks.
