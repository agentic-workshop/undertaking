# Mine encounter comparison

ROM SHA-256 `49d1a0f7c05f2cb5da0dceb700c09ce6f79b9df1a07854e83335e97f4e901b24`.

| Case | Kill tick | Drill HP lost | Defence and return ticks | Ore extracted | Wages | Slowest active tick |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| quiet-1x | None | 0 | 0 | 12 | $16 | 18 LCD frames |
| vacant-1x | None | 12 | 0 | 0 | $16 | 17 LCD frames |
| tower-1x | 28 | 4 | 0 | 0 | $16 | 17 LCD frames |
| rank-0-1x | 63 | 10 | 65 | 4 | $16 | 18 LCD frames |
| rank-5-1x | 38 | 6 | 40 | 6 | $16 | 18 LCD frames |
| busy-1x | 23 | 4 | 58 | 4 | $16 | 20 LCD frames |
| rank-1-1x | 58 | 10 | 60 | 4 | $16 | 18 LCD frames |
| rank-2-1x | 53 | 8 | 55 | 6 | $16 | 18 LCD frames |
| rank-3-1x | 48 | 8 | 50 | 6 | $16 | 18 LCD frames |
| rank-4-1x | 43 | 8 | 45 | 6 | $16 | 18 LCD frames |
| unpaid-1x | None | 12 | 0 | 0 | $0 | 18 LCD frames |
| quiet-3x | None | 0 | 0 | 12 | $16 | 19 LCD frames |
| vacant-3x | None | 12 | 0 | 0 | $16 | 18 LCD frames |
| tower-3x | 28 | 4 | 0 | 0 | $16 | 18 LCD frames |
| rank-0-3x | 63 | 10 | 65 | 4 | $16 | 18 LCD frames |
| rank-5-3x | 38 | 6 | 40 | 6 | $16 | 18 LCD frames |
| busy-3x | 23 | 4 | 58 | 4 | $16 | 21 LCD frames |

Kill ticks are measured from the first observed trial tick. The busy cases also exercise a pause and the Bestiary.
The tower-only lane assigns the posted hand to the tower, so the empty drill produces no ore.
