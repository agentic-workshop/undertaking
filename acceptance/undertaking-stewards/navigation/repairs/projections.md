# Build 002 Plans and Orders replay

All 12 native replays opened the expected holding and found the reciprocal choice absent after following the recorded forward link. The Plans arrivals exposed two tabs, One project and Standing. Both were checked. Short B restored the caller's page, holding, tab, selection, choice table and bookmark stack. Cash, shift, quarter and the other recorded campaign fields were unchanged.

| Warning | Checkpoint | Holding | Source route | Both directions |
| --- | --- | --- | --- | --- |
| `289653cf2a4f949dfc04dc` | Staff | Red Abbey | Literal | Reciprocal choice absent |
| `333996b1db1d23fddbb9a3` | Early | Nine Bells | Literal | Reciprocal choice absent |
| `65d49b406c82fcfdf27dbd` | Civic | Nine Bells | Literal | Reciprocal choice absent |
| `86b597ebcf817374cec9d0` | Civic | Red Abbey | Literal | Reciprocal choice absent |
| `a82980d0a1655e83861d04` | Early | Nine Bells | Annotated | Reciprocal choice absent |
| `d2fcf3acfcaa765ace2b29` | Civic | Nine Bells | Annotated | Reciprocal choice absent |

The model warnings combine transitions from separate visits. The four literal findings preserve bookmark contexts for both directions. The two annotated findings identify choices by caption. The replay resolves those captions with real cursor inputs and records the resulting bookmarks. Their archived destination choice tables are from representative visits and cannot establish the choices offered on these arrivals. The replay covers these 12 starts on three journals and leaves the candidate model verdict intact.

Run with Python and PyBoy from the repository root. `QA` is the Build 002 evidence folder with the cartridge, adjacent `.noi`, compiled model and source reports.

```sh
python3 -B acceptance/undertaking-stewards/navigation/repairs/projections.py \
  --model "$QA/proof/candidate.json" --rom "$QA/undertaking.gbc" --out "$OUT"
```

The command writes `report.json` and LCD captures to `OUT`. The report records input hashes, actual button presses, arrival choices and the restored caller. A failed replay or a witnessed forward round trip gives a nonzero exit status.
