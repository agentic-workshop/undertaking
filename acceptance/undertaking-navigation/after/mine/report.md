# Nine Bells navigation playtest

The mine was playable from the saved journal. I could compare House money with the pit till, decline a transfer that would leave wages unpaid, diagnose the staffed drill, and go straight to the House from several levels of help. I also inspected a live Giant fungus. Its Bestiary entry described the threat, but the portrait covered text on the second page and on a linked Field Note in the `panels1` ROM.

I used the pad and the cartridge LCD with two existing journals. The first was `a-spare-hand.sav` at Shift 2. The second was `the-cavern-watch.sav` at Shift 66. I signed no orders and left both journals intact. Screen names below refer to the replay output.

## The early mine

| What I tried | What the cartridge showed |
| --- | --- |
| Resume the journal | The title highlighted **Enter**. I pressed A and still saw the title while it was preparing the next screen. Waiting longer in a repeat confirmed A alone reaches **A Return Ticket**. Start also opened it in the cavern run. A on **Resume the House** opened Nine Bells with **Mine works** selected and **Pit till $28** beside it. |
| Find the two accounts | A on **Mine works** displayed **House $27** and **Mine $28** on the same line. The transfer rows showed amounts and switched the footer from **A Open** to **A Review** as I moved onto them. See `06-mine-works.png`. |
| Compare **Send spare cash** with **Send all to House** | **Send spare cash** quoted a $14 transfer, $14 left against $8 payroll and one order quarter. It explained that the mine keeps one payroll plus $6 and that I could still spend that money in the mine. B restored that row. **Send all to House** quoted $28, $0 left and an $8 shortfall. It warned that the mine might need credit and that unpaid crews can stop work. **Cancel transfer** had initial focus. A declined and restored the transfer row with both balances unchanged at $27 and $28. See `13-spare-review.png`, `15-all-review.png` and `16-unsafe-default.png`. |
| Find the mine’s numbers | **Pit statement** opened **Holding statement / Accounts**. **Read the statement** showed filed Shift 2, report age 0, mine till $28, 55 under the drills and two ore sold. **Mine sheet** on the **Work** tab called this the **Last statement**. **Mine status and costs** opened a reading with House $27, ore at drills 55, ichor held 2 and Inez Shaw. Left and Right did not reveal cost pages there. The two links opened definitions for **Drill** and **Steward**. The three live pages were in a separate **Mine Command / Mine Status** view. See `31-status.png`, `37-accounts.png`, `52-worksheet-tab.png` and the live readings in the second session. |
| Inspect the drill | **Take command** put the cursor on the lift at column 10, depth 4. Down four and Left three place it over the drill at column 7, depth 8. I overshot the gallery by two squares while looking, then went back up. A displayed **Drill** orders. I briefly selected **Rail**, got the $4 quote and cancelled with B. Down to **Info** and A showed **HP 12/12, L2, staffed**, Ironstone grade 1, 55 left at $5/ore and **Cutting**, so I left its staffing alone. The field clock advanced into Shift 3 during the search. See `80-field-context.png`, `91-rail-quote.png` and `94-drill-info.png`. |
| Learn what to check if the drill stops | **A [i] Crews** opened **Staffed machine**. It explained assignment and gave checks for a staffed but idle drill. Down moved across the underlined terms, including repeated terms, and A opened a definition. I followed **bunker**, then **boiler**. B restored the link on each prior note and then the drill Info at column 7, depth 8. The number in the shift dial remained 3 during this help route. See `96-drill-info-read.png`, `106-staffed-bunker.png` through `115-drill-info-restored.png`. |
| Get home from help | The mine pause footer had already shown **SELECT CORE**. I used Select from a nested **Drill** note even though its own footer listed A, B and Up/Down. **Core / Go** opened with **House** in the first row and **Nine Bells** listed separately. A went straight to the House, which still held $27. B from House returned to Core. B again restored the same nested **Drill** note and link. I also tried B from Core on the **Boiler** note, with the same result. See `109-boiler-note.png` through `111-nested-back.png` and `118-drill-note.png` through `122-core-back-to-drill-note.png`. |

## The cavern watch

1. I resumed Shift 66 and chose **Take command**. One yellow shape at column 8, depth 12 turned out to be a drill. Farther down, a red cap appeared by the shaft during Shift 67 and the HUD showed one hostile. From column 8, depth 28, Up four and Right twice placed the cursor on it. See `c12-wait.png` and `c21-aim.png`.
2. A opened **SHAFT TIP**, with a $12 **Sink** quote first and **Info** second. Down, A on **Info** opened **BESTIARY / Giant fungus**. It showed **Health 4/13**, **Hit strength 3**, **Shoves** and **Page 1 of 2**. The page said the creature can shove smaller creatures or moving carts. The square’s menu gave me no indication that Info would inspect the creature. See `c22-creature-order.png` and `c24-giant-fungus.png`.
3. Down selected **creature** in the text. A opened **Cave creature**, where the Giant fungus portrait covered the upper left of the note. B restored the Bestiary and its **creature** focus. The next B returned directly to terrain with the cursor on column 10, depth 24. After reopening the live entry, four Down presses got to page 2. Its header read **FIELD NOTES 2/2**, and the same portrait covered part of its title and first lines. See `c27-giant-fungus-link.png` to `c29-return-square.png`, and `c32-live-info.png` to `c33-page-two.png`.
4. From the field I opened **Shift Paused / House Journal / Options**. B restored **Shift Paused** with **House Journal** highlighted and the fire timer still 27. Select opened Core. **Go / Mine commands / Crew Register** opened **Crew / Stations**. The register identified four hands, zero idle and two vacancies, including the drill at 7,8. B restored the Crew Register row. See `c35-shift-paused.png` to `c38-journal-back.png` and `c45-mine-commands.png` to `c51-register-back.png`.
5. **Mine Command / Mine Status**, then Right twice, showed the live **Accounts** and **Mine Readings**. Accounts showed $16 payroll due. Mine Readings showed fire 27, bunker 28, one hostile and **Truck out on delivery**. A on Fuel then A on the **bunker** link showed how the coal store works. The note’s second page told me to read the bunker before ordering. I still had to find the Fuel locker independently, so I used Select and A to go home. See `c52-live-status.png` to `c61-home.png`.

## Compared with the earlier Shift 2 playtest

- The earlier player had to wrap through the pit menu to **House and town**, land at Nine Bells and use Select again. Core now presents House and Nine Bells as separate destinations and opens from help. The help footer still leaves Select undisclosed.
- The earlier Options detour returned to Nine Bells and a later B restarted pit work. I returned to the same paused row with the timer held.
- The former **Staffed** and **Fuel** help pages ended with B Back. Their links now lead to related definitions and B preserves the link. The demonstrated paths still require a separate trip to Crew Register or Fuel locker to see live numbers or take action. Core exposes **Mine commands**, while **Staff** leads to the company roster.
- The filed report gives its shift and age. The live reading gives the current truck state. The holding’s **Mine status and costs** row did not show costs on its first screen, so I still had to look elsewhere.
- I checked quarter and payroll exposure in transfer review and declined the transfer. This pass left **Work a shift** unused, so it does not verify the earlier explicit shift result finding.

## Replay and verdict

The observed ROM has SHA-256 `5cd0c4e95e987c90e42442ae97c5f86fff2e3e72ec73de2a23ee93b12ccf2d50`. The Shift 2 route took 146 presses across 5,902 emulated frames, including boot. The cavern route took 93 presses across 5,344 frames. The replay loads journals from the lesson checkpoint directory and stops PyBoy without saving.

```sh
python3 acceptance/undertaking-navigation/after/mine/replay.py \
  --rom /path/to/undertaking.gbc \
  --out /path/to/mine-replay
```

The replay produces 175 native LCD PNGs and `replay.json` with the raw controller sequence and hashes. All 173 captures shared by two runs matched byte for byte. On the observed ROM, both screenshot checks fail as expected. The linked Cave creature note and the Giant fungus second page each retain all 1,221 portrait pixels in the area that should show Field Notes text. The check requires the portrait colors to clear and note ink to appear in that area. The main creature entry must show the portrait before the transition. These checks used captured LCD pixels only.
