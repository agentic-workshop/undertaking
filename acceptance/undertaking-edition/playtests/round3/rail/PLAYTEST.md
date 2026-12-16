# Round 3 rail owner playtest

Played as a first-time strategy player using only controller inputs and the live 160 × 144 LCD. Resumed the supplied `one-more-vote.sav` checkpoint at Shift 49 with $125. The checkpoint was copied to a scratch cartridge, and the original save and ROM were left untouched. No guide, source, prior report, or emulator memory was consulted. Two in-game Field Notes pages opened during control exploration and were closed immediately.

| Task | Expected control and outcome | Observed outcome |
| --- | --- | --- |
| Find Central Station on the full Saint Orra city map | The street directory should locate the highlighted station with A. | From the Exchange map tile, A opened its actions. **Street directory → Central Station G7 → A Locate** moved the city cursor to the station. The map caption identified rail journeys and services. A opened Railway and Research tabs. [Directory](01-directory.png) · [City map](02-central-on-map.png) · [Station](03-original-fares.png) |
| Learn what rail research does | Right should switch tabs. A should show each research option's current and next effects before committing money. | Both ranks were 0. Logistics rank 1 cost $74 and listed +$2 Port freight receipts and +$1 direct Orra links. Haulage rank 1 cost $18 and listed +10% Pit cart speed and a fast cart unlock. Both next ranks showed no study required. No research was purchased. [Current effects](04-research-effects.png) · [Logistics](05-logistics.png) · [Haulage](06-haulage.png) |
| Review a proposal and cancel it | Open **Plot a rail line**, use the D-pad to pick the other station, then press A to review. **Leave unsigned** should return to the map without spending or advancing a shift. | The picker started at Saint Orra G09. Right landed on a hex without a station and A gave no visible response. Down then A reviewed Iron Depot H10 for $20 and one shift, with a direct one-shift service and fares rising from $0 to $1. Right switched to Routes, where **Read details** confirmed zero changes. On Petition, Down then A on **Leave unsigned** returned to the selected destination at Shift 49 with $125. [Petition](07-petition.png) · [Route](08-route-details.png) · [After cancel](09-unsigned.png) |
| Commission the direct link and check its effects | A on **Commission this line** should build the line and advance one shift. Central Station should report the resulting service and fares. | A reopened the same proposal and A signed it. A Moth Queen event appeared on Shift 50. B closed it to the map, which showed the built track, **Direct 1 shift** at Iron Depot, and a $115 house balance. Back at Central, **Fares and connections** showed one open line, one Orra stop, zero circuits, and $1 per shift. [Built line](10-commissioned.png) · [Central fares](12-fares-and-connections.png) |
| Compare the link from both ends | From each station's **Stations** tab, A Review should show information about the selected connection. | Iron Depot's Railway network listed Saint Orra at 1 shift and +$6. Central Station's Timetable listed Iron Depot at 1 shift and +$6. A Review at either end opened the same $6 track-removal petition with **Lift track** preselected and **A Sign** in the footer. The third row offered **Find Saint Orra** at Iron Depot and **Find Iron Depot** at Central. No removal was signed. [Iron Depot end](11-iron-petition.png) · [Central Station end](16-orra-petition.png) |
| Inspect a freight action | Open the Glass freight offer and its express quote to see destination and cost before committing. | Central's **Freight office** offered **Quote Express rail $35** and **Quote rail to Dove $20** for the Glass offer. A on the express quote opened a $35 line-building petition from Saint Orra to Coal Hospice I03. B returned to the offer. **Freight terms** identified the Signal Office shipment, the $33 express net if linked, and that rail purchase is separate. No line was commissioned for the freight offer. [Freight actions](13-freight-actions.png) · [Express quote](14-express-quote.png) · [Freight terms](15-freight-terms.png) |

## Control observations

- **A Review** on a completed line leads to a screen where the first A action signs its removal. The row's one-shift and +$6 values give no action label until that petition opens.
- On the regional new-line **Costs** tab, **A Read** opened the Pit's **Mine track** Field Notes. On the regional removal **Routes** screen, **A Read** opened **Shaft lift** Field Notes. Both appeared while reviewing the Iron Depot to Saint Orra regional route.
- The map picker continued to show **A Review** on G10, where A had no visible response. Moving Down onto Iron Depot H10 and pressing A opened a proposal.

## Replay

Run from the checkout with Python, PyBoy, and Pillow.

```sh
python -B acceptance/undertaking-edition/playtests/round3/rail/replay.py \
  --rom /path/to/undertaking.gbc \
  --output /path/to/replay-output
```

The replay creates a scratch cartridge from the supplied ROM and the checkout's lesson checkpoint. Verification reproduced all 16 saved LCDs byte for byte.

- ROM SHA-256 `66b4ab17b3b59e895bcdde469bdac2b87155c976141fefcb04e8e1a8f7521a86`
- Checkpoint SHA-256 `65a8a3fb90d4b59774206bbaeb2a18ef4264b8bf26690a65ae8c180402fd9c9e`
