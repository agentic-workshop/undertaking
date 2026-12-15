# The Bell's testimony at Mount Orra

The owner follows the drowned ferry passengers from Dove Relay through Iron Depot, Ash Chapel and Saint Orra. Printing the ferry roll saves $2 when calling Strix's porters. Watch I opens Archives I, which reduces the timebook fee by $1. A second dial wired with Coil measures the lost hour. The cartridge saves with Strix's evidence filed and both verdicts open.

| Strix verdict from the shared journal | Price and place | Political consequence | Reward |
| --- | --- | --- | --- |
| Strike the missing hour | $5 and one Cinder at Iron Depot | The porters can claim their hours and Strix dismisses the signers. Pit Union 81 → 88, Engine Hall 45 → 39. | Still Clock |
| Sign for a silent shift | $3 at Saint Orra | The night mail continues and the third crew must pass for dead. Pit Union 81 → 75, Engine Hall 45 → 52. | Still Clock |

Both verdicts were reviewed, backed out of, signed and saved on separate cold boots. The public branch carries the testimony through the dyers' injuries, the directors' disputed votes and Vesna's brass lung. The owner files both death rolls under the House's name. This route awards all six Bell heirlooms.

- **Dead Stamp** reduces the Council bond from $36 to $24 for two idle pits. The election consumes its privilege.
- **Name Clapper** adds three resolve. The summit starts at eight and the first answer acknowledges both rolls.
- **Still Clock** adds six shifts at Ash Chapel, from four to ten. The signed benefit survives a cold boot and the Treasury records the privilege as spent.

Both summit attempts use the same checkpoint at Ash Chapel, with Glass, Coil and Seal in the store. The owner waits deliberately to reach the boundary shown in the route forecast. With Still Clock the owner offers all three tributes and wins Warden with six shifts left. With the clock still in the Treasury, the second tribute sounds the last bell and leaves the Empty Chair at zero with resolve remaining.

## Reproduction

Run from the repository root with Python and PyBoy. Use the House of Hours ROM and its matching `.noi` beside it. The first command can be skipped when the output already has a verified `public-office` journal and its ancestors from that ROM.

```sh
rom=/path/to/undertaking.gbc
routes=/path/to/output

python3 -B acceptance/undertaking-hours/journeys/play.py "$routes" --rom "$rom" \
  --only deed --only commission --only leases --only petition \
  --only public --only public-credit --only public-office
python3 -B acceptance/undertaking-hours/testimony/inquest/play_inquest.py \
  "$routes" --rom "$rom"
```

[play_inquest.py](play_inquest.py) writes eight route directories with timestamped pad inputs, 160 × 144 captures and signed v7 journal images. Candidate 08 passed all eight stages on PyBoy 2.9.0. Its ROM SHA-256 is `32b2bad1462d7dfd94161c53be6280bdad388e18b9b036e50aa5fd6c2a74dd1a`.

| Route | Saved source | Main witness |
| --- | --- | --- |
| `bell-evidence` | `public-office` | Corda's crossing, both patents and the paid testimony before Strix's verdict |
| `bell-public`, `bell-private` | `bell-evidence` | The two verdict receipts and separate Still Clock awards |
| `bell-rolls` | `bell-public` | Four further verdicts, including The Last Name, and a signed majority |
| `bell-chapel` | `bell-rolls` | The discounted bond, election and the four-shift deadline |
| `bell-clock` | `bell-chapel` | The six-shift receipt and the signed record of the spent privilege |
| `bell-warden` | `bell-clock` | The forecast, Name Clapper, three answers, Warden and score |
| `bell-clockless` | `bell-chapel` | The same rite, the deadline in the second answer, Empty Chair and score |

This record covers the native emulator. The [offline player checker](../../qualification/player/README.md) accepts the eight directory names with repeated `--select` arguments and verifies the captures and signed journals in the packed player.
