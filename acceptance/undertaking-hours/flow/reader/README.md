# ONO-202 Illustrated Codex position rail

The Hours illustrated reader uses the same brass position marker as the House sheets. A multi-leaf record draws it at x=156–158 below the heading and folio, or below the captions on a specimen leaf. The folio still gives the exact count. The specimen caption “Threats” remains visible through x=156, immediately above the rail on the Crew leaf.

| Native LCD | Witness |
| --- | --- |
| [Contents, first leaf](contents-1.png) and [second leaf](contents-2.png) | The marker moves from the top of the rail to the bottom. |
| [Crew, first leaf](crew-1.png) | The rail starts below the widest caption. |
| [Exchange Bank, first leaf](bank-1.png) | The portrait, headings and body retain their positions. |
| [Journal Manual, second leaf](manual-2.png) | The original sheet-width rail and visible text match the Hours baseline pixel for pixel. |

The PyBoy replay checked all 323 public leaves across 141 records, including 292 leaves with rails and 31 single leaves. It checked the actual lettering, pointer, rail, 20 banner and portrait illustrations, and 22 specimen plates. Drill and Threats passed both animation phases. A Journal fixture enabled the earned text for all six conditional leaves. It also checked that Up returns to the previous leaf's last choice, that Back retraces during an illustration upload, and that the Journal restores its source selection. The Journal's contextual `[i]` Manual returned to the selected row and matched the baseline LCD before and after the illustrated visit. [Replay source](replay.py) · [Result and ROM identities](replay.json)

## Build and compare

Use two scratch copies of the source with separate build directories. Keep the unmodified reader and display in the baseline copy. Each copy also needs the build's two sibling inputs, `references/undertaking-zoom-state-machine.md` and `acceptance/undertaking-hours/link/verify.py`.

```sh
export GBDK_HOME="/Users/bellerophon/Library/Application Support/modretro-chromatic/toolchain/.local/gbdk"
make -j5 -C "$BASELINE_MINE" campaign-hours-check
make -j5 -C "$CANDIDATE_MINE" campaign-hours-check
"$PYTHON" -B acceptance/undertaking-hours/flow/reader/replay.py \
    --mine "$CANDIDATE_MINE" \
    --baseline "$BASELINE_MINE/build/campaign-hours/undertaking.gbc" "$PROOF_DIR"
make -j5 -C "$CANDIDATE_MINE" campaign
make -j5 -C "$CANDIDATE_MINE" TRIAL=1 campaign
cmp acceptance/undertaking-pit-books/release/6de07564/undertaking.gbc \
    "$CANDIDATE_MINE/build/campaign/undertaking.gbc"
cmp acceptance/undertaking-trials/release/Undertaking-Trials-4367a4aa.gbc \
    "$CANDIDATE_MINE/build/campaign-trial/undertaking.gbc"
```

GBDK 4.5.0 and PyBoy 2.9.0 passed these checks. Both rebuilt control ROMs matched their signed archives byte for byte. The Hours link checked 158 objects and 1,587 cross-bank calls. Fixed ROM stayed at 15,741 bytes. Reader bank 19 held 3,950 bytes, leaving 12,434. Display bank 20 held 11,248 bytes, leaving 5,136. The Hours catalogue, plate object and controller object matched the original Hours build.
