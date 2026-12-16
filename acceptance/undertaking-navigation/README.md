# Undertaking · Power Menu

[Download the playtest](release/Undertaking-Power-Menu-49d1a0f7.zip) · [Play offline](release/Undertaking.html) · [Get the ROM](release/undertaking.gbc) · [Read the guide](release/Undertaking-Power-Menu.pdf) · [Watch the fight](release/Before-the-Fungus.mp4)

This is the local playtest for **undertaking-navigation, revision 4**. It covers ONO-252 through ONO-290 on the 2 MiB cartridge `49d1a0f7`. The game uses the same battery format as Clock Edition. To play in the browser, extract the kit. Open `Undertaking.html`. If you already have a House, make an in-game save and use **Guide & journal → Export .sav** before trying another file.

## Choose a route

| To try | Start here | What to check |
| --- | --- | --- |
| A new House | [Page 2](release/Undertaking-Power-Menu.pdf#page=2) | Choose Enter with A or Z. Use deed 51A7 with the tutorial. Take the first loan and fit the lift for $12. |
| A drill with no turret | **06 Before the Fungus**, [page 13](release/Undertaking-Power-Menu.pdf#page=13) | Take command. From the lift, move left three and down four. A+B zooms. Wait for the fight. Open Info to see the drill cutting again with 4/12 health. |
| A trained crew | **03 Patents**, [page 15](release/Undertaking-Power-Menu.pdf#page=15) | Use Core → Work → Patents and research → Svc. Buy Recruiting I and Discipline I. The House has $10 left. |
| A lease the House cannot yet pay | **07 Red Abbey**, [page 17](release/Undertaking-Power-Menu.pdf#page=17) | Go to the second mine. A $53 lease tells a House with $51 that it needs $2. Choose Find work. |
| A family paying back the House | **08 Family Loan**, [page 18](release/Undertaking-Power-Menu.pdf#page=18) | Give Eberl $26. After four shifts the family returns $37. The House earned $11 on that loan. |

For the remaining practice options see [page 21](release/Undertaking-Power-Menu.pdf#page=21). In the browser use the book button, choose **Import .sav**, select a file and check its shift. **Open copy & restart** loads the practice copy. Choose **Enter**, then **Resume the House**. A new in-game save replaces this edition’s stored House. Keep exported saves to switch back.

## A controller route that returns to play

![Half, Quarter and Full interviews above Core, a mine status sheet and an unfunded lease](qualification/Menu-Layouts.png)

After the first lift repair, **Select** opens the full-screen Core. Go leads to House, Holdings, City and Region. The other tabs group staff, work, trade and help. **Left / Right** changes tabs. **Up / Down** moves between rows, pages or marked words. Press **A** to follow an information mark. Tap **B** to return to the selected word, offer or row. Hold **B** for half a second to leave the menus for the last live mine or map. Mandatory story and ending choices stay in place. Before the first repair the local controls and opening lessons guide the player through the emergency.

Choose **Core → Guide → Menu layout** for Half, Quarter or Full. Quarter is the default. Use the Journal to save the layout. Core, long readings, order reviews and live play have dedicated layouts so the player can always read an amount or see a target. [Controls](player/README.md) · [Original journeys](before/README.md) · [Repeat journeys](after/README.md)

## A mine the player can read

- **Time.** In a running mine, a quarter fills every 16 mine ticks. The full face marks a 64-tick shift. In the books the dial reports quarters spent signing orders. Opening the books pauses the field. Payroll in live command has its own 96-tick cycle.
- **Money.** The [cash rail](qualification/Pit-Feedback.png) compares the till to local debt plus $4 for every retained hand. Red means a shortfall. Orange means $0 through $5 above the line. Yellow starts at $6 above. A purchase that risks wages starts on Cancel. The player may choose Spend anyway. Ordinary transfers protect a payroll plus $6. Send all is a separate decision.
- **Stock.** An ore reserve counts what remains underground. A warehouse count measures what the House has received. A drill can reduce the first while the second stays unchanged until the delivery arrives. [See both on the same screen](after/final/mine-holdings.png).
- **People and equipment.** [Hands speak](voices/render/README.md) during ordinary work, danger and recovery. A flash marks a hit, a cross marks broken equipment and two bars mark work that has stopped. Use Info to check the cause. [See the sequence](qualification/Creature-and-Equipment.png).
- **Creatures.** [Original studies](otherworld/README.md) led to two forms for each of seven species. Choose **Info** on a creature’s square. Pick the target if several share the space. [The card](qualification/Creature-Info.png) explains its health, movement and effect on the mine. B returns to the same camera and square.
- **Defence.** A paid drill hand can interrupt work to fight a nearby threat on the same gallery. A hand retains the post and the wages. Training improves the response in every mine. Away from the mine, eligible drill posts reduce the severity of small Wilds incidents. [Crew trials and limits](response/README.md).

![Warning, attack, impact, relief, return and the drill’s health in the offline game](qualification/Drill-Defence.png)

## Scope and verification

[Results by feature](qualification/README.md) · [Build and reproduction](release/README.md) · [Machine-readable summary](release/summary.json) · [Source archive](release/Undertaking-Power-Menu-49d1a0f7-source.zip)

The 65 suites passed on the delivered build. The menu sweeps checked 1,879 states, 5,777 transitions and 682 unsigned forms across the three layouts. They recorded no navigation faults. The reader checked 661 panels and 3,149 marked terms. The linked camera tests matched all 124 simulation ticks across their routes. The slowest measured active tick used 24 LCD frames and the longest directional response took six. The busiest tested scanline used all ten available objects. A speech bubble may be withheld to keep the game state visible.

The browser runs the exact cartridge bytes. The extracted ZIP replay matched all 32 recorded visual checkpoints in the untrained defence at both scales. The source ZIP recreated the ROM, symbols, link report and standalone HTML byte for byte. The sweeps use specified campaign states and staged edge cases. They cannot predict every seed or physical display. These results are for PyBoy, the embedded Binjgb player and Chromium. No write to a connected console, remote branch or website is part of this local playtest.
