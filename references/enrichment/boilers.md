# Boiler siting and mine defence

ONO-030 proposes the operating contract below for ONO-031. JC owns the product decision. The local build implements the adopted contract and validates it through the mine's normal simulation and pad controls.

## Site and capacity

| Siting | Capacity per firing tick | Construction | Risk |
| --- | ---: | --- | --- |
| Surface | 8 steam | $22 on an eligible surface pad | Outside the hostile boiler preference. Leaves gallery pads free. A second plant can cover higher demand at a second fuel charge. |
| Gallery | 10 steam | $22 through row 8, then $1 per eight full additional depth rows. The site must be excavated, supported and lit. | An exposed firing boiler can draw a passing hostile out of the shaft. It occupies a machine position and may share a track pad where that layer is allowed. |

Both feed the common steam pool. A shorter steam line through the workings gives the gallery installation its higher rating. Surface boiler pads next to the lift can also be desirable as crane positions. On a gallery landing, leave room for its ore machines and any turret capacitor. A plant beyond six columns from the shaft costs more tunnel work but lies beyond this trigger for passing threats. Six is a horizontal route length on the same continuous landing. A trap strategy can instead put a high-duty furnace in ordinary or arc turret coverage, with enough spare steam to fire while lift, crane and a drill are operating.

## Duty, recovery and costs

- At total demand of eight steam or less, eligible surface boilers dispatch first. Above eight, eligible gallery boilers dispatch first. Each group follows installation order. Use the other group when demand exceeds the available output, or to replace an unavailable furnace.
- Each selected plant consumes one tick from its 32-tick, $2 coal charge, even during an external steam service cut. A boiler on standby keeps unused coal. At nine or ten demand, one gallery plant can save a second burn charge compared with two surface plants. Two surface plants still offer 16 total. Installing an extra plant does not incur fuel charges until it needs to fire.
- Lift and crane calls, defence, then drills retain their allocation order. Defence holds back the first eligible drill's allocation. Wages remain $4 per 96 active crew ticks. Local boiler supply changes which demands can be met, so check the steam demand before relying on a turret.
- Essential first generation can use the existing $48 working credit cap. Extra or nonessential fuel purchases must leave the $24 reserve. Damage uses the ordinary repair rate of $2 plus half missing HP rounded down. A disabled boiler has 16 missing HP and costs $10 to restore. Boiler repairs may draw on working credit. A surviving surface plant can restart the common pool automatically after a gallery loss. The protected eastern recovery route and pause-menu seed restart stay available under their existing conditions. A shift can still run out of credit if it cannot earn a sale.

## Hostile preference

During activation or retargeting, the hostile checks for live boilers within six horizontal tiles on its open gallery row. A boiler qualifies when it was selected to burn in the current allocation stage and the steam service is available. The last tick of a coal charge qualifies. During shaft travel, an advancing hostile checks after its first step onto each new row and may replace a drill, turret or lift target with a boiler. It selects the shortest horizontal route and breaks ties by machine installation order. An acquired boiler remains its target if demand falls or steam service is cut. Once an attack starts, the threat follows the existing attack, disable and retreat rules.

The ordinary deepest operational drill or turret remains the fallback, with horizontal distance to the shaft breaking a depth tie and the surface lift available when both types are gone. Threats move through the shaft and open gallery rows. Crossing six tiles through rock or past another storey never satisfies the local attraction check. Turret fire resolves before surviving enemies move or attack.

## Pad information and verification

- A boiler purchase quote names the shelter or exposure and the steam rating, alongside the installed price and current cash. Selecting Info on a built boiler shows location risk, condition, potential steam, remaining coal ticks and the current duty or fault state.
- Qualify surface-only and mixed layouts against the same demand, confirm 9–10 demand fits one firing gallery boiler and compare charges. Verify standby, steam service interruption, loss of the gallery plant, pickup by sheltered capacity, credit-backed critical repair, and eventual freight sale.
- Exercise paired threat scenarios at a reachable firing boiler, a cold or disabled boiler, a gallery outside the radius, and surface fallback. Verify deterministic ties, retention after demand falls, damage and retirement, and a passing diversion at another gallery depth.
- Compare the opening sale, protected recovery and old defensive scenarios. Run the production coverage gate and exercise the quote, status, attack and recovery from native pad input on the integrated ROM.

[Existing operating rules](../../ARCHITECTURE.md#freight-and-accounts) · [Accounts and grade margins](economy.md) · [Defence gate](../../gates/MINE-DEFENCE.md)
