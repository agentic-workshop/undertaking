# ONO-220 field command

Undertaking, the House of Hours. Select opens Mine Command. Up and Down scroll the orders. A opens the House's Patent Book, the active pit's Crew Register or Coal Bunker, or the relevant Codex article. B restores the native panel and its selected row. Status and equipment inspections also link to their crew, fuel and order-cost articles.

Mine Status shows staffed and missing stations, labour service and coal held in the bunker. Mine Readings shows firing ticks, threats and the lift and truck loads. The boiler inspection shows that boiler's own remaining ticks and state.

## Host replay

`sh acceptance/undertaking-hours/field/host.sh` passed. It links the Hours field UI, placement, simulation, crews, fuel and input grace code. The harness supplies pad frames and records calls across the House and WRAM boundary. The separate cartridge replay covers the House reader and LCD.

- The unsigned opening exposes the original surface, zoom, status and House controls. The signed field scrolls to all five shared destinations, and an ineligible location cannot queue a visit.
- At the second pit the request carries the selected pit to both registers. The Patent Book and exact Codex topics use the regular House page IDs. Consuming the route preserves the field focus, simulation snapshot, House balance and turn in this fixture. The legacy field research action is locked in Hours.
- The status and equipment rows distinguish an assigned drill, a vacant turret, bunker coal and remaining firing ticks. The harness follows the contextual [i] links and restores their field menu positions.
- An explicit take-command entry clears any old field panel and starts at the new lift.
- A+B swaps the lens inside a live repair quote for either leading button and each skew from zero through two frames. The quote remains open with the same stock, cash, HP and tick. A still signs the repair by itself. Start pauses and resumes. B still enters the House from the field.

The existing `mine/tests/ui_test.c` also passed with the plain mine build. The v5 and v6 campaign editions passed host syntax checks of the modified UI. Their field research and menu labels are still compiled as before.

## Cartridge checks

GBDK compiled `ui.c` in the Hours build at `0x2f3a` bytes in bank 2 and `field.c` at `0x183` bytes in its isolated bank. The route object allocates no fixed WRAM and the Hours UI object is three bytes smaller in fixed WRAM than the v6 object. The native Hours UI object has no legacy `sim_research` calls.

`python3 acceptance/undertaking-hours/field/replay.py <output-dir>` uses PyBoy and ordinary pad presses to verify the return path and collect native screens. The combined ROM, browser and hardware checks are pending.
