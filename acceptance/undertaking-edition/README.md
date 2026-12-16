# Undertaking · Build 001

[Play kit and eight practice saves](release/Undertaking-Build-001-7ff2f4da.zip?raw=1) · [Cartridge](release/undertaking.gbc?raw=1) · [Offline player](release/Undertaking.html?raw=1) · [Controller & Field Guide](release/Undertaking-Build-001.pdf)

| Start here | First visit | Full city |
| --- | --- | --- |
| ![Build number on the title](design/lcd/title.png) | ![The four doors](design/lcd/arrival.png) | ![The same city plan](design/lcd/city.png) |

**Press A for this place. Press Select for the whole game.** Start opens the Journal. Tap B for the previous step. Hold it for half a second to leave the books for the mine or map. The artwork now takes the space chosen for each page. There is no layout option to configure.

## First ten minutes

1. Choose Enter and press Select on A New Deed to use seed `51A7`. Leave the tutorial off to match the illustrated walkthrough. B toggles Quill’s lessons.
2. Choose Ride to Saint Orra and wait on the map for Inez. Read the Bank, Club or Well offer. The quote shows what the supplier gets and how much stays in the mine. Fit the drum at the surface lift. Save with Start.
3. At the working lift choose City map, or open Select → Go → City. The Exchange is F7. Move Up to Saint’s Well at E7 or Down to Central Station at G7. Choose a door, review the trip if away, and press A at the door when you arrive.
4. The keeper can introduce the Bell, Stag and Moth. Central Station shows your railway income, line proposals, freight and related patents. Go → Mine books → Enter live mine returns you to a mine you visit. Work → Run shifts and paid jobs advances time through the books.

The offline player uses the same ROM. Use the arrow keys and **Z** for A, **X** for B, **Shift** for Select and **Enter** for Start. Save and export your House before trying a practice journal. Importing opens a copy. A later in-game save can replace the stored House.

## Record of the release

- [Screen choices, map actions and exits](design/README.md) and [per-view history](history/VIEWS.md)
- [Independent controller journeys](playtests/README.md) and [verification results](qualification/README.md)
- [Release contents and checksums](release/README.md) and [instructions for rebuilding](release/source.md)
- [Signed game commit `95f91e9`](qualification/commit.json) and [Player 01 write and cartridge header](hardware/README.md) · [Offline package check](qualification/match.py)
- [Notespike program](../../FEATURE_DECOMPOSITION.md) for `undertaking-001@r3`, ONO-291 through ONO-316

The cartridge is a 2 MiB CGB-only MBC5 build with 8 KiB of battery-backed RAM. Its exact SHA-256 is `7ff2f4da26597593316c11bb064f44ec0e46ab8bc1adb4a04a95c0a17f90ce8c`. The release number is visible on the title. The hash distinguishes it from earlier development candidates with the same label.
