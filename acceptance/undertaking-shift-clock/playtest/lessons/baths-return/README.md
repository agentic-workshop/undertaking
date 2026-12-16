# Return from Vesna Baths

From either receipt on page 126 of *Your First Shift*, choose **Continue**, then **Regional map**. At **Vesna Baths** (G08), press **Down** once. Check for **Nine Bells** (H08) and press **A**. Check **Trip 1 shift, Arrive 5**, then choose **Set out**.

At Nine Bells, return to page 17, **Build a second drill**, and continue with your current House at Shift 5. Page 17 leads to the ore drill on page 18 or the coal survey on page 29. The worked balances on those pages use the original lesson start.

Both replays start from **A spare hand**, deed 51A7, Shift 2, on Clock Edition `546c5bca`. Both arrive at Shift 5 with four sacks of coal, down from six at departure. The pit till shows $28. No extra prompt or error appears between the receipt and arrival. The original signed Shift 2 journal is unchanged.

| Visit | House cash | Ichor | Tonic | Notes |
| --- | ---: | ---: | ---: | ---: |
| Public filing | $51 | 7 | 0 | 1 |
| Private deal | $37 | 5 | 1 | 0 |

Run from the repository root with PyBoy 2.9.0. The verifier uses the release ROM and adjacent linked symbols, reuses the [Vesna settlement replay](../vesna.py) and compares its readings with [observed.json](observed.json). Add `--rom` to supply a separate copy of the same build.

```sh
python3 -B acceptance/undertaking-shift-clock/playtest/lessons/baths-return/replay.py \
  --out /path/to/baths-return-check
```
