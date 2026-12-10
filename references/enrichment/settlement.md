# The winding yard

JC commissioned a settlement visible in the cartridge's top five rows. The player can read the scale of the operation by returning to the surface. The winding house, crane and truck keep their positions throughout a shift.

| Stage | What earns it | What changes in the elevation |
| --- | --- | --- |
| Camp | A new shift | Canvas tents, crates, hand winch and a short timber jib stand against an open ridge. |
| Workshop | At least $30 in gross ore sales and one researched technology | A slate roof with a chimney and lit workshop windows replaces the tents on the west side. The winding frame rises and a lattice jib reaches east over the loading bay. |
| Industrial town | At least $120 in gross ore sales, two researched technologies and two installed boilers | A clock gable, water tank, engine house and dispatch office fill the skyline. The highest sheave marks the shaft. A working starter boiler adds a drifting bank of smoke over the works. |

Sale receipts measure established trade. Paying the crew, installing equipment or servicing debt leaves the buildings standing. Boiler capacity is measured from installed plant, so a temporary fuel interruption stops the smoke while preserving the buildings. A new shift starts in camp.

The cage travels on the vertical through native pixel 84. A bright cable hangs from the sheave, passes between the shaft guides and terminates at the live cage. Movement by one row repaints the crossed shaft cell. The eastern jib has its own working block and loading hook above the truck route.

The distant ridge moves four pixels for each eight-pixel vertical camera step. The foreground plant and cargo stay on their world coordinates. Day, dusk, night and dawn each last 64 simulation ticks. The sun and moon follow the sky colour, while the underground palette returns as the surface leaves the screen. Pausing a shift freezes the lighting and emissions with the machinery.

The editable elevation is drawn at 160 by 40 native pixels, reduced to indexed 8 by 8 patterns per stage, and built directly into the ROM. The source defines the machinery, architecture, ridge, placement of joints and lights, and four offsets for the distant ridge. The renderer retains the active layout in work RAM and reuses freed CGB tile slots. [Pixel source](../../mine/tools/art/settlement.py) · [Runtime](../../mine/src/settlement.c) · [Working shift test](../../mine/tests/settlement_test.c)
