# ONO-231 · House of Hours commissioning record

**Ready for a local playtest.** [Play](../release/START-HERE.html) · [Download](../release/Undertaking-Hours-86c5c497.zip) · [Commission coverage](COMMISSION.md) · [69 Notespike packets](../../../FEATURE_DECOMPOSITION.md#the-house-of-hours) · [Release checksums](../release/SHA256SUMS)

The verdict applies to the local cartridge `86c5c497` and the exact offline files built from it. [The starting review](../review/README.md) records the issues that prompted the expansion. [The plan](../PLAN.md) connects the proposed systems. The commission index maps every requested mechanic to a player action, its implementation packet and an observation. Earlier evidence keeps the candidate identity on which the issue was observed.

## How to challenge the result

| Claim | Evidence available to inspect | Scope |
| --- | --- | --- |
| Campaign choices change other systems | [One hundred boots](../journeys/README.md), [four careers in the model](../campaigns/README.md) | All four endings, 24 case closures and eight appeals by controller across alternate histories. The full verdict matrix also runs on the host. |
| Extra work pays or costs real money | [Glass](../journeys/market/README.md), [protection](../journeys/protection/README.md), [fuel and wages](../operation/README.md) | Same-parent replays separate the quote, fee, elapsed quarters, audience and settlement. The complete profession cohorts were regenerated with identical compressed records. |
| The mine remains legible when crowded | [Density](../qualification/final/density/results.json), [natural encounter](../journeys/depths/README.md), [pacing](../qualification/pacing/README.md) | Both views preserve 24 installed machine positions. A separate, naturally spawned giant can be played from **The cavern watch**. The stress frame touches the ten-object scanline ceiling. |
| An explanation returns to the right place | [Final measurements](../qualification/README.md#the-information-mark), [book layout](../flow/README.md) | Live patrol and patent choices, empty and full fixtures. The probes check more than screen names. They compare cursor, tab, scroll, topic, pixels and saved state. |
| The offline player runs the same campaign | [Visit isolation](../fieldbook/visits.json), [comparison](../qualification/player/parity11.json), [cartridge after extraction](../qualification/player/extracted11.json) | The full comparison matched 199 committed records. Five of 1,017 LCDs landed a frame apart. The only whole-battery difference was unused space in the initial unnamed save. |
| The kit can be reproduced | [Build instructions](../release/README.md), [comparison baselines](../qualification/controls/README.md), [raw inputs](../journeys/journals.zip) | The primary and empty-directory builds agreed. A second full playthrough generated the same archive. A regenerated ZIP matched all original bytes. |

The [hardware budget](../qualification/README.md) leaves 28 fixed WRAM bytes, 560 fixed ROM bytes and 19 payload bytes in a full save slot. Preserve the ceilings on subsequent changes. The older control cartridges and players still match their archived hashes. The development branch leaves the hosted edition and the connected cartridge unchanged.

## Verify

From the project root, run the checks below. The Python checker reads the named build revision and request mapping, compares completion records and SHA-256 hashes, checks local links, reconstructs the kit inventory and matches controller routes, title images, saves and emulator evidence to the release identities. It also checks the 24 dossiers, eight hearings and four endings against the recorded state. The index option checks source custody after staging. These checks consume the retained evidence. The [replay guide](../qualification/README.md#repeat-the-checks) describes how to regenerate it.

```sh
./.notespike-bin/notespike validate .
./.notespike-bin/notespike build progress . undertaking-hours --revision 6
python3 -B acceptance/undertaking-hours/coverage/check.py --index
```

## Handheld questions

The outstanding questions need an authorised device session. Listen to House and alarm cues on the built-in speaker, compare the two watches in the 160 × 144 display, sweep a finger through brisk taps and held directions, then watch the giant at depth 24. Verify a saved captain, a paid order and a patrol count after a controlled power cycle. Preserve the existing device journal first. None of those device actions forms part of the software acceptance.
