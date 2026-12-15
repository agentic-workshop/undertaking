# ONO-225 · Machinery, crew and threats in the same frame

House of Hours candidate 02 passed the native density replay on deed `51A7`. At tick 78 the 1× and 3× frames have identical simulation and world hashes. The registry holds all 24 machines, the drill and gallery tower have posted workers, and two giants, a regular fungus, a coal wagon and the reticle share the view. [Replay data](results.json) · [Native overview](crowd-1x.png) · [Native detail](crowd-3x.png)

| Check | Recorded result |
| --- | --- |
| Machine bodies | The overview verifies all 24 positions, including the yard boiler and crane. In detail, the headed rig and tower cuts survive behind the actors. The ore wagon changes the drill's lower lane while its staffed upper tiles remain present. |
| Visible crew | The foreground guards leave the posted western tower fully visible. Moving that hand to the rail tower changes three uncovered overview pixels at the first post. Both scales retain the posted rail tower after the drill's retirement compacts the registry. |
| Mixed threats | At 3× the renderer chooses complete narrow silhouettes using eight fungus pieces and seven ooze pieces. A normal fungus uses six pieces. The giant fungus advances one 24-pixel cell and overlaps the neighboring tower. The tower's body stays in the background. [Native step](giant-step-3x.png) |
| Camera bounds | The detail camera reaches origins 0 and 320. At the west edge the fungus's last four pixels clip at the right screen edge. At the east edge all three threats are off screen. Returning to overview retains the same tick, simulation and topology and restores the complete yard row. [West limit](pan-00-3x.png) · [East limit](pan-19-3x.png) · [Overview restored](return-1x.png) |
| Glyphs and allocation | All eight compact HUD fields decode and agree with the model in every captured frame. The test checks exact background pattern leases and that the field map leaves the reserved HUD patterns available. Every 3× lease count stays within 350 BG and 64 OBJ slots. |
| Retirement | The normal pad order removes the spent drill from the registry and frees its background cell on both scales. The 3× actor renderer uses the remaining giant ooze's 13-piece wide silhouette with the lower threat count. [Retired overview](after-sale-1x.png) · [Retired detail](after-sale-3x.png) |

The crowded pair uses 16 and 25 OAM objects, with peaks of seven and eight entries per scanline, respectively. All captures stay within 26 total objects and nine entries per scanline. The 3× crowd uses 152 BG tile leases and 22 visible OBJ tiles. Panning raises the observed BG maximum to 177, and retirement reaches 23 visible OBJ tiles. The lowest sampled stack pointer is `0xDEBE`. All settled captures report a zero camera fallback reason.

## Reproduce

Run with PyBoy 2.9 and Pillow. The replay reads the ROM, matching symbol table and generated atlas in the source tree's `build/campaign-hours` directory. An isolated ROM tree can point to its matching artwork with `--atlas PATH`.

```sh
python3 -B acceptance/undertaking-hours/density/replay.py \
  --mine mine --out /tmp/undertaking-density-replay
```

The candidate ROM hash is `eef7ce4a69220aec3b9f56cc071dd44d97395caa0c4bdd82c066a3b0ffdbe832`. The ledger includes the symbols hash, pad sequence, actual model states, native tile and OAM evidence, and full-frame PNG digests.

The replay boots on the pad and seeds the field till once to accelerate the setup. It builds and pays for each new placement and funds the hired hand through a normal withdrawal. It inserts three enemy records and one freight record to bring a rare simultaneous encounter into the test, then expires one enemy's wait timer to observe the cartridge's movement. It exhausts the starter seam before the normal pad retirement. The cartridge retains control of the display, the later simulation and all camera and personnel operations. These observations come from the native emulator.
