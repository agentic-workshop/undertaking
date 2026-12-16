# ONO-242 Hiring portrait acceptance evidence

**Passed on PyBoy 2.9.0.** The [revised cartridge](../release/undertaking.gbc) kept all 48 hiring identities, names and Mine, Rail or Ward vocations. Each sitter kept the same portrait through interview, retainer, appointment as steward of Nine Bells, save and cold resume. The seven established interviews and the House seal matched the [signed baseline cartridge](../../undertaking-hours/release/undertaking.gbc) across the entire 160 × 144 screen. [Integrated results](integrated-report.json)

## Look at the portraits

| Evidence | Captures |
| --- | --- |
| Every revised interview at 160 × 144 pixels | [00–15](interviews-00-15.png), [16–31](interviews-16-31.png), [32–47](interviews-32-47.png) |
| Every sitter at 4×, with device pixels preserved | [00–15](busts-00-15-4x.png), [16–31](busts-16-31-4x.png), [32–47](busts-32-47-4x.png) |
| Miss Finch from interview to cold resume, at 4× | [Four complete screens](finch-career-4x.png) |
| Seven established sitters and the seal in both editions | [Native portrait pairs](legacy-cards-1x.png) |
| Isolated renderer | [All 49 cards](native-cards.png), [all 41 new busts and their frames at 4×](portraits-4x.png), [pixel hashes and bank sizes](native-report.json) |

The archive author reviewed each native interview and each enlarged face. The 41 new sitters read as continuous busts. Hair, headwear and collars stayed within the intended silhouette, and the skin and cloth tones followed the drawing. At native size the titles, fees and choices remained below the portraits. The enlarged sheets repeat each captured pixel at 4× with nearest-neighbour scaling.

## Independent visual checks

[The study comparison](study-review.md) records issues in two earlier art proofs. [The final cast review](visual-review.md) checks all 41 replacements, the seven retained interviews and the seal. The final reviewer found no split facial features among the new sitters. At native resolution a few spectacle bridges and eyes remain faint. The game assigns a complete card to an identity. It never combines faces during play.

## What passed

- The isolated CGB probe reproduced all **49** five-row source images from `cabinetCard`, pixel for pixel. The source check found 49 distinct, deterministic images. Both probe banks fit and their compiled sizes matched the linked release sizes. [Source check and probe](../../undertaking-hours/portraits/README.md)
- The integrated game matched the probe’s 160 × 40 RGB crop at all **384** checked appearances. The emulator verified that artwork occupied the first five tile rows and text used disjoint tile patterns below it. Each menu choice started at or below pixel row 40.
- The **85-input** guided opening started with empty battery RAM and hired Inez Shaw in seat one. It reproduced the same **8,192-byte** signed Shift 2 battery in both releases. Each of the other 47 sitters took seat two in a separate run from that journal. After appointment and save, a new emulator instance booted from the saved battery and opened the officer record through both the roster and the signed interview. Both routes showed the expected name, portrait and Nine Bells post. Shaw retained her own portrait and showed **At liberty** after her replacement took the post. Each resume left the battery bytes intact.

| Linked bank | Probe bank | Used bytes | Free bytes out of 16,384 |
| --- | --- | ---: | ---: |
| 97 (`0x61`) | 70 | 15,446 | 938 |
| 98 (`0x62`) | 71 | 15,033 | 1,351 |

## Reproduce

From the repository root, use Python with `pyboy==2.9.0` and Pillow. The integrated replay reads both archived ROMs and their matching `.noi` symbols, the recorded opening inputs and the native reports. It uses controller inputs to change game state and reads RAM and VRAM for assertions. It writes captures, battery dumps and `report.json` to a new scratch folder.

```sh
scratch=$(mktemp -d)
python3 -B acceptance/undertaking-first-shift/portraits/recheck.py --out "$scratch/portraits"
cmp "$scratch/portraits/report.json" acceptance/undertaking-first-shift/portraits/integrated-report.json
```

This record covers the guided opening and independent appointments at Nine Bells on deed `51A7` in PyBoy. Promotion and play in a browser or on hardware require separate evidence. [Opening controller recording](opening-pad.json) · [Replay script](recheck.py)
