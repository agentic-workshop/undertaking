# ONO-168 · Rescue at Greyfriar

Deed 66D5 starts with all five trial rules and the Growth Note. Draw the opening surplus, run six shifts, post Inez Shaw at Greyfriar, pay $12 for two patrols, sign her East permit, and ride to Saint Orra. At shift 30 the House has $106 and receives a severity-5 lift report dated shift 28. The lift failed at shift 27. At shift 29 the report was still in transit and the desk gave no early warning. [Before delivery](evidence/departure/02-fault-in-transit.png) · [Desk warning](evidence/departure/03-warning.png) · [Dated report](evidence/departure/05-dated-report.png)

## Play from the warning

Load the [8 KiB battery save](evidence/warning.sav) in the battery-backed trial ROM. Continue the deed and press Select for the House desk.

- **Rescue.** Choose **Run the works**, then **At risk Greyfriar**. Turn right to the orders page, choose **Find on map**, press A on Greyfriar, and **Set out**. The ride arrives at shift 31. Open **Mine works**, then **Service & patrols**, and pay $13 for **Restore service**. The repair takes effect at shift 31. Run one shift at a time through shift 34 to see the completed permit under **Holdings** and Greyfriar's report. [One-shift ride](evidence/rescue/02-one-shift-ride.png) · [Service quote](evidence/rescue/03-local-service.png) · [Paid East permit](evidence/rescue/05-permit-executed.png)
- **Unattended.** Reload the same battery save. Stay in Saint Orra and run one shift at a time. Use **At risk Greyfriar** at shifts 32 and 33. Its orders page still shows the signed $23 permit and Shaw on file. Choose **Holdings**, then Greyfriar's report at shift 34. The delivered death notice clears the alert and changes the permit to **East permit needs review**. [Permit before the death dispatch](evidence/control/01-loss-in-transit.png) · [Permit after the dispatch](evidence/control/02-permit-needs-review.png) · [Night Post](evidence/control/03-delivered-loss.png)

| At shift 48 | Shaw | East permit | Greyfriar ore sold | House cash |
| --- | --- | --- | ---: | ---: |
| Ride and restore service | Alive and posted | Built at shift 34 for $23 | 99 | $173 |
| Stay in Saint Orra | Lost at shift 32, reported at shift 34 | Needs review | 53 | $106 |

The rescued owner stays at Greyfriar while the unattended owner stays in Saint Orra, so House cash also reflects local versus remote delivery. The road reaches Greyfriar one shift before the unattended loss on this deed. The cohort study covers the other deeds and longer return journeys. [Workload study](../../workload/README.md)

## Reproduce

Run from the repository root with PyBoy installed and the trial ROM and matching `.noi` in `mine/build/campaign-trial/`.

```sh
python3 -B acceptance/undertaking-trials/journeys/rescue/run.py \
  --output /tmp/greyfriar-rescue \
  --witness acceptance/undertaking-trials/journeys/rescue/evidence/warning.sav
```

The driver replays the opening, uses the native journal at shift 30, compares all 8,192 bytes with the supplied witness, and cold-boots both branches from those bytes. Every action is a pad input. Read-only assertions confirm death before delivery and verify that the permit stays signed and Shaw stays on file until the letter arrives. The proof records the ROM hash, pad frames, native LCD capture hashes, journal records, and measured state. [Proof file](evidence/proof.json)
