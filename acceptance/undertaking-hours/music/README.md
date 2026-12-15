# ONO-199 · House of Hours score

The score extends the six-note cage bell from *Six Tolls for Saint Orra*. The House takes the notes in two breaths. The streets keep their 3+3+2 step as workshops and new wards bring in denser counterpoint and percussion. The Casebook leaves space between questions. The Bell Below uses long pedals and exposed fifths, the Hollow Stag uses a hoofbeat with a running answer, and the Moth Queen passes notes between thin pulses. Reading an anonymous shrine keeps the deed's Sleeper secret. The full arrangements enter at the awakening, in a public case with evidence, or when the player selects a named patron.

Below ground, the winding drum keeps its place and the wave channel grows stronger. A lift failure, arrears or a creature brings in the mine alarm. Book cues and both field lenses use the same mute preference. A signature or refusal keeps its answering pulse through a cursor movement. The score uses two pulses, one wave channel and noise, centred for the speaker. The successful and failed finale cadences finish once, then release.

## Evidence

- [Listening medley](house-of-hours.mp3) contains emulator PCM. The excerpt starts and mix measurements are in [fixture results](fixture.json). The medley uses one side of the centred mix, a 20 Hz high-pass filter, one gain setting and short fades between excerpts.
- [Native fixture](fixture.c) compiles the actual score in ROM bank 120 and observes the existing clock and active part. [Recorder](record.py) verifies four-channel use, city promotion at the next step, the 15-frame field clock, underground bass, the quiet shrine, the three revealed powers, receipt priority, mute and re-entry, and 120 silent frames after all four endings. It also compares the v5 and v6 score objects byte for byte against the earlier source.
- [Cartridge pad replay](cartridge.py) opens the House and Casebook, listens on the surface in 1× and underground in 3×, and confirms both paused tails fall silent with the simulation clock held. It mutes through the Guide, revisits both lenses, and restores sound. [Cartridge results](cartridge.json) retain the pad frames and PCM measurements. The ROM was relinked in scratch with the current score and the 155 other objects from the previous qualified Hours link.

Physical handheld speaker balance and room loudness remain unmeasured.

## Reproduce

Run from the repository root with PyBoy 2.9, NumPy and the installed GBDK compiler. The fixture builds in the scratch directory. The cartridge replay takes an already linked Hours ROM and its adjacent symbol file.

```sh
mkdir -p /tmp/hours-audio
python3 -B acceptance/undertaking-hours/music/record.py /tmp/hours-audio \
  --lcc "$HOME/Library/Application Support/modretro-chromatic/toolchain/.local/gbdk/bin/lcc" \
  > /tmp/hours-audio/fixture.json
python3 -B acceptance/undertaking-hours/music/cartridge.py \
  mine/build/campaign-hours/undertaking.gbc /tmp/hours-audio/pad \
  > /tmp/hours-audio/cartridge.json
ffmpeg -i /tmp/hours-audio/hours-score.wav -c:a libmp3lame -b:a 64k \
  /tmp/hours-audio/house-of-hours.mp3
```
