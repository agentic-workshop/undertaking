# Underground encounter film

Run from the repository root with PyBoy and Pillow. Supply the linked Undertaking cartridge and its adjacent `.noi` symbol file.

```sh
python -B acceptance/undertaking-navigation/response/film/capture.py \
  --rom /path/to/undertaking.gbc \
  --out /tmp/undertaking-film
```

The script reuses the [integration replay](../integration/README.md) to open the gallery with one hand posted to its drill and one hired hand idle. It stages the rank V discipline fixture and the six-HP attacking fungus from that replay. The clip opens on the working hand's routine speech. It leaves the native simulation running through the encounter and ends after the hand returns to the drill and finishes the recovery line.

`encounter.gif` loops the full 160 × 144 Game Boy Color LCD at 480 × 432 using nearest-neighbour scaling. The script samples every LCD frame in order and combines consecutive pixel-identical images into timed holds. GIF delays use centiseconds with a 20 ms minimum for short holds. The script checks that changes stay within one LCD frame of their original timing, then decodes the GIF to verify every image and delay. `report.json` records the ROM, symbol, journal and GIF hashes, emulator version, display timings, visible speech and frame numbers for encounter events.

## Before the Fungus

The film with sound opens a cold [Before the Fungus practice save](../practice/README.md), enters the mine with the pad, and records the natural encounter at 3×. It ends on the drill's Info card after the hand returns and cuts new ore. The capture requires PyBoy, NumPy, `ffprobe` and `ffmpeg` with `libx264` and AAC encoders.

```sh
python -B acceptance/undertaking-navigation/response/film/natural.py \
  --rom /path/to/undertaking.gbc \
  --save /path/to/before-the-fungus.sav \
  --out /tmp/undertaking-natural-film
```

Omit `--save` to sign the practice journal through the cartridge's own menus before reopening it. `before-the-fungus.mp4` contains a continuous 960 × 864 nearest-neighbour view at the LCD's native cadence and stereo AAC from PyBoy's APU samples. The script verifies the timestamps of every video frame and checks that the decoded audio aligns with the source PCM. Its `report.json` binds the movie to the linked ROM and practice save and records encounter events in both game ticks and movie frames.
