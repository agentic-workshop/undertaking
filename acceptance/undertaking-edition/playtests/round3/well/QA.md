# Saint’s Well opening and first Stag case

**Result.** The opening lift repair, trip to the full-city Well and first Stag testimony all passed. Two Journal instructions gave incomplete or misleading guidance during the opening.

Played the Undertaking title screen’s Build 001 from a clean cartridge boot in PyBoy, as a player familiar with strategy games and new to Undertaking. Enabled the tutorial at **A New Deed** with **B** and kept seed `3A1A`. Used only the D-pad, A, B, Start and Select, with on-screen guidance. ROM SHA-256 `66b4ab17b3b59e895bcdde469bdac2b87155c976141fefcb04e8e1a8f7521a86`.

## Controller route

| Task | Expected from the screen | Observed |
| --- | --- | --- |
| Learn the first mine and exit | Quill puts the cursor on the lift and says to move down four and left three to find the drill. A opens orders. | Those movements reached the drill and A opened its orders. B closed the orders. Returning to the surface lift at X 10, depth 4 and pressing A exposed **House and Town** as its first action. A opened Inez’s page, and A on **Ride to Saint Orra** opened the introductory town map. [Surface lift orders](lcd/01-lift-context.png) |
| Follow Inez’s post | Inez and Quill both say to wait on the town map. | The post arrived without another button press during the replay’s 2,400-frame wait. It gave the $52 drum and $12 fitting costs. A on **Find a lender in town** returned to the map. Up from Central Station highlighted Cinder Club. Left highlighted Saint’s Well. A opened the Well. [Post](lcd/02-post.png) |
| Finance and fit the drum | The Well offers an $80 advance for the proceeds of the first three loads. The signed offer sends the owner to the lift for **Repair**. | A on **Give my word** paid the $52 supplier charge and showed a $70 till. A on **Return to the mine** put the cursor on the surface lift. A there opened **Repair $12**. A reviewed the charge and another A confirmed it, reducing the till to $58. [Terms](lcd/03-well-terms.png), [signed offer](lcd/04-well-signed.png), [repair order](lcd/05-repair-lift.png) |
| Reach the Well in the full city | Quill’s post-repair note names **City map** on the lift and gives the alternate **Select → Go → City** route. The street note says to move Up from Exchange F7 to Saint’s Well E7. | A on the repaired lift now showed **Mine Coal Orders, Inspect, City Map, Study Armour**. A on **City Map** opened the street tutorial and placed the pointer on Exchange F7. Up reached Saint’s Well E7. A opened the Well’s away screen. **Review journey to Orra → Set out** travelled two shifts and put the pointer back on E7. A again opened the investigation picker. [Mine exit guidance](lcd/06-city-guidance.png), [street directions](lcd/07-street-directions.png), [away screen](lcd/08-away-at-well.png), [investigations](lcd/09-investigation-picker.png) |
| Start the first Stag case | The Hollow Stag lists **A Gate for One Cow** first. The case tells the player to walk with the drover at Old Mercy. | Down to **Stag**, then A twice opened the file. **Route to Old Mercy → Set out** returned to the same file with **Here Old Mercy**. **Walk with the drover → Sign** cost $2 and gave a House Record marked **First testimony**. Returning to the file advanced the available action to **Salt the bare hinge**. [Case file](lcd/10-first-stag-case.png), [first testimony](lcd/11-stag-first-testimony.png) |
| Check the city and help controls | A+B changes the map lens. Start opens Journal. Select opens Core. | From the case, Select opened Core, and **Go → City** returned to the Well’s map pointer. A+B changed the view to the labelled overview and kept E7 selected. Start opened Journal from both the case and the city overview. B stepped back from **Menu controls** to Guide, then returned to the case at the same selection. [Menu controls](lcd/12-journal-controls.png), [city overview](lcd/13-city-overview.png) |

## Onboarding findings

1. **The Journal gives different save milestones.** It says “Save after your first trip” and still has no Save action after arriving on the initial town map. Journal → Menu controls says saving unlocks after the drum is fitted. A second fresh run confirmed **Save to cartridge** appeared immediately after the repair, before entering the full city. [Journal after first ride](lcd/14-journal-after-first-ride.png), [Journal after drum fitting](lcd/15-journal-after-drum.png)
2. **Mine B first opens Inez’s page.** Journal → Menu controls, page 2, says “In the mine, press B to open Mine books.” Before repair, after closing Journal, B in the live mine returned to Inez’s opening page with the ride and pit choices. After repair, B opened the **Your House** tutorial on first use, then Inez’s house menu. A on **Open the pit books** opened the books. A at the lift was a working exit throughout. [Inez’s post-repair menu](lcd/16-live-mine-b-opens-house.png)
3. **Linked words share Down with the tutorial’s next page.** In **Follow the freight**, Down highlighted links on page 1 before the next press eventually reached page 2. Page 2 carries both ways out of the repaired mine. B on page 1 advances to play with that guidance still unread.

The run ended its case actions after the first testimony, with the file open on **Salt the bare hinge**.

## Replay

From this directory, run with PyBoy and Pillow available:

```sh
python3 -B replay.py --rom /path/to/undertaking.gbc --out /tmp/well-replay-lcd
```

The replay copies only the ROM into a temporary directory for each fresh boot. It plays the recorded route, then repeats the opening to check the Journal and mine controls. Two clean replays produced 16 identical native 160 × 144 PNGs. The archived images are from the verified replay.
