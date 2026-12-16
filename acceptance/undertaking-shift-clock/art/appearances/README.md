# The Well and the founding cast in play

ONO-247, Clock Edition `546c5bca`. Two cold boots of deed 51A7 reached six portrait screens using the pad. The first met the Beneficiary at the Well before signing a credit agreement or repairing the lift. The opening clock already reads shift 0. The second repaired the lift, opened the campaign and rode to Ash Chapel. The same porcelain mask appears there with the clock at shift 1.

![The Beneficiary's mask and clock in the opening Well](well-mask-7.png) ![The same portrait and clock at Ash Chapel](ash-chapel-mask-7.png)

Every one of the 230 sampled Well and Chapel frames matched its decoded RGB555 art state and the appropriate clock face. The replay saw all eight combinations at both locations. Relative to the [base](well-mask-0.png), the [eye sockets](well-mask-1.png) change 24 pixels, the [jade tears](well-mask-2.png) change 18, and the [peripheral glints](well-mask-4.png) change four. The mask's tilted silhouette, firing crack and copper moths remain visible through the pulse. The [Chapel base](ash-chapel-mask-0.png) shows the full portrait in its other dialogue.

The same opening run visited [Inez Shaw](inez-shaw-mask-0.png) at the deed, [Lady Vale](lady-vale-mask-0.png) at the bank, [Mr Bell](mr-bell-mask-0.png) at the club and [Herr Kessel](herr-kessel-mask-0.png) at the station. Each portrait produced its expected animation states and held shift 0. Eight frames during Mr Bell's background changes showed the previous complete art state as the animation state advanced. The dial matched on every frame.

The PNGs are unscaled 160 × 144 LCD captures. The [report](report.json) records the pad inputs, frame numbers, mask counts, changed-pixel bounds and hashes. The replay compares the top 160 × 80 pixels with decoded source art and replaces the reserved 24 × 24 region with the expected clock face for the comparison. It also checks the nine clock tile IDs and their attributes. The [Well source checks](../well/validation.json) and [founder plate checks](../restoration/validation.json) record the underlying tile and animation budgets.

## Reproduce

Run from the repository root with Node and Python with PyBoy and Pillow installed. The witness used Node 25.9.0, PyBoy 2.9.0 and Pillow 13.0.0. The ROM and adjacent `.noi` file are in the Clock Edition release folder.

```sh
edition=acceptance/undertaking-shift-clock
proof=$(mktemp -d)
python3 "$edition/art/appearances/replay.py" \
  --rom "$edition/release/undertaking.gbc" --out "$proof"
cmp "$proof/report.json" "$edition/art/appearances/report.json"
```
