# Native speech object qualification

In both field lenses, bank 1 OBJ patterns 64–79 hold two alternating planes for speech bodies. Pattern 80 holds the tail. The 3× gameplay object cache uses patterns 0–63. Overview scenery uses its existing bank 0 patterns and can remain latched for a frame during a lens change.

The camera and field pacing replays check each displayed speech bubble as one unit. The body must occupy consecutive OAM entries and consecutive patterns in one plane, with its tail immediately following. The group must follow the gameplay objects and fit inside the lens's OAM allocation. The checks verify object attributes, the tail's orientation and attachment, and clearance from the edge of the field, dial and cash meter. Every occupied entry using the reserved range must belong to the same group. Hidden entries with Y equal to zero may retain prior tile indices.

The replays regenerate the authored atlas and match its tables to the linked ROM. They then compare each visible body and tail byte for byte against bank 1 VRAM. When the latched body and the renderer's WRAM caption select the same plane, the body must match the cached phrase ID. While DMA still holds the previous plane, the body must match a complete authored phrase. All visible objects continue to count toward the 40-object frame limit and the 10-object scanline limit. The strict pacing limits are 24 frames between simulation ticks and six frames to the first visible controller response.

## Reproduce

Run from the project root with PyBoy, Pillow and Node installed. Use the matching ROM, `.noi`, generated atlas and GBDK listing from `mine/build/campaign-hours` for the camera and raster replays. `REPLAY_OUT` is a writable directory for evidence.

```sh
export UNDERTAKING_HOURS=1 PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH="$PWD/mine/campaign:$PWD/mine/tools/replay"
mkdir -p "$REPLAY_OUT/camera"
python3 mine/campaign/camera_test.py "$REPLAY_OUT/camera"
python3 acceptance/undertaking-navigation/audit/raster/probe.py "$REPLAY_OUT/raster" --check
python3 acceptance/undertaking-navigation/warnings/pacing.py \
  --rom mine/build/campaign-hours/undertaking.gbc --mine-source mine \
  --out "$REPLAY_OUT/pacing" --suite all --strict
python3 acceptance/undertaking-hours/qualification/pacing/replay.py \
  --rom acceptance/undertaking-hours/release/undertaking.gbc \
  --out "$REPLAY_OUT/legacy" --suite typical --strict
```

The pacing `trace.json.gz` records the OAM slots used by speech on each sampled frame with a bubble. `results.json` records timing exceptions and the hashes of the replayed ROM and symbols. Camera reports count the verified speech frames and entries per route.

## Regression checks

With PyBoy 2.9.0, ROM `3ef32835` passed speech validation on 2,146 frames across the full field pacing suite, including 1,077 in overview and 1,069 in detail. The same strict run caught a nine-frame overview camera response, two 25-frame detail simulation intervals while steady, and two 26-frame detail intervals while moving the camera, all in mixed threats. The earlier published Hours ROM `86c5c497` passed all five strict opening cases via the legacy replay.

ROM `4fe5cc94` passed all three camera and raster routes and matched 124 simulation ticks across the camera routes. The camera replay checked 3,509 frames with visible speech. The field pacing replay checked 998, with every controller response within six frames and every detail tick within 24 frames. It recorded one 25-frame overview interval during the mixed-threat camera route, from frame 26,953 to 26,978. Speech was absent throughout that interval.

An isolated fixture accepted the current and previous DMA planes. It rejected a changed bank flag or palette, a gap in body spacing, a wrong tail tile, an occupied trailing gameplay entry, and mutations to body bytes, tail bytes or the staged phrase ID.
