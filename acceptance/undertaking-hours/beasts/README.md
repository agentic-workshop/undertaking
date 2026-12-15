# ONO-189 · New species and giant displacement

The House of Hours keeps the opening fungus, vine and ooze wave. Later waves bring in Bell mites, Flintbacks, giant fungi and giant oozes alongside the three familiar creatures. Bell mites hunt moving carts and brake them for twelve ticks. Flintbacks seek the nearest intact tower. A giant braces for eight ticks before pushing. The fungus can move its target one cell. The ooze pushes up to two cells, checking each landing separately. A shot from a staffed, powered turret interrupts the brace.

| Model check | Observed result |
| --- | --- |
| Clear shove | The giant fungus stayed at `(10,8)` and shoved a vine from `(9,8)` to `(8,8)`. The vine kept its HP and had seven delay ticks remaining at the end of the same simulation step. |
| Loaded cart | The giant ooze moved a returning cart from `(9,8)` to `(7,8)`. The cart kept five grade-two units, its originating drill and its return phase. After an eight-tick brake it resumed its route and sold all five units for $40. |
| Obstructed shove | A drill, another live threat, the lift, a gallery wall and the end of the shaft each blocked the landing. A cart already unloading kept its position, phase and four-unit cargo. |
| Staffed defence | The vacant tower aborted its shot and the vine moved. The staffed tower dealt five HP with Gunnery rank three, broke the wind-up and left the vine at its original coordinate. |
| Specialists | The Bell mite imposed its twelve-tick brake and the cart reached the shaft carrying both units. The Flintback chose the turret, and Armour rank two gave four extra ticks before its three-HP strike. |
| Admission and long runs | A live threat at the entrance delayed the next wave and the three-slot cap held. In 64 runs of 3,000 uninterrupted ticks, each seed saw all seven kinds, sold 48 units and kept live threats in separate cells. |

The model uses production combat, geology, freight and claim archival code with controlled inputs for staffing, fuel and patents. The shove checks the target and landing again on impact. Freight advances independently on its normal rail route after the pause, allowing a later cart to pass a threat without trapping either in a one-cell gallery. The classic combat fixture passed with strict C99 warnings. The GBDK Classic and Trial combat objects each matched their corresponding `3902f10` baseline object byte for byte.

## Linked cartridge

The [controller trace](controller.json) used deed `51A7` and PyBoy 2.9. Two setup records placed the fungus and vine on the starter gallery. The cartridge began the wind-up at tick 47. The pad left the field, wrote a v7 SRAM journal, restarted from that journal and returned to the mine at tick 50. The giant still faced left with five ticks remaining. At tick 55 the vine landed at `(8,8)` with its five HP intact. All four units of extracted ore were accounted for in the freight chain. The actor replay separately records both giants' push poses and positions on the native LCD at 1× and 3×. [Actor evidence](../actors/README.md)

The battery ROM SHA-256 is `9487d05719bdc4507b28d5454038946b17f1530cd2d9bacd1de8292b1ff398a4`. Its matching `.noi` SHA-256 is `1b1961620994d5afe103358a5c7fbb918313fbc076d40ee9349b10c4c34cc17d`. Physical handheld and browser observations are outside this evidence.

## Reproduction

Run from the repository root. The controller replay uses the linked ROM and symbols in `mine/build/campaign-hours` and checks them against `HOURS_ROM` and its sidecar.

```sh
sh acceptance/undertaking-hours/beasts/run.sh
python3 -B acceptance/undertaking-hours/beasts/controller.py --rom "$HOURS_ROM" --out "$BEAST_EVIDENCE"
```

[Model fixtures](encounters.c) · [Model output](model.txt) · [Native controller](controller.py)
