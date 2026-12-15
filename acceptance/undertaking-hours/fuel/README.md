# ONO-186 · House of Hours bunker and coal freight

The founding pit gets 16 sacks after the inherited opening fuel charge. A firing boiler draws a sack from its own pit and runs for 32 ticks at the base patent rank. Each Boilers rank adds eight ticks. Signed orders deliver four or twelve sacks, limited by space in the 48-sack bunker. The House pays the posted Exchange price. A crew can hew up to four sacks by hand from a connected and staffed coal face while the boilers are cold. A working rig loads coal onto a cart and the lift empties it into the bunker. Ore goes to the crane and truck.

## Observed model results

| Check | House of Hours result |
| --- | --- |
| Opening | The original cable snapped at tick 32 after a $2 fuel charge. After the fitting, the first sale arrived at tick 109 with 13 sacks left. |
| Cold pit and bought recovery | Ore stock held for 30 ticks with a cold boiler. An $11 purse could not sign four sacks at $3. A $12 order restored power and debited only the House purse. After the market rose to $4, the receipt still showed the signed $3. |
| Mined recovery and conservation | An unstaffed rig could supply no hand coal. A staffed rig removed four sacks from the seam for $0. A second pit could supply itself by hand without changing the active pit. A paced run reconciled coal in the seam, rig, carts, lift, bunker and boilers on every tick while 42 ore sold through the ordinary freight chain. |
| Bunker capacity | A two-sack delivery into the last free space kept one sack aboard the lift, then unloaded the remainder when a boiler made room. |
| Away work | Two retained hands cost $3 each shift. A cold shift and an unposted shift left both seams intact. A staffed restart burned two sacks, added freshly mined coal and sold two ore. A $2 payroll shortfall created arrears and held production and coal stock. |
| Boiler carryover | Nine remaining ticks and one sack supplied 41 away ticks. A rank-V sack ran for 72 ticks in person and left eight ticks after a full away shift. |
| Market and layout | Seed `51A7` produced $2 and $3 coal prices over 36 production Exchange shifts. The widest sampled fuel row used 118 px of the cartridge font. |

Run from the project root with the generated Hours font header (`mine/build/campaign-hours/face.h`) available.

```sh
sh acceptance/undertaking-hours/fuel/host.sh
```

The host test runs the production world, freight, boiler, crew, market and away-shift code. It holds attacks, rail service and paper delivery constant. The test applies the fitting directly after observing the original accident. The macOS linker reports its existing alignment warnings for packed gear and security tables. An isolated GBDK compile produced `0x133C` bytes of bunker code and two bytes of fixed data. The freight object compiled to `0xACD` bytes in bank 3. The base-edition shared freight regression ran 12 lift transfers and sold 72 units for $396. Controller, browser and physical cartridge observations are covered separately.
