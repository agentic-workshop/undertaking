# The House of Saint Orra

[Get the Chromatic playtest](../../acceptance/undertaking-campaign/README.md) · [Hardware notes](../../references/undertaking/codex-cartridge.md)

Start a deed with A. The D-pad edits a seed digit, Start draws a fresh seed and Select restores 51A7. A confirms. Savings bought the first lease. The next trip into town may cost the House its future.

| On the cartridge | In the game |
| --- | --- |
| D-pad | Move the reticle, select an answer or choose a holding. |
| A | Inspect, order, confirm or enter a place. |
| B | Back out. On a bare mine after the repair, return to the House. |
| **A+B** | Toggle **1× / 3×** in the mine. Orders stay open. Release both buttons before repeating. |
| Select | Mine Office in a pit, House desk in the campaign. Zoom is also in Mine Office. |
| Start | Pause a mine or open the field guide and journal in the House. |

The mine has its own till. Draw a surplus at Mine works to fund House orders. Retain an officer and choose a post. Run shifts to delegate, or take command at the pit. Off-site statements and dividends take time to arrive. When short, earn wages at the Shift Bell. At Saint Orra, buy or refine materials, investigate the College and lend to families for influence. The House desk points to the next ambition. The cartridge contains three pits, two transport holdings, four urban works, 27 wild sites and four final outcomes.

With GBDK 4.5.0, Node and the replay Python installed, run `make -C mine campaign-player`. It writes the two ROMs and an offline `Undertaking.html` in `mine/build/campaign/`. Use Z and X for A and B, Shift for Select and Enter for Start. Press Z and X together to change scale. Run `make -C mine campaign-host` for the C model tests. The emulator suites use PyBoy 2.9.0, NumPy and Pillow. Browser checks require Chromium and Playwright.
