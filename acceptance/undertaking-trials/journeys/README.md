# Cartridge decisions

These visits use the [balance cartridge](../release/Undertaking-Trials-4367a4aa.gbc) and a Game Boy pad in PyBoy. All starting files come from in-game journal writes. The replay tools read state to plan orders and check outcomes. The saved-shift selector feeds an unchanged battery image to the same cartridge in Binjgb. The two cases with a shared save let the player choose a different action after boot.

| Visit | Start | What to compare |
| --- | --- | --- |
| [21 Ichor](exchange/README.md) | 51A7, shift 22 | A single $323 starting purse. Sell 21 pieces. Test a split sale and a cancelled quote. |
| [Nine Bells](../charter/README.md) | 51A7, shift 0 | Original and longer seams. One shift, then three. Watch both the drill stock and Ichor stored. |
| [East permit](warrant/README.md) | 51A7, shift 28 | The same two working pits. The owner signed or revoked before leaving. |
| [Greyfriar](rescue/README.md) | 66D5, shift 30 | One letter, two decisions. Ride now or wait for the next report. |
| [Orchid Gardens](city/README.md) | 51A7, shift 17 | The same fourth block, same $7 price. The ward quotes two different rents. |
| [Glassworks](cash/README.md) | 133E, shift 155 | One dollar short. Take a paid shift at the quay or wait while every ward is closed. |
| [Ash Chapel](city/README.md) | 51A7, shift 99 | Both owners have ten crisis shifts left. Check the second visit's price and clock. |
| [Mount Orra](city/README.md) | 51A7, shift 147 | A full city and a fresh election. Pay for the Warden or resist. |

The two city owners started with the same imported shift 11 journal. Their later purses and provisions reflect all the decisions already made. The dedicated 21-Ichor comparison starts from a separate, identical pre-sale state. Its first receipt isolates the price change. The permit comparison keeps all five terms enabled on both sides.

## What was measured

The [trial picker](../release/Saved-shifts.html) uses Left and Right for decisions, Up and Down for the side, and B for the route. A enters the chosen copy. Choose **Enter** and **Resume the House** on the cartridge. Open the book icon for longer instructions, an optional outcome, a way back and save export. A side named **Wait** or **Ride now** suggests a choice. The actual order always belongs to the player.

The [native recording](../release/visits/native.json) logs 16 plays from 14 distinct starting files. The [offline comparison](../release/visits/browser.json) matched all 85 screens on their recorded frames, the 16 original file exports, the two newly saved shifts and every direct-file touch resume. No browser save or backup changed. The [crowd check](lens/README.md) separately tests the native 1× and 3× bodies.

The controller and the high-volume C model start the same kind of House through different timing paths. On 133E both found 125 addresses, four faults and $12. Lifetime receipts differed. The opening deal and timing are part of each observation. The [paired ledger](city/README.md) and [cash experiment](cash/README.md) identify the source of each set of figures.
