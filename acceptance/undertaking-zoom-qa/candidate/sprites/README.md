# ONO-050 sprite composition

Each gameplay sprite reserves its compact pose before the detail pass. In a scene with up to four gameplay cues beside the reticle, the pass tries to replace each compact pose with every visible piece of its full pose. If a full pose exceeds the OAM or scanline budget, the complete compact pose stays in place. Busier scenes use compact poses so the time spent reserving full poses stays bounded. The compositor submits the result together. Ambient refresh reuses the gameplay poses and their pattern leases. Panel masking and reticle movement use the same staged geometry.

The host probe compares actual atlas pattern bytes and includes a four-cage overlap. Two cages stay full and two stay compact when their scanlines reach capacity. It also checks panel masking and restoration, edge clipping, and reuse across ambient and gameplay refreshes.

## Compositor and drill art check

PyBoy sampled 320 LCD frames on ROM `401a46defaa4d3c19b689c365ab5c40c867cd8095fad8a916437ea51bd288af3` paired with NOI `c6372e158d251c2b1d00bc71d4b06ace6bf531b145aa03e93284919ef4d843f4`. This intermediate build includes the compositor and regenerated drill art. The trace records 573 full and 640 compact poses, zero mixed poses, and zero representation changes on consecutive samples within a simulation tick. It also found zero representation changes across 30 same-anchor simulation refresh comparisons and three same-anchor camera refresh comparisons. Held Down and Up at the shaft each captured full poses at multiple camera positions. All 192 expected cage pixels matched the LCD image at the starter shaft.

The strict host probe and the AddressSanitizer and UndefinedBehaviorSanitizer run each passed 72 latches. Host production coverage reached 98.21% of executable lines and 90.15% of branch outcomes. The crowded native timing probe reproduced a seven-frame first response for vertical phase 24 against a six-frame limit. That pan settled in eight frames. The remaining stress verdicts passed. The final integrated ROM requires its own timing and composition traces.

## Repeat on the integrated build

Pass the recorded ROM and symbol hashes from the integrated build. The replay checks the exact hashes and confirms that the linked pattern pages match the supplied source. It uses public pad input to reach the shaft, reverse a held vertical pan, and inspect a paid crowded field. The output retains the LCD samples and representative native frames.

```sh
replay_python="$HOME/Library/Application Support/modretro-chromatic/toolchain/.local/pyboy-venv/bin/python"
"$replay_python" acceptance/undertaking-zoom-qa/trials/sprites/verify-candidate-obj.py \
  --project "$PWD" --rom "$candidate_rom" \
  --expected-sha256 "$candidate_rom_sha" --expected-noi-sha256 "$candidate_noi_sha" \
  --motion --out acceptance/undertaking-zoom-qa/candidate/sprites/native
```
