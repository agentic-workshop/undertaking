# ONO-181 · Saint Orra's clock

The House of Hours stores elapsed time as `0..3` quarters. Signing a short order settles its goods and cash first. The fourth quarter runs the usual shift and keeps any fraction left over. Whole-shift travel, field ticks, waits and orders carry the existing fraction. A refused order or an unsigned ticket spends no time. The Exchange charges one quarter per lot, including a lot of one unit.

## Host model

Run `sh acceptance/undertaking-hours/clock/host.sh` from the repository root after an Hours cartridge build. The script uses the cartridge's real model, compiles with strict host warnings and generates the docket tables in scratch.

| Check | Observed result |
| --- | --- |
| Three deposits, revoke a mine plan, travel, wait, save and restore | Three quarters accumulated without moving the first shift. Both whole-shift paths preserved them. The v7 journal restored `3/4`, a $13 letter due next shift, and two shifts on the crisis clock. |
| City service at the last quarter | Reading the terms and a short-cash refusal preserved every byte of the live Realm. A paid service used $6 and one good. The resulting Realm matched the same signature followed by an ordinary shift byte for byte. The closing shift delivered two Cinder and $23, collected a $4 payment, paid a $27 family note, closed the tender book and recorded Orra's fall once. The service receipt retained its original cost and good. |
| Invoice at the last bell | Missing goods left the Realm unchanged. Signing paid the quoted $34 and closed one shift with `3/4` still stored. The remittance, debt payment and crisis deadline all posted once. |
| Direct and dispatched Exchange orders | Both paths spent one quarter apiece. A refused lot preserved the whole Realm. The final direct lot sold at its signed $21 total before the shift. |
| Manual work | A half-shift Glass batch signed at `3/4` ran one shift and left `1/4`. The time quotes distinguish bought coal, hand coal and an equipment policy change. |

The dedicated clock module compiled under GBDK into a 319-byte bank section. The host harness does not exercise controller input or LCD rendering.

## Native controller replay

Run `python3 -B acceptance/undertaking-hours/clock/tickets.py <output-directory>` with PyBoy 2.9 installed and the built Hours cartridge in `mine/build/campaign-hours`. The replay cold-boots a signed legacy journal and uses the pad. The emulator reads packed state for assertions. It makes no memory edits. [Input trace and ROM digest](tickets.json)

Three tickets took the imported House from `0/4` to `3/4` at shift 22. The fourth ticket quoted $10 for one Cinder and warned that a quarter would close the shift. B preserved shift 22, the three quarters, $37 and the same stock, shelf and random state. Reopening and signing ran shift 23. The signed receipt showed the $10 and the quoted purse of $47 while the live purse was $49. An additional A press left the receipt and the game state in place. [Unsigned ticket](unsigned-three-quarters.png) · [Signed ticket](signed-fourth-quarter.png)

The captures cover the Exchange on candidate `eef7ce4a`. The crisis and city-service boundary checks above used the host model. Browser and physical hardware observations are outside this evidence.
