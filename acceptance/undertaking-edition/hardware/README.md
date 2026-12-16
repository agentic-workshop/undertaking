# Player 01 • Build 001

[ModRetro receipt](player-01.json) · [ROM](../release/undertaking.gbc) · [Start playing](../release/Undertaking-Build-001.pdf)

The official ModRetro client inspected this 2,097,152-byte game and found one Chromatic, Player 01, on bus 02, port 1. The write finished successfully. The vendor reported SHA-256 `7ff2f4da26597593316c11bb064f44ec0e46ab8bc1adb4a04a95c0a17f90ce8c`. A second discovery found the same player at the same port. Neither discovery reported conflicts, missing associations or diagnostics. All vendor processes exited with code 0.

| Read from the cartridge after writing | Expected | Observed |
| --- | --- | --- |
| Title and manufacturer | UNDERTAKING and HRS | UNDERTAKING and HRS |
| ROM version | 1 | 1 |
| Header checksum | 0x47 | Valid, 0x47 |
| Stored global checksum | 0xEEA8 | 0xEEA8 |
| Mapper | MBC5, RAM and battery | MBC5, RAM and battery |
| Colour mode | CGB required | CGB required |
| ROM and RAM | 128 banks, 8 KiB RAM | 128 banks, 8 KiB RAM |

The stored global checksum was compared to the independently calculated checksum of the release ROM. The client did not read back the complete cartridge. No separate save erase, backup or save inspection was performed.

## Check the release offline

From the repository root, run `python3 -B acceptance/undertaking-edition/qualification/match.py --commit HEAD` for the Build 001 commit. Use `--staged` in place of `--commit HEAD` to check the Git index before signing. The script compares all 380 inputs with the rebuilt source archive. It also checks the play kit, proof files, controller guide, vendor digest and the recorded cartridge header. It does not use USB or write to the cartridge.

## First physical play

1. Check for **BUILD 001** on the title screen. Check the music and controls on the handheld.
2. To see the first visit on a new deed, choose **Ride to Saint Orra**. Wait for Inez. Move among the four landmarks on the city map. A opens the selected place. B selects Central Station.
3. After the repair, open **Select → Go → City**. From Exchange F7, move Up for Saint’s Well or Down for Central Station. A opens the selected place or offers the trip. Hold B to return to the map from the menus.
4. In the mine, check a drill with A and open Core with Select. Toggle zoom with A+B. Check that the machine keeps the same crew. Use Start for the Journal when ready to save.

These manual checks remain unobserved on the handheld. The [controller test record](../qualification/README.md) covers emulator play.
