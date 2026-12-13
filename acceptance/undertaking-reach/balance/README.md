# Railway investment and the election

Optional host balance check for the Reach. From the repository root, run

```sh
rows=$(mktemp)
make -s -C mine -f Makefile -f ../acceptance/undertaking-reach/balance/economy.mk campaign-reach-balance > "$rows"
python3 acceptance/undertaking-reach/balance/summary.py < "$rows"
```

## Paired careers

We replayed each of 1,024 deeds from scratch under six policies and two timetables. The seeds start at 51A7 and advance by 40503 modulo 65536, covering all 48 combinations of inner chart and Sleeper. The host links the campaign C model. There are no injected resources, map fixtures or forced outcomes. The script calls orders directly, bypassing menus and real-time cursor work. See [the controller campaign](../campaign/capital.py) for a playable example.

Each opening takes the growth note, repairs the drum, adds the east drill, leases a second pit and takes the $48 city advance. Paid work covers shortfalls. The House starts its election bid as soon as development finishes or waits until shift 64. It sells surplus raw stock at the current bid, reserving up to five Cinder, four Salt and one Ichor. It buys shortfalls, makes a Seal, Coil and Glass, secures three ward votes and pays any required surety. Every run continues through the sealing rite.

## Results on the 69e50c3b model

All 12,288 runs finished. No policy stalled or exceeded the limits of 500 orders and 160 shifts. This covers a fixed credit route and specific purchase rules. Other choices may still leave a House in trouble.

| Policy | Track and charters | Early election shift | Early paid jobs | Shift 64 cash before / after selling surplus | Later election cash |
|---|---:|---:|---:|---:|---:|
| Road only | $0 | 28.8 | 16.3 | $154 / $288 | $27 |
| One siding for the missing mineral | $60 | 27.0 | 9.9 | $163 / $445 | $208 |
| Two raw sidings | $121 | 30.1 | 8.1 | $113 / $534 | $297 |
| Timber | $55 | 26.0 | 8.9 | $242 / $378 | $120 |
| Timber and spa | $113 | 29.2 | 7.4 | $367 / $507 | $251 |
| Timber and spa with a loop | $156 | 32.1 | 9.2 | $367 / $507 | $259 |

Figures are means. The second siding carries Cinder, or Salt if the first carries Cinder. Timber and spa each use the cheapest direct link. Both spa plans sell at least one Tonic and restock for each affordable shipment until the election bid. Cash includes wages. The CSV also reports a sensitivity measure, `residual`, subtracting wages and outstanding city and mine balances from election cash.

Timber was fastest or tied on 554 deeds. Closing the loop delayed the early bid on 862 deeds, yet improved later election cash on 737. The largest balance risk was selling many loads without advancing time. At shift 64 the loop held more cash than the two sidings on every deed before sales. After sales, the sidings led on 644 deeds, averaging 48 individual sales against 15 for the loop. Test the effort of those repeated confirmations on the handheld before changing freight prices.

## Selling the surplus by hand on 69e50c3b

After `make -C mine campaign`, run from the repository root with PyBoy and Pillow installed.

```sh
out=$(mktemp -d)
python3 -B acceptance/undertaking-reach/balance/sales.py --out "$out"
```

The probe plays deed 51A7 through the opening by pad, charters White Stair and Coal Hospice, then saves in Saint Orra on shift 64. Each trial reloads that signed save. It writes `deed.sav`, `pad.json`, LCD captures and `sales.json`. Timings measure emulated frames at 59.73 Hz. The window starts and ends on the Exchange list, including menu navigation, 24 frames to read each offer and the final release interval. Physical button feel and human reading time remain untested.

| Frames between A taps | Approx. taps per second | Frames for 50 sales and navigation | Seconds |
|---:|---:|---:|---:|
| 30 | 2 | 1,740 | 29.13 |
| 20 | 3 | 1,243 | 20.81 |
| 15 | 4 | 993 | 16.63 |
| 10 | 6 | 742 | 12.42 |

Each run used 61 inputs. Four-frame taps sold 23 Cinder at $6, 16 Salt at $4 and 11 Ichor at $11. The probe checked every settled offer and stock count. The ledger showed receipts rising from $375 to $698, outlay fixed at $259 and cash rising from $116 to $439. Shift and random state stayed fixed. The host run on this deed started the sale with $118 and earned the same $323.

Holding A for 120 frames sold one unit. Of 20 presses spaced ten frames apart, all registered with four frames down, but only 13 with nine frames down. At five frames apart with two down, 14 registered. No burst produced extra sales.

**Repeated A can buy the wrong item.** Load `deed.sav`, open the Exchange at F7, choose Ichor and move down to Sell one. Tap A twelve times to empty stock. At 30 frames per tap, five further taps opened Missing provisions, Warehouse, the Cinder guide, the Cinder offer, then bought Cinder for $8. A sixth bought another.

**Repeated A can spend shifts.** Reload the same save, choose Cinder and buy eight. Three further taps opened The shelf is bare, Run the works, then advanced to shift 65. The probe captures both sequences and flags changed state in `tests.overshoot.changed` and `tests.overbuy.changed`. Stop at zero or press B on the error.
