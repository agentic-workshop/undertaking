# Signing and reviewing the terms

On the [new deed](choose.png), move Down to any rule. Right opens an illustrated explanation. A changes the choice and B returns to the deed. Move Up from the signature and pick **Clear all trials** to use the original economics. Return to the top line and press A to sign. On an imported file B clears the choices and keeps the terms open. The player must sign before proceeding. After signing, use **Start → Right → Review trial terms** in the House. This copy is read-only.

[Exchange bids](choose-1.png) · [Chapel dues](choose-2.png) · [Idle holdings](choose-3.png) · [Long seams](choose-4.png) · [East permits](choose-5.png)

## Nine Bells, deed 51A7

Both owners sign the Growth Note. The machine wreck, repair and first shift agree. The trial applies one recovery increase to the new working face. The slower crew rate begins after that pit sells its first load.

| Cold visit | Under the drills at shifts 0 → 1 → 4 | Ichor held | Ore sold during the three-shift order | House cash at shift 4 |
| --- | --- | --- | ---: | ---: |
| [Original rules](control.sav) | [46](control-ready.png) → [43](control-one.png) → [34](control-three.png) | 0 → 1 → 4 | 9 | $60 |
| [All trials](trial.sav) | [69](trial-ready.png) → [66](trial-one.png) → [60](trial-three.png) | 0 → 1 → 4 | 6 | $48 |

The [pad record](terms.json) covers 32 fresh signings, 32 imports and a cold boot of each new House plus the signed v5 reference. Each v6 restore uses the opposite preference in the driver. Each of the 160 signed clause checks returns to the same chapter without spending a shift, advancing the random state or marking dispatches read. The zero-mask House reproduces all 1,008 original prefix bytes and the entire original packed pit. Every import preserves both old claims. The [layout test](../../../mine/campaign/trial/terms_test.inc) adds review, cancellation, simultaneous input, the replay command and delivery of a warning.

Run after `make -C mine campaign-trial` with PyBoy 2.9.0 and Pillow.

```sh
out=$(mktemp -d)
python3 -B acceptance/undertaking-trials/charter/play.py --out "$out"
cmp "$out/terms.json" acceptance/undertaking-trials/charter/terms.json
```
