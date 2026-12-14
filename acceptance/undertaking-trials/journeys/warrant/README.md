# East permit cartridge visit

This ONO-168 journey uses deed `51A7`, the first Bank note and all five rules. PyBoy ran the CGB trial ROM. The driver used pad inputs for every change, including signing the rules, hiring Inez Shaw, buying Red pit and writing three battery journals through the cartridge. It read the pit and House books to verify costs, production and dispatch timing.

## Play from a journal

Each file is an 8,192-byte cartridge battery journal. Load a copy in the trial ROM or import it into the trial offline player. Nine Bells is the home pit and Red Abbey is the second pit.

| Journal | Where the visit starts | What to try |
| --- | --- | --- |
| [Signed before the remote build](signed-before-remote-build.sav) | Red pit, shift 28, House $208 | Open the House desk with Select. Choose **Run the works**, then **Run one shift**. The House closes at $195. Open **Holdings**, then the home pit statement, to see report 27 and the next mail due in two shifts. |
| [Revoked before the remote build](revoked-before-remote-build.sav) | Red pit, shift 28, House $208 | Run the same shift with the permit revoked. The House closes at $218 and no new drill goes in. |
| [Signed before departure](signed-before-departure.sav) | Home pit, shift 25, 18 West ore | Leave the permit in force, or open **Mine works**, choose **Revoke East permit** and confirm. Travel one shift to Red pit, take the $53 lease, and run three single shifts. With the permit revoked, the House closes at $218. |
| [Completed warrant](completed-warrant.sav) | Home pit, shift 31, House $231 | Open **Mine works** to see both **East permit completed** and **East drill installed**. Advance another shift to see both drills work and the completed permit stay spent. |

The first signing attempt was refused before an officer was hired. The signed survey named Inez Shaw, depth 8 and 67 East ore. It quoted a single $23 payment on completion, a West trigger of 12 ore or less, and minimum reserves of $12 in the House and $28 in the pit. Signing and revoking left the books unchanged. [Survey](survey/01-survey.png) · [Signed permit](survey/02-signed.png) · [Revoke review](revoked/01-revoke.png)

## Paired shift

Both journeys began shift 29 at Red pit with $208 in the House, $28 in each pit and 12 West ore at the home pit. They ran one shift with the same orders. [Signed shift](trigger/02-remote-charge.png) · [Revoked shift](revoked/02-no-build.png)

| End of shift 29 | Signed | Revoked |
| --- | ---: | ---: |
| House cash | $195 | $218 |
| Cumulative House expenses | $84 | $61 |
| Home pit till | $28 | $28 |
| Red pit till | $28 | $28 |
| Home East ore remaining | 65 | 67 |
| Home ore sold this shift | 4 | 2 |
| Red ore sold this shift | 2 | 2 |
| Home report available at Red | 27 | 27 |
| Incoming home dispatch | Shift 29, due in two | Shift 29, due in two |

The installed drill began working during the build shift. The two journeys agreed on Red pit equipment, remaining ore, sales, till and service. The earlier home dispatch was delivered on schedule. The new dispatch still had to travel. Returning home revealed the installed drill and the completed permit. After saving and reloading, another shift left cumulative expenses at $84 and both drills installed. [Home statement from Red](trigger/03-home-report-in-transit.png) · [Completed Mine works](trigger/04-completed-works.png)

The revoked journey also returned home and paid for the gallery through the owner’s **East gallery** order. The order cost $23, left the pit till at $28 and installed the drill with the permit still revoked. [Owner review](revoked/03-owner-build-review.png) · [Paid receipt](revoked/04-owner-paid.png)

## Repeat the journey

Build the trial cartridge so `mine/build/campaign-trial/undertaking.gbc` and its adjacent `.noi` symbols exist. From the repository root with PyBoy installed, choose a temporary output directory.

```sh
trial_dir=$(mktemp -d)
python acceptance/undertaking-trials/journeys/warrant/run.py "$trial_dir/warrant"
```

The [trace](trace.json) records the ROM hash, each pad press, capture hashes, journal record versions and the measured snapshots. Use the screenshots and trace with the ROM identified there. [ONO-163 host checks](../../steward/README.md) cover the cash-floor edges, equipment faults and rollback with controlled inputs.
