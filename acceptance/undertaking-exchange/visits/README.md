# Six saved shifts

[Download the player and six battery saves](1d7fb4c5/Undertaking-Saved-Shifts-1d7fb4c5.zip?raw=1) · [Main cartridge and guide](../README.md)

Open **Saved-shifts.html**, move left or right and choose with **A**. **B** shows the steps. From the title press A on **Enter** and A on **Resume**. The book above the screen holds the route while you play. Use Z and X on a keyboard. A+B is a simultaneous press.

Each visit starts from an ordinary journal. Your regular browser save stays separate. To keep a visit, save through the House Journal and choose **Export .sav** in the book before closing or reloading. Reload to visit a different shift. For hardware, preserve your own battery file before loading any of these 8 KiB saves with cartridge 1d7fb4c5.

| Shift | At your desk | Decision |
| --- | --- | --- |
| [22 · Council by gaslight](1d7fb4c5/journals/lamps.sav?raw=1) | ![Council frontage](1d7fb4c5/journals/lamps.png) | Two purchases and gas lamps have cut $4 from the canvassing bill. Go to C4 and secure the third supporter. |
| [18 · The missing link](1d7fb4c5/journals/junction.sav?raw=1) | ![Disconnected track](1d7fb4c5/journals/junction.png) | A branch has no connection to town. Extend it from Dove Relay to Saint Orra for $20 and see Cinder move again. |
| [19 · Harrow Avenue](1d7fb4c5/journals/rents.sav?raw=1) | ![Rents halted](1d7fb4c5/journals/rents.png) | The Glassworks reopened but the ward has no support. Restore rent by winning back its residents. |
| [94 · Nine Bells](1d7fb4c5/journals/pit.sav?raw=1) | ![Cart and lift at 3×](1d7fb4c5/journals/pit.png) | Watch the two galleries work. Extending the shaft to depth 16 costs $9 from the pit till. A shift passes while you look. |
| [64 · The glut](1d7fb4c5/journals/surplus.sav?raw=1) | ![Cinder quote](1d7fb4c5/journals/surplus.png) | Sell 23 Cinder for $138 and keep five for the furnaces. Try a different order and compare the new balances. |
| [42 · The eve of the vote](1d7fb4c5/journals/election.sav?raw=1) | ![Council](1d7fb4c5/journals/election.png) | The House has three votes, a Seal and no surety to pay. Stand for Lord Provost at B5. |

## Evidence and reproduction

The [desktop](1d7fb4c5/checks/desktop-picker.png) and [touch](1d7fb4c5/checks/touch-route.png) selectors use the cartridge's typesetter and real 160 × 144 captures. The [browser report](1d7fb4c5/checks/browser.json) compares the six preview frames and signed saves with the cartridge and ordinary player. Existing storage and the backup were checked in a second tab. Visits never write to either. The six journals and directions are extra files for testing. The game and the primary player are unchanged.

From this release checkout, build the ordinary player first. Set REPLAY_PYTHON to the PyBoy interpreter and use Python 3 with Playwright for the browser test. Choose a fresh output folder for the new files.

```sh
make -C mine campaign-player
v=acceptance/undertaking-exchange/visits
out=$(mktemp -d)
for story in railways city mine
do
  "$REPLAY_PYTHON" -B "$v/$story.py" --out "$out/journals"
done
node mine/campaign/player/visits.mjs --build mine/build/campaign --visits "$out/journals" --output "$out/Saved-shifts.html"
python3 -B "$v/browser.py" --player "$out/Saved-shifts.html" --visits "$out/journals" --out "$out/checks"
python3 -B "$v/package.py" --visits "$out/journals" --player "$out/Saved-shifts.html" --proof "$out/checks/browser.json" --out "$out/shifts.zip"
cmp "$out/shifts.zip" "$v/1d7fb4c5/Undertaking-Saved-Shifts-1d7fb4c5.zip"
```
