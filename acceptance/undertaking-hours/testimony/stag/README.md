# The Stag's right of passage

House of Hours v7 on deed `51A7`. An oath to the Hollow Stag gives the Moth Queen's throne to an ally. The investigation begins at Mrs Peel's fence. The same right of way runs through a widow's inheritance, a fatal railway order, a flooded lane, a stolen mile and the House's own bond. The owner signs the Drainage patent, commissions the Iron Depot line and wins ward votes to bring the last witness forward. Returning the missing mile cuts her fee from $6 to $3.

The Treasury records six awards. At Ash Chapel the **Tine of Black Oak** gives three leverage. At Iron Depot the **White Milepost** raises Engine Hall standing from 34 to 47. Both privileges remain marked as used on later cold boots. [Treasury after the final verdict](treasury.png)

| Verdict from the same saved case | Signed terms | What Saint Orra remembers |
| --- | --- | --- |
| Record a right to pass | $10 and one Seal. The House moves its fence and opens the old road. | Pit Union 90 → 99, Exchange Bank 50 → 42. The Bank records **Testimony heard**. [Verdict](right-of-way.png) |
| Buy the House a truce | $9 and one Seal. The House buys a winter lane and keeps its other fees. | Pit Union 90 → 83, Exchange Bank 50 → 58. The Bank records **Private bargain**. [Verdict](winter-truce.png) |

Both verdicts were reviewed, cancelled, reopened, signed and saved. The journals cold-booted with the distinct verdicts, standing and stores intact.

<details>
<summary>Mount Orra outcome spoilers</summary>

One filed vote disappears between the Chapel and the summit on all three branches. The Passing Ring raises starting resolve from seven to ten for the right of way and nine for the truce. The Moth Queen's opening address changes with the verdict. She says “The wet road remembers you” for the right of way and “Your door remembers the herd” for the truce. [Public trial](public-trial.png) · [Private trial](private-trial.png)

| Summit replay | Starting resolve | Answers | Result |
| --- | ---: | --- | --- |
| Right of way | 10 | Call a favour, defy, defy | Usurper with one resolve |
| Winter truce | 9 | Call a favour, defy, defy | Empty Chair at zero resolve |
| Verdict left unsigned | 7 | Call a favour, defy, defy | Empty Chair at zero resolve |
| Winter truce | 9 | Call a favour, defy, offer a Seal | Usurper with three resolve |

The three replays that defy twice take one, five and three damage and finish with 22 shifts left. On the win, the Stag gives the Queen a lamp in exile. The last testimony records that the signed finding reached the summit. [Usurper](usurper.png)

</details>

## Reproduction

Run from the repository root using Python and PyBoy. Keep the matching `.noi` next to the House of Hours ROM. Skip the first command if the chosen output folder already contains a verified `private-stocks` journal from that ROM.

```sh
rom=/path/to/undertaking.gbc
routes=/path/to/output

python3 -B acceptance/undertaking-hours/journeys/play.py "$routes" --rom "$rom" \
  --only deed --only commission --only leases --only petition \
  --only private --only private-credit --only private-office --only private-stocks
python3 -B acceptance/undertaking-hours/testimony/stag/play_stag.py "$routes" --rom "$rom"
```

[play_stag.py](play_stag.py) records 13 stages with timed pad inputs, native LCD captures, ROM and journal hashes, and v7 battery images. All campaign changes use controller input. Candidate 09 passed on PyBoy 2.9.0 with ROM SHA-256 `2aee0694c6c21b2b1744412b5a5b05eceda72eddf9f735134c61f5a8d5c8d704`. The four rites leave the signed journals byte-identical to their cold-boot sources.
