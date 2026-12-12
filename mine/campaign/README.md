# The House of Saint Orra

[Get the Chromatic playtest](../../acceptance/undertaking-campaign/README.md) · [Hardware notes](../../references/undertaking/codex-cartridge.md)

Start a deed with A. The D-pad edits a seed digit, Start draws a fresh seed and Select restores 51A7. A confirms. Savings bought the first lease. You have about eight seconds of working time before the lift drum fails. Menus pause the clock. You can stay and see the breakdown, or ride early and learn about it by post. Open the book to see the quote. In town, visit the Bank, Club or well to raise the money. Every route needs a signed advance. Return to the lift and fit the drum for $12. The balance of the loan comes out of later sales.

| On the cartridge | In the game |
| --- | --- |
| D-pad | Move the reticle, select an answer or choose a holding. |
| A | Inspect, order, confirm or enter a place. |
| B | Back out. On a bare mine after the repair, return to the House. |
| **A+B** | Toggle **1× / 3×** in the mine. Orders stay open. Release both buttons before repeating. |
| Select | Mine Office in a pit, House desk in the campaign. Zoom is also in Mine Office. |
| Start | Pause a mine or open the field guide and journal in the House. |

In the House books, use **Up and Down** to select a line, **Left and Right** to turn a numbered page, **A** to follow or confirm and **B** to return to that line. Start opens the Journal. Choose **Terms and goods** for definitions and examples. Turn right in the Journal to adjust sound or restore a save.

**Salt** is the pale mineral used with Cinder for Glass or with Ichor for Tonic. **Leverage** is a favour. Earn it on a repaid loan or a commission. Call one in to gain support or spend two to stop a writ. In **Recipe map**, move along the pipes and select a product. Visit its ward to make a batch. Guests pay $4. Lease the workshop to install either or both fittings. The quote shows the cash, part and study required. A steward can keep a standing order running.

The mine has its own till. Draw a surplus at Mine works to fund House orders. Retain an officer and choose a post. Run shifts to delegate, or take command at the pit. Off-site statements and dividends take time to arrive. When short, earn wages at the Shift Bell. At Saint Orra, buy or refine materials, investigate the College and lend to families for influence. The House desk points to the next ambition. The cartridge contains three pits, two transport holdings, four urban works, 27 wild sites and four final outcomes.

With GBDK 4.5.0, Node and the replay Python installed, run `make -C mine campaign-player`. It writes the two ROMs and an offline `Undertaking.html` in `mine/build/campaign/`. Use Z and X for A and B, Shift for Select and Enter for Start. Press Z and X together to change scale. Run `make -C mine campaign-host` for the C model tests. The emulator suites use PyBoy 2.9.0, NumPy and Pillow. Browser checks require Chromium and Playwright.
