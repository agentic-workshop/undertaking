# Appeals before the awakening

These journeys sign and reopen six hearings in three native journals. All six take place before the crisis. Each route opens the sealed hearing through the Court of Appeal, follows its supporting file, and takes the first testimony that admits the witness. The House travels to the hearing, reads and cancels the other order, signs its chosen order, and saves with Start. A fresh emulator boots from the cartridge journal and checks the same ruling and terms with a read-only pad route.

| Hearing | Journal loaded | Supporting testimony | Signed order | Shift |
| --- | --- | --- | --- | ---: |
| Forty Blank Keys | `bell-private` | Price the empty leases in Keys for Bare Rock | Commute for $7. Receive one Coil. Eda audits the keys. | 54 |
| The Gaoler's Milk | `stag-sluice` | Count the wet fares in The Standing Fare | Commute for $4. Receive two Salt. Mrs Peel's son works in the chapel dairy. | 63 |
| The Snow Watch | `court-keys` | Read the discharge bills in The Dust Register | Uphold for $7. Receive two Cinder. Vale rings until the thaw. | 57 |
| The Sluice Boundary | `court-milk` | Weigh both pits' samples in The Weight of a Name | Uphold for $6. Receive two Salt. Reed sits out the term. | 67 |
| The Van on the Shelf | `moth-five-files` | Take the driver's word in Droz's Third Signal | Uphold for $7. Receive two Coil. Elin keeps the watch until spring. | 101 |
| Beds Above the Mist | `court-snow` | Buy Vesna an audience in The Hush Pipe | Commute for $8. Receive two Tonic. Brant makes beds in the village. | 70 |

The Gaoler's Milk is signed in the fourth quarter. The next shift adds $1 to the purse while the receipt retains the $4 fee and two Salt award. The Snow Watch starts from the private verdict on Strix's Spare Hour. Afterward the House finishes The Dust Register by endowing a quiet ward. That verdict makes the fever roll available to the lamp girls in Beds Above the Mist.

For the Upper Survey House, the Court's Heights tab points to Mount Orra. At the mountain, **Survey House hearings** leads directly to Heights. B returns to the same choice on the arrival card. The route checks that the round trip leaves the House unchanged and that rereading a filed order leaves the cartridge image byte-for-byte identical.

In candidate 10, the player could travel to Mount Orra before the election even though the atlas and journey card said the old road was barred. The arrival card sent the player back through the House desk to reopen the Court. Candidate 11 gives the atlas and journey card separate information about the open Survey House and the closed summit, and adds the direct entrance. [Candidate 10 atlas](prior-atlas.png), [journey card](prior-ride.png), [arrival card](prior-arrival.png).

## Reproduce

Run from the repository root with Python, PyBoy, the Hours ROM, and its matching `.noi` file. The first four commands produce the three parent journals from pad input if they are missing. Use the same ROM and output directory throughout.

```sh
base=acceptance/undertaking-hours
rom=/path/to/undertaking.gbc
out=/path/to/new-output

python3 -B "$base/journeys/play.py" "$out" --rom "$rom" \
  --only deed --only commission --only leases --only petition \
  --only public --only public-credit --only public-office \
  --only private --only private-credit --only private-office --only private-stocks
python3 -B "$base/testimony/inquest/play_inquest.py" "$out" --rom "$rom" \
  --only bell-evidence --only bell-private
python3 -B "$base/testimony/stag/play_stag.py" "$out" --rom "$rom" \
  --only stag-hounds --only stag-sluice
python3 -B "$base/testimony/moth/play_moth.py" "$out" --rom "$rom" --only moth-five-files
python3 -B "$base/testimony/court/play_court.py" "$out" --rom "$rom"
```

The `court-{keys,milk,snow,boundary,van,beds}` directories include `signed-journal.png`, `sentence.png`, `book.sav`, and `trace.json`. Each `-check` directory contains `cold-order.png`, the unchanged book, and the cold reader's pad trace. The Heights journeys also capture the atlas, journey, native entrance, Heights register and B return.

All twelve stages passed on PyBoy 2.9.0 with candidate 11, ROM SHA‑256 `86c5c497f01b946d5b39ee0e35de7b0fed2066b6bded3c5b54560a8a0689aae3`. The runner checks the quoted and filed fee, award and consequence, the signed quarter, the two bodies' standing, and the original verdict and heirloom. Each fresh boot retains the signed order and offers no second signature.
