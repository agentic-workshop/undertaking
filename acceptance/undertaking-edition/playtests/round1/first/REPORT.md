# Undertaking first-power-on playtest

**Pass.** With Tutorial Off, the player reached Saint Orra, financed and fitted the lift, saved, selected a rail tile at depth 8 independently, and restored the fitted lift after a fresh boot. No source or walkthrough was consulted during play.

Harbor 2 test ROM, title LCD BUILD 001. Shaft run seed A86F with the first generated deed and settings accepted as shown. ROM SHA-256 `08c4598716405299a216f7985f3ff938902dee78d65b6c0fb35af0acfd35d6cb`. Used PyBoy at native 160 × 144 and only GBC controller inputs. [Replay and capture script](replay.py)

## Controller run

| LCD or goal | Expected input and action | Observed result |
| --- | --- | --- |
| Boot and first Inez | Press A on Enter and A to sign the deed. On Inez, try Down and Up, Start, Select and B in separate passes. | Down selects Stay and work the pit. Up restores Ride to Saint Orra. Start opens Journal, Select opens Core, and B leaves the first Inez screen in place. Her first prompt supplies a destination and a buyer objective. [Deed](lcd/02-deed.png) · [Inez](lcd/03-inez.png) |
| Pre-repair save and tabs | Start from Inez. Read Menu controls with A, return with B, press D-pad Right, then B. | Journal says “Fit the lift to save.” Right opens Options, as the “L/R Tabs” footer intends. B returns to Inez. Tutorial is still Off. [Journal](lcd/05-journal-before-repair.png) · [Options](lcd/07-journal-options.png) |
| Saint Orra and back | Press A on Ride. From Central Station press Up, Right, then B. | The highlight jumps to Bank, then Cinder Club. B selects Central Station. A opens the highlighted door. Cinder Club offered Step outside, while Lady Vale at the Bank said to wait in the square. From the map, Central Station > Stay in town and 300 idle frames produced Inez with news of the accident. [Arrival](lcd/09-saint-orra.png) · [Cinder selected](lcd/11-street-right.png) · [Bank before news](lcd/23-bank-before-post.png) · [Post](lcd/25-post.png) |
| Borrow and check the commit point | After the post, choose Find a lender in town. Up from Central, A into the Bank, A on Replace a broken lift. Press B on terms, reopen, then A on Sign the note. | B returns to the loan purpose. Signing advances $64 and pays the supplier $52, leaving $54 in the till. Inez has already quoted $52 for the drum and $12 for fitting. [Terms](lcd/28-loan-terms.png) · [Receipt](lcd/31-loan-signed.png) |
| Fit the lift | A on Return to the mine, A at the lift, then A to review Repair. Press B once, reopen and press A on Confirm. | Review shows $12 and cash $54 to $42. B returns to the lift list with $54 intact. A completes fitting and leaves $42. [Mine arrival](lcd/32-mine-before-repair.png) · [Review](lcd/34-repair-review.png) · [Canceled](lcd/35-repair-canceled.png) |
| Save, then explore | Start, A on Save to cartridge, wait for Signed and Sealed, then press A and B to get back to the mine. Hold Down twice for 20 frames, Left for 20, then A. | The save confirmation reported seed A86F and shift 0. The D-pad moves the mine cursor, and A opens the rail action panel at X 8, depth 8. [Save action](lcd/37-journal-after-repair.png) · [Confirmation](lcd/39-save-confirmation.png) · [Rail](lcd/46-rail-depth-8.png) |
| Verify the save on a fresh power-on | Power off the temporary cartridge in PyBoy. Reopen, press A on Enter, A on Resume the House, then select Take command and press A at the lift. | Nine Bells returned with pit till $42. The lift menu offered Coal orders and Study armour. Repair was gone. [Resume](lcd/68-resume-menu.png) · [Fitted lift after reload](lcd/70-resumed-lift.png) |

## Friction

- **Medium. Street help teaches the later map during the opening.** Before repair, both Core > Go > City and Street directory open the same Quill note. It says A+B changes the lens and A inspects lots. The available opening map supports discrete site selection and B for Station. A+B left its lens unchanged. After repair, City exposes a different map with a working A+B Lens command. The Core heading also says “Until repair A Read” while its footer shows “A Open,” even with House selected. [Opening Core](lcd/14-core-before-repair.png) · [Street help](lcd/18-street-directory.png) · [Later city lens](lcd/probe-city-after-repair-chord.png)
- **Medium. The loan confirmation leaves an immediate payment implicit.** The terms show $64 Advance, $72 Total due and One quarter Per sale. The supplier payment and usable balance first appear after Sign the note. The lift purchase handles this more clearly with explicit cash before and after and a working cancel. [Terms](lcd/28-loan-terms.png) · [Receipt](lcd/31-loan-signed.png) · [Repair preview](lcd/34-repair-review.png)
- **Low. The advertised save exit takes an extra input.** A on “Close the journal” returns to the Journal and shows Saved 0. Down then moves the Journal selection. A further B leaves the Journal. [Advertised exit](lcd/39-save-confirmation.png) · [Actual destination](lcd/40-close-the-journal.png)
- **Low. The repair preview and menu titles give B different destinations.** The preview says “THEN B OPENS HOUSE.” B from the mine opens Nine Bells, the pit menu. Select > Go > House opens a distinct hub actually titled House. [Repair preview](lcd/34-repair-review.png) · [Nine Bells](lcd/51-underground-b.png) · [House](lcd/65-house-after-repair.png)
- **Low. The active task and early wayfinding pull in different directions.** Inez says to find a buyer. The map says “Wait here for post,” and the banker says “Wait in the square,” with no Square label on the four-site map. Opening the station and selecting Stay in town worked. The mine arrival has no input legend with Tutorial Off. The bank receipt's lift instruction made A a reasonable first try. [Inez](lcd/03-inez.png) · [Map](lcd/09-saint-orra.png) · [Bank before news](lcd/23-bank-before-post.png) · [Mine arrival](lcd/32-mine-before-repair.png)

## Reproduce

Run from the workspace root. The script copies the ROM to a temporary directory, makes the fresh controller probes, plays the route, and boots again with the cartridge save it created. The output folder receives native LCD captures.

```sh
python3 -B \
  acceptance/undertaking-edition/playtests/round1/first/replay.py \
  /path/to/harbor2/undertaking.gbc \
  /path/to/repro
```
