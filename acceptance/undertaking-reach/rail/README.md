# The night mail

Open a station on the regional map with **A**, choose **Plot a line from
here** and move the cursor to a second station. **A+B** switches between
the close survey and the whole region while keeping both endpoints. Press
**A** to read the petition, then **A** to sign or **B** to change the
destination. Another **B** cancels the plan. Construction and lifting each
take one shift. The head of the House stays put.

For a crowded chart, choose **Trains & fares** on a station card. Turn the
page with **Right** for the nineteen destinations. The first column gives
the train time in shifts. A dash means there is no train. A positive quote
is the scrap value of a line you own. Pick any destination to inspect the
same petition you would get on the map.

## A route to try on deed 51A7

Orra and Coal Hospice are seven hexes apart. Connect Coal Hospice to Vein
Abbey, then the Abbey to Dove Relay. Those two lines can carry passengers
between their stations. There are no city fares yet.

| Next change | Trip from Saint Orra to Coal Hospice | Cinder from a running Hospice charter | House fares per shift |
| --- | --- | --- | --- |
| Leave Saint Orra unconnected | 4 shifts by road | Paused | $0 |
| Join the city to Dove Relay | 3 shifts by sleeper | Every 5 shifts | $1 |
| Add Saint Orra to Vein Abbey | 2 shifts, change at the Abbey | Every 4 shifts | $2 |
| Add Saint Orra to Coal Hospice | 1 shift direct | Every 3 shifts | $3 |

Lift the direct line. The Abbey can still carry the freight. Lift the line
from the Abbey to the Hospice and the order pauses. Reopening that branch
resumes a running order. A deliberately suspended order stays suspended.
Junctions require a shared endpoint. Crossing a line or passing through a
third station does not add a stop.

## Reproduce the tests

From the repository root with the campaign toolchain and the PyBoy test
dependencies available, run

```sh
make -C mine campaign-player campaign-host
python3 -B mine/campaign/qualify.py rail
python3 -B acceptance/undertaking-reach/rail/saturation.py
```

- The host test prices every station pair on all 65,536 seeds, walks
  every directed pair of hexes and compares routes with an independent
  shortest-path matrix. It also checks mine carriage charges, mail already
  on the road, relay service, interrupted charters and damaged save data.
- [Commission](commission.py) plays the table above, including the refusal
  of a petition the House cannot afford. It compares quotes from both ends,
  checks the cash book after each order and follows two saves across three
  boots.
- [Saturation](saturation.py) is in the full qualification run. It buys every one
  of the 190 possible lines, reloads the full map, lifts every line and
  reloads the empty map. It independently calculates the fare after each
  order.

The controller runs send only pad presses. They write JSON and native
160 × 144 captures under `mine/build/campaign/playtest/rail/` and
`mine/build/campaign/playtest/saturation/`. The reports include the tested
ROM and symbol hashes. Physical timing and button feel require a Chromatic.
