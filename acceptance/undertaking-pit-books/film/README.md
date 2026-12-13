# Why is Ichor falling?

[Watch Ichor](Ichor.mp4) · 49 seconds · Silent · Undertaking Pit Books `6de07564`

| Time | What to look for |
| --- | --- |
| 00:00–00:14.50 | At Nine Bells, one shift sells 3 ore and three more sell 9. Ore at drills goes 46 → 43 → 34 and warehouse Ichor goes 0 → 1 → 4. The dated statement covers shift 4 alone. |
| 00:14.50–00:24.50 | At dry Nine Bells, Physic Row is idle. Both receipts show zero ore sold and zero change in Ichor. The warehouse holds 5 throughout. |
| 00:24.50–00:30.75 | See the recipe and standing order at Physic Row during the preparation of the shift 23 journals. |
| 00:30.75–00:41 | Reopen shift 23 with Miss Finch on duty. The pit still sells zero ore. Finch uses one Ichor per shift and the warehouse goes 5 → 4 → 1. |
| 00:41–00:49 | One Tonic reaches the warehouse. The shift 27 account records two Tonics in a letter and one awaiting dispatch. The screen at the end shows the last report received, which is dated shift 24. |

The [edit record](Ichor.json) gives the frame ranges, source hashes, journal hashes and inserted reading pauses. The film cuts through routine navigation and runs the visible pages long enough to read. All LCD images were recorded in PyBoy, with no overlays or crop. Captions sit outside the 6× nearest-neighbour LCD. Dispatch quantities come from the [replayed workshop accounts](../orders/tonic/evidence.json). The recording covers emulator playback.

## Replay and verify

Use Python with PyBoy 2.9.0, Pillow 13.0.0 and NumPy, with FFmpeg 8.0.1 and ffprobe on `PATH`. The script uses Georgia, Georgia Italic and Arial Bold from macOS Supplemental Fonts. Supply `--fonts` with their directory on another system. The journal inputs and captured reference hashes are already in the repository.

```sh
film=acceptance/undertaking-pit-books/film
python3 -B "$film/cut.py" --out "$film" --verify
python3 -B "$film/cut.py" --out "$(mktemp -d)"
```

Verification replays the four controller tapes twice, once at recorded timing and once with idle waits after selected reference frames. Both runs match all 25 archived LCD captures and the resulting journals. The [decoder report](validation.json) checks every output frame, caption cues, square pixels, H.264 format and the video-only stream. The H.264 transfer is lossy.
