# The winding yard

JC commissioned a settlement visible in the cartridge's top five rows. The player can read the scale of the operation by returning to the surface. The winding house, crane and truck keep their positions throughout a shift.

| Stage | What earns it | What changes in the elevation |
| --- | --- | --- |
| Camp | A new shift | Canvas tents, crates, hand winch and a short timber jib stand against an open ridge. |
| Workshop | At least $30 in gross ore sales and one researched technology | A slate roof with a chimney and lit workshop windows replaces the tents on the west side. The winding frame rises and a lattice jib reaches east over the loading bay. |
| Industrial town | At least $120 in gross ore sales, two researched technologies and two installed boilers | A clock gable, water tank, engine house and dispatch office fill the skyline. The highest sheave marks the shaft. A working starter boiler adds a drifting bank of smoke over the works. |

Sale receipts measure established trade. Paying the crew, installing equipment or servicing debt leaves the buildings standing. Boiler capacity is measured from installed plant, so a temporary fuel interruption stops the smoke while preserving the buildings. A new shift starts in camp.

The cage travels on the vertical through native pixel 84. A bright cable hangs from the sheave, passes between the shaft guides and terminates at the live cage. Movement by one row repaints the crossed shaft cell. The eastern jib has its own working block and loading hook above the truck route.

The distant ridge moves four pixels for each eight-pixel vertical camera step. The foreground plant and cargo stay on their world coordinates. Day, dusk, night and dawn are 64 simulation ticks apart. The sky interpolates between each pair of lighting states, with dawn and dusk spreading up from the horizon. The sun and crescent moon cross on smooth arcs at native pixel coordinates. The winding gear and ridge can obscure either disc. Pausing the shift holds the atmosphere and the machinery at the same point in time.

A rook occasionally crosses the skyline from one side of the LCD to the other. A bat rises through the shaft and follows the connected headroom into a gallery. Its silhouette grows clearer during its flight and fades into the shaft on return. Both flights leave intervals with empty sky and passages. Shift seed, elapsed play and existing excavation determine the encounters.

The editable elevation is drawn at 160 by 40 native pixels and built into the ROM as indexed 8 by 8 patterns. The gradient changes one CGB background colour every four scanlines during the visible surface. The terrain and HUD retain their palettes. The renderer restores the violet rock palette when the surface scrolls out of view. Atmosphere uses trailing sprite slots and stays within the same scanline budget as the cursor, freight, machinery and defence effects. [Pixel source](../../mine/tools/art/settlement.py) · [Settlement runtime](../../mine/src/settlement.c) · [Wildlife runtime](../../mine/src/wildlife.c) · [Working shift test](../../mine/tests/settlement_test.c)
