# ONO-050 sprite composition trial

The bounded trial publishes one complete full or compact OBJ stamp per gameplay entity. It passed the normal pad replay, the host coverage gate, and the crowded cadence, panel, HUD, OAM, WRAM and VRAM checks. One of 24 crowded vertical-pan trials first responded in seven LCD frames against a limit of six. The trial remains unqualified. Production source, the playable build and Player 01 retain the baseline.

## Normal play and coverage

The trial starts each frame by reserving the existing compact cues in their original order. In a field with up to four base cues besides the reticle, it tries a complete full stamp before presenting the frame. A failed reservation retains the complete compact stamp. Busier fields keep their compact cues. Ambient refreshes reuse the selected gameplay stamps. The four-cue limit is a trial setting. An object can change representation at a simulation or camera rebuild if the scene crosses that limit.

The verified ROM is `cb1a474764a775f2e375eacfef1e92ca79d043a8485cbc4523e1b34e5398cb5a` with symbol SHA-256 `8e93ab101b02f8b14f97e4a6f8d4fa76a88ed13acc8b19eca37e8a9552f10642`. The source starts from the frozen Player 01 archive for `18b33391…`.

The normal pad replay passed 35 captures and 33 settled checkpoints on a cold replay. A separate public-pad route inspected 266 consecutive native LCD frames and 1,123 gameplay stamp observations. It found 483 full stamps, 640 compact stamps, zero partial or mixed stamps and zero representation changes between consecutive frames in the same simulation tick. All 192 expected lift cage pixels matched the captured shaft frame at tick 4. The three economy routes matched 957 ticks, 55 checkpoints and 42 transactions per route. The fallback diagnostic recovered the same site in 16 frames and completed a healthy 3× retry in 21. The host tests verified actual atlas pattern bytes, ambient reuse, panel masking and crowded fallback. Production coverage reached 5,378 of 5,478 executable lines (98.17%) and 3,543 of 3,934 branch outcomes (90.06%). [Native shaft](shaft-complete.png) · [Crowded detail](crowded-compact.png) · [Measured results](results.json)

## Crowded timing

| Native 3× gate | Limit | Player 01 baseline | Full admission trial | Bounded trial |
| --- | ---: | ---: | ---: | ---: |
| In-view first response | 6 | 6 | 9 | 6 |
| Horizontal pan first response | 6 | 6 | 13 | 6 |
| Horizontal pan settlement | 8 | 7 | 14 | 7 |
| Vertical pan first response | 6 | 6 | 13 | **7** |
| Vertical pan settlement | 8 | 8 | 14 | 8 |
| Simultaneous workload tick p95 | 24 | 21 | 23 | 19 |

The full admission trial tried all cues before publication. The bounded trial preserved the six-frame response in 71 of 72 crowded detail trials. A second micro-optimization reproduced the same vertical phase-24 miss. The separate ground-layer drill duplication remains visible because both a complete background drill and an OBJ drill contribute pixels. ONO-052 tracks that artwork. [Timed trial results](results.json) · [Baseline qualification](../../../undertaking-zoom/qualification/README.md)

## Reproduce

From the project root, build the patch in an isolated extraction. The patch is compatible with the frozen source and changes three renderer source files and one host fixture.

```sh
project="$PWD"
trial="$project/acceptance/undertaking-zoom-qa/trials/sprites"
bundle="$project/acceptance/undertaking-zoom/source-18b33391c2844767f9f2797799ba3c5711c41ed2264173a4fbb9829c2f7debc1.tar.gz"
quick_dir=$(mktemp -d /private/tmp/ono-050-replay.XXXXXX)
tar -xf "$bundle" -C "$quick_dir"
(cd "$quick_dir" && git apply "$trial/bounded.patch")
make -C "$quick_dir/mine" -j8 rom zoom-render-check
make -C "$quick_dir/mine" coverage
replay_python="$HOME/Library/Application Support/modretro-chromatic/toolchain/.local/pyboy-venv/bin/python"
"$replay_python" "$trial/verify-candidate-obj.py" --project "$project" \
  --rom "$quick_dir/mine/build/ono-sendai-mine.gbc" --out "$quick_dir/obj"
make -C "$quick_dir/mine" zoom-playtest
```

The crowded replay should report the phase-24 miss. The native evidence in this directory uses PyBoy.
