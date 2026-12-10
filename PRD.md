# Project Ono Sendai product brief

**Stage** • Single-mine cartridge prototype. **Decision owner** • JC.

JC commissioned a fresh cartridge game on 2026-12-10. Moonmoss supplied earlier toolchain and playtest evidence. The prototype is an original Victorian mining simulation set in one underground section. The player is the overseer. A reticle selects sites and equipment, and the miners, freight and defences work autonomously.

## Player loop

1. Inspect a working mine from the surface. Watch the starter drill fill a cart, the cart run on rails to the shaft, the lift bring ore to the surface crane, and the crane load the truck. The truck pays when it leaves. Fuel and wages draw from the same account that pays for equipment and research.
2. Survey the seeded strata and connect a drill pad to the shaft with rails. Follow the cargo and check site condition, available steam, and costs when a machine or route stalls. Inspect and confirm paid orders from the selected site.
3. Build up the surface operation and prepare for fungus, vine and ooze attacks from the shaft below. Protect vulnerable equipment with powered turrets. Repair damaged machines and reopen freight if the lift fails. A reserve and a protected backup seam give the player a route back into production after the starter seam runs dry.
4. Use sale income to pursue movement and extraction gains alongside armour and firepower. Haulage and Extraction are the entry purchases. Armour follows Haulage and Gunnery follows Extraction. Research provides an immediate operating benefit and unlocks a corresponding installation. Use those gains to trade richer ore from deeper, more exposed galleries.

The session is open-ended. A successful prototype run earns a surface sale after operating costs, buys research in both paths, commissions an advanced build, and keeps or restores freight under attack. Disabled production and exhausted operating credit are recoverable where the mine still has a viable repair or revenue path. A stranded shift can be restarted from the pause screen with the same seed or a new one. Deeper progression ends at the final gallery in this prototype. Campaign progression, persistence and audio are outside the build scope.

## Screen and controls

JC specified a strictly flat two-dimensional cross-section and preferred the finer detail for its Victorian character. The [four exploratory studies](references/mine-screen-studies/four-studies.jpg) remain references for different motifs. The native art combines their side-profile crane, headframe, workers, cage, wagons, lamps and creatures. At 160 × 144, silhouettes, high-contrast anchors, animation and colour carry the detail available in 8 × 8 cells. Copper machinery, sediment bands and deep violet seams establish the setting. The cursor, cargo, rails and hostile silhouettes must remain legible at actual screen size. [Screen-study acceptance](acceptance/ONO-002-screen-review.json) · [Native art sources and review](mine/assets/README.md)

The fixed-width section is 20 columns by 64 rows. During field play the screen shows 20 columns by 16 world rows and two fixed HUD rows. The camera can descend three viewport heights from the surface, up to world offset 48, with the bottom row visible. The HUD shows cash, ore mined, crew activity, threats, steam, fuel, focus depth and truck loading. Inspection and status expose ore, equipment condition, cargo, power and accounts.

| Control | Field and menu action |
| --- | --- |
| D-pad | Move the reticle and scroll vertically when it reaches the edge. Move menu focus or edit the four hexadecimal seed digits. |
| A | Open Site Orders at Inspect Site. Select an action, review a price, then confirm a valid order. |
| B | Go back or cancel the pending order without changing the mine. |
| Select | Open Site Orders with Mine Status selected. |
| Start | Pause or resume. New Shift requires seed review and explicit restart confirmation. Site Orders also has Return to Surface. |

All orders can be issued with these controls. Menus pause the simulation and keep the cursor on its site. Unavailable actions state a reason such as missing rail, insufficient cash or a research prerequisite.

## Cartridge build and acceptance

The target is the ModRetro Chromatic, using a native CGB-mode ROM. The first playable checkpoint can establish an exact ROM that boots and lets the reviewer inspect, scroll and drive a recognizable operating mine. The full `mine-v1@r1` candidate adds the complete loop, both research paths, defended or recovered freight, native visual review, modeled state transitions and at least 90% each for executable lines and taken branch outcomes. Acceptance requires both successful outcomes and evidence that invalid orders and interrupted services preserve cash, equipment and cargo correctly.

Emulator qualification binds the replays, native captures, model checks, timing and coverage evidence to the source inputs and exact ROM. Physical qualification uses that ROM on an identified Chromatic and cartridge under ONO-012. The wider game, audience and compatibility remain open. [Architecture](ARCHITECTURE.md) · [Named build and feature ownership](FEATURE_DECOMPOSITION.md) · [Emulator gate](gates/MINE-ROM.md) · [Physical gate](gates/MINE-CHROMATIC.md)

