# ONO-121 · Restarting with Mr Quill

Run from the repository root after building the campaign. Use the same
Python environment as the campaign playtests, including PyBoy and Pillow.

```sh
python3 acceptance/undertaking-exchange/restart/check.py --out /tmp/quill-restart
(cd /tmp/quill-restart && sha256sum --check SHA256SUMS)
```

The default cartridge is `mine/build/campaign/undertaking.gbc`. To check
another battery build, add `--rom path/to/undertaking.gbc` with its matching
`.noi` beside it. The campaign test helpers also require a local build.
Use a separate output directory per build.

## What the player does

Sign deed `51A7`, stay at the mine and press **Start → New deed** before
the drum breaks. The pause menu bypasses the tutorial switch at the title.
The test plays four routes using controller input and observes which notes
appear and which lesson flags the cartridge stores.

| Route | Expected result |
| --- | --- |
| Guided, same seed | Back out of the confirmation, accept it again, and hear Quill introduce the deed afresh. |
| Guided, rerolled seed | Accept the proposed seed. Revisit both the deed and drill lessons, then ride to town. |
| Stopped | Press Start during the drill lesson to turn tips off. They stay off after restarting. |
| Unguided | Keep the title default. No lesson appears before or after restarting. |

The guided same-seed route takes a repair note, fits the drum and signs the
journal. A fresh emulator boots from that save, checks both title choices,
then resumes the pit. The signed record and read lessons must survive unchanged.

`restart.json` records the ROM, symbol and test hashes, input frames, seed
changes, lesson flags and journal record hashes. Each route also saves
160 × 144 screenshots. `SHA256SUMS` covers the report and those screenshots.
This checks emulated cartridge behavior. Physical Chromatic testing is separate.
