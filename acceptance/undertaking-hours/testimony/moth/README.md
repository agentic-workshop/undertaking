# Ada's testimony at Mount Orra

The Moth cases trace what happens when a second life carries a debt. Mara wears a dead daughter's face to pay her rent. Ansel claims her spinners' borrowed bodies as mill property. Tomas inherits a drowned man's name and work. Kit operates with his father's hands while he sleeps. The owner cuts a freight van's cocoons and follows the evidence to Ada, who spins with a hundred borrowed hands.

The native pad journey awards **Iris Plate**, **Brass Bobbin**, **Census Thimble**, **Night Lamp**, **Silk Receipt** and **Pearl Locket**. The Iris Plate releases two panes of Glass in Saint Orra. One exposes Tomas's face and the other goes into the Coil for his Seal. Corda's signed ferry roll and Archives I reduce the census fee from $5 to $1. The Night Lamp installs a white lamp gallery to defend Physic Row from Darkness.

The election reveals the Moth Queen. At Ash Chapel, one Tonic raises the crisis clock from 26 to 31 shifts. The owner signs a journal with Ada's evidence filed and both verdicts still open. Both branches cold-load that journal, read and cancel the proposed signature, then confirm and save.

| Ada's verdict | Terms | Standing at signature | Pearl Locket |
| --- | --- | --- | --- |
| Give Ada her own lamp | At Ash Chapel, $6 and one Glass. Ada can keep her own face in a willing body. | Ash Chapel 62 → 69, Cinder Club 46 → 41 | +3 resolve |
| Assign her face to the mill | At Saint Orra, $6 and one Seal. Ada remains divided among a hundred faces and the mill pays every hand her rate. | Ash Chapel 62 → 57, Cinder Club 46 → 54 | +2 resolve |

All three summit attempts open the gate at T29. The owner defies the Queen twice, losing 5 and then 3 resolve, and offers the Seal if they reach the third trial. Each attempt has the Queen's time and the required goods in reserve.

| Journal loaded for the rite | Moth Queen's first words | Start | Outcome |
| --- | --- | ---: | --- |
| Before the verdict | “One drop for the left wing.” | 8 resolve | Empty Chair at T28 with zero resolve. |
| Ada keeps her own lamp | “Ada keeps her own face now.” | 11 resolve | Ascendant at T27 with 3 resolve. |
| The mill takes her face | “A hundred hands in one locket.” | 10 resolve | Ascendant at T27 with 2 resolve. |

In both wins the privilege records as used when the rite begins. The last testimony retains the signed verdict. Compare `trial-1.png` in the three summit directories for the different openings, and `last-testimony.png` for each winning verdict in the closing ledger.

## Reproduction

From the repository root, use Python with PyBoy, the House of Hours ROM, and the matching `.noi` file beside it. Start with the `bell-evidence` journal from that ROM. The first two commands prepare it from the native opening if required.

```sh
rom=/path/to/undertaking.gbc
routes=/path/to/output

python3 -B acceptance/undertaking-hours/journeys/play.py "$routes" --rom "$rom" \
  --only deed --only commission --only leases --only petition \
  --only public --only public-credit --only public-office
python3 -B acceptance/undertaking-hours/testimony/inquest/play_inquest.py \
  "$routes" --rom "$rom" --only bell-evidence
python3 -B acceptance/undertaking-hours/testimony/moth/play_moth.py "$routes" --rom "$rom"
```

[play_moth.py](play_moth.py) saves pad inputs, native 160 × 144 captures and v7 journal images for seven routes. All seven passed on PyBoy 2.9.0 with candidate 09, ROM SHA-256 `2aee0694c6c21b2b1744412b5a5b05eceda72eddf9f735134c61f5a8d5c8d704`.

| Route | Journal loaded | Witness |
| --- | --- | --- |
| `moth-five-files` | `bell-evidence` | Five verdicts, the Iris Plate's Glass and Corda's census evidence |
| `moth-evidence` | `moth-five-files` | Ada's evidence, the fitted Night Lamp, the Queen's awakening and the Chapel offering |
| `moth-own-lamp`, `moth-mill` | `moth-evidence` | Opposite verdict receipts, six Treasury awards and saved Pearl Locket |
| `moth-ascendant`, `moth-ascendant-mill` | `moth-own-lamp`, `moth-mill` respectively | Forecast, three trials, Ascendant and the last testimony |
| `moth-gateless` | `moth-evidence` | The same opening defiance and Empty Chair at zero resolve |
