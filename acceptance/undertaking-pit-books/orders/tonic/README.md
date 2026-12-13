# Where the Ichor went

At dry Nine Bells, a staffed Physic Row used one Salt and one Ichor per shift to make Tonic. The mine sold zero ore. The fall in warehouse Ichor came from the standing order.

Both routes cold-load at shift 23 with **$541, zero ore at the drills, five Salt, five Ichor and no Tonic**. They run one shift from the mine page, then three from the House shift desk.

| Order | Physic Row staffed | Physic Row vacant |
| --- | --- | --- |
| One shift, ending at 24 | [Sold 0, Ichor −1](staffed/after-one.png). Held 4. | [Sold 0, Ichor +0](unstaffed/after-one.png). Held 5. |
| Three more shifts, ending at 27 | [Sold 0 ore, Ichor −3](staffed/after-three.png). Held 1. | [Sold 0 ore, Ichor +0](unstaffed/after-three.png). Held 5. |

At shift 27, the staffed [warehouse held one Salt and one Ichor](staffed/warehouse-raw.png), and [one Tonic had arrived](staffed/warehouse-products.png). The [Physic Row report](staffed/physic-row-report.png) recorded production. Two Tonics were in its outgoing letter and one was still awaiting dispatch, accounting for all four batches. The vacant route held five Salt and five Ichor and made zero Tonics. The staffed route paid $4 in workshop fees over the four shifts.

## Signed journals

The [shift 22 journal](../../../undertaking-balance/pad/visits/shift-22.sav) came from the earlier controller playthrough. It already owned Physic Row and Nine Bells was dry. In town, I paused optional tips, bought five Salt and five Ichor, hired Miss Finch, raised Physic Row to grade two and bought patrols. The patrols kept the ward open through the test in both runs. I set the [standing order](prepare/standing-order.png) and recalled Finch, so the order stayed idle on the one-shift trip back to Nine Bells.

I signed [shift-23.sav](shift-23.sav) at the mine. I then cold-loaded that file, used the House Officers roster to [reappoint Miss Finch remotely](appoint/appointed.png), and signed [shift-23-staffed.sav](shift-23-staffed.sav) at the same shift. The appointment advanced no time and changed no stock or cash. The staffed and vacant routes each cold-loaded their signed journal. Saving, purchasing, travel, staffing and shift orders all used the cartridge controls.

## Replay

From the repository root with PyBoy 2.9.0 and Pillow, use the candidate ROM at `mine/build/campaign/undertaking.gbc`.

```sh
python3 -B acceptance/undertaking-pit-books/orders/tonic/replay.py --out "$(mktemp -d)"
```

The [structured evidence](evidence.json) records the cartridge hash, journal slots, visible rows, stock, production and dispatch balances. The emulator reads those balances for assertions. The [preparation](prepare/pad.tsv), [appointment](appoint/pad.tsv), [staffed](staffed/pad.tsv) and [vacant](unstaffed/pad.tsv) tapes record buttons by emulator frame, with a four-frame hold for each press. Both test runs preserve their input journals byte for byte.
