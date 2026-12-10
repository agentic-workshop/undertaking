# ONO-022 Native strata, fauna and settlement review

Run the art exporter check and the focused native feature replay on the same inputs. The ordinary test suite includes the seeded renderer fixture and the settlement fixture.

```sh
python3 mine/tools/art/export.py --check
python3 mine/tools/art/settlement.py --check
make -C mine coverage
make -C mine rom
rom_sha=$(shasum -a 256 mine/build/ono-sendai-mine.gbc | cut -d ' ' -f 1)
"$replay_python" mine/tools/replay/enrichment.py \
  --rom mine/build/ono-sendai-mine.gbc --expected-sha256 "$rom_sha" \
  --out mine/build/playtest/art --feature living-strata
```

Set `replay_python` to the PyBoy environment used by `mine/Makefile` or its local equivalent. The feature replay only presses controller buttons and reads memory, video and the input timeline. Its independent replay reconstructs native images from recorded controller inputs. The host renderer uses the same asset tables and applies the CGB tile and palette uploads to a mock screen. The host coverage report measures production C across all instrumented fixtures.

## Native findings

The verified CGB cartridge SHA-256 begins `bfeb1cae`. It contains 64 KiB of MBC5 ROM with no external save RAM. The ONO-022 replay recorded 17 settled checkpoints and 25 exact 160 × 144 LCD captures. Its independent input replay matched the captured frames. [Feature results](../features/living-strata/feature-results.json) · [Contact sheet](../features/living-strata/native-contact-sheet.png) · [Independent replay](../features/living-strata/independent-input-verification.json)

- `51A7`, `51A8`, then `51A7` produced three field captures at tick zero. Both `51A7` starts matched the sampled tile map, attributes, pixels and geology. `51A8` shifted the soil patterns and bedding course and preserved starter infrastructure. Scrolling to offset 48 and returning restored the same material signature.
- The paired rook and bat silhouettes changed inside their assigned cells. Three plume frames animated above the working boiler. An intact and fuelled boiler stopped drawing its plume when idle. An opened panel held the clock and covered the bat, and cancellation restored its original phase. The native working-gallery frame retained active freight, selection and the fixed HUD.
- The surface passed the timed ridge offset, daylight cycle, staged settlement and paid boiler changes. Camp, workshop and town each had a native capture. The shaft cable reached the cage at rows 5 and 8. The foreground stayed fixed as the ridge moved at half the camera step, and the changing sky did not recolour the underground.
- The separate full-load replay reached 24 machines, three live enemies and loaded carts and lift. It measured a p95 simulation interval of 18 LCD frames across 50 fully loaded samples, and at most five frames for visible cursor motion across 24 loaded trials. The panel first changed pixels at frame three, finished revealing at frame 12 and restored the field in six, with cargo, ledger and outer field pixels preserved. Two field restarts first changed pixels at frame six and completed at frames 14 and 13. [Full-load stress](../stress/stress-results.json) · [Controller timings](../integration/native-replay.json)
- Full-load OAM peaked at 18 entries per frame and 10 on one scanline. GBDK wrote 2,324 sampled background-map bytes and 7,056 sampled tile-pattern bytes outside LCD mode 3. The link left 288 bytes free in fixed WRAM. The sampled low stack pointer was `0xDF8B`, leaving 3,979 bytes to the bank boundary. [Memory and timing](../stress/stress-results.json)

The live atlas contains 103 ordinary BG patterns and 55 OBJ patterns, including the mineral, rail and defence appendices. The original 50 ledger glyphs and obsolete lookup tables were removed from the ROM payload. Each cycle of the four bedding cells passes an exact edge-pixel match in the exporter. The separate settlement atlas has 136 camp, 133 workshop and 139 town patterns. [Field source](../../../mine/assets/enrichment-terrain.txt) · [Settlement design](../../../references/enrichment/settlement.md)

The exact frozen source passed 3,468 of 3,503 executable lines (99.00%) and 2,412 of 2,592 branch outcomes (93.06%). The renderer and settlement output, host fixture receipts, and input hashes appear in the same archive. [Coverage gate](../coverage/gate.json) · [Measurement summary](../coverage/summary.txt) · [Independent cartridge build](../integration/rom-identity.json)
