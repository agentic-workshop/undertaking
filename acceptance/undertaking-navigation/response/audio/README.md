# Field contact audio

Supply the linked Hours ROM and its adjacent `.noi` file. The replay uses PyBoy, NumPy and Pillow.

```sh
python -B acceptance/undertaking-navigation/response/audio/replay.py \
  --rom mine/build/campaign-hours/undertaking.gbc \
  --out /tmp/undertaking-contact-audio
```

The replay stages combat windups and lets the native simulation resolve every contact. It counts noise-channel triggers directly at the APU write and records sampled cartridge audio. In both lenses it checks for a short, brighter hand accent and a deeper plant accent at the expected damage ticks. Three simultaneous plant hits and a hand hit share one plant accent. Opening a live creature's inspection, returning to the mine and letting the impact animation finish leave that trigger count unchanged. The replay also measures the live shift bell around the shared contact and verifies silent audio during pause and when the player has muted the game.

`report.json` identifies the ROM and samples, with per-tick LCD frame counts for both lenses. The WAV excerpts include the accompanying score as heard in the game. The [encounter integration replay](../integration/replay.py) exercises the full 24-frame field budget, including crowded scenes.
