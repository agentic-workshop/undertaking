# Lens qualification on the first trial build

The [final cartridge check](../../qa/verified.json) repeats both rule settings on `4367a4aa`. The arrival checks and three-creature stack passed again. [See the final 3× capture](../../qa/arrival-3x.png).

At tick 400 in All Trials, an empty cart crossed the arc turret at mine site `(9,8)` in the 1× view. The cart in OAM slot 2 supplied brass RGB `(248,224,144)` at local pixel `(3,2)`. The turret in slot 5 supplied ice RGB `(232,248,240)` at the same pixel. The cart still covered the turret at tick 401 and moved to `(8,8)` at tick 402. The replay now lets freight clear the measured machine sites before making the dense comparison. [Original LCD capture](cart-over-arc-tick-400.png)

| PyBoy 2.9.0 build and rule mask | Dense scene tick | Fungus arrival tick | Paired scenes and bodies | Three-creature stack |
| --- | ---: | ---: | --- | --- |
| Stock | 400 | 450 | 9 scenes, 41 bodies | Tick 801, 10 objects per scanline |
| Trial Classic, 0 | 400 | 450 | 9 scenes, 41 bodies | Tick 801, 10 objects per scanline |
| All Trials, 31 | 402 | 450 | 9 scenes, 41 bodies | Tick 801, 10 objects per scanline |

Each paired comparison held the same simulation bytes and tick across the scale change. The fungus arrived alongside all eight measured machines. In All Trials, its ink measured 8 × 8 pixels at 1× and 22 × 21 at 3×. The arc turret measured 8 × 6 and 21 × 17 pixels in the same frames. The separate 3× stack retained complete fungus, vine, and ooze stamps. Every visible creature pixel matched the decoded OAM priority. The stock replay's pad timing, resulting snapshots, and capture hashes matched the pre-fix run. The All Trials camera suite also passed.

The initial trial ROM has SHA-256 `a22760eb5d23c5a8c5cb31676a92e7268996a2e83f1014707a6d96f5c82f6e89`. The stock ROM has SHA-256 `6de07564ae20804f8bd833fcb6365c115cd89cf8a468b8da2c53501bc9b44c74`. The [compressed reports](initial-qualification.tar.gz) retain the exact linked symbols and atlas hashes, pad timings, body measurements, and LCD capture hashes. They refer to these initial ROMs.

From the repository root, with Node and a Python environment that has PyBoy, replay the linked ROMs and their matching symbols in `mine/build/campaign` and `mine/build/campaign-trial`.

```sh
out=$(mktemp -d "${TMPDIR:-/tmp}/undertaking-lens.XXXXXXXX")
UNDERTAKING_TRIAL=1 python3 -B mine/campaign/qualify.py --out "$out/all" sprites camera
UNDERTAKING_TRIAL=1 python3 -B mine/campaign/sprite_test.py "$out/classic" --rules 0
UNDERTAKING_TRIAL=0 python3 -B mine/campaign/qualify.py --out "$out/stock" sprites
```

In the sprite outputs, `dense-1x.png`, `dense-3x.png`, `arrival-1x.png`, `arrival-3x.png`, and `crowd/stack.png` are the native 160 × 144 captures for the scenes above.
