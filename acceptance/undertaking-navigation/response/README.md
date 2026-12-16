# The drill hand and the first intrusion

[Try the save](practice/before-the-fungus.sav) · [Watch the encounter with sound](../release/Before-the-Fungus.mp4) · [Open the guide at the defence lesson](../release/Undertaking-Power-Menu.pdf#page=13)

This is the crew response tested on the Power Menu cartridge `49d1a0f7`. At Nine Bells choose **Take command**. From the lift move left three times and down four times. Press A+B to change the lens. Leave the controls alone for about 30 seconds. A hand at the left drill warns the crew, steps clear and fires. The fungus flashes on a hit. A burst of copper chips marks a hit on the drill. After the fight, press A and choose **Info** to check the drill.

| The hand spots a fungus | The hand responds | The drill survives |
| --- | --- | --- |
| ![The warning over the left drill](practice/3x/speech-fungus.png) | ![A blue flash on the fungus](practice/3x/hand-strikes.png) | ![The drill is staffed, cutting and at four health](practice/3x/drill-info.png) |

## What the hand can do

A paid hand at an intact drill or heavy drill can respond within three squares on the same connected gallery. A vacant post, a broken drill or suspended labour service provides no response. A gap, a different level or an intruder beyond reach also rules out a shot. An idle hand supplies no cover. The tower crew operates the tower.

The person remains assigned and on the payroll. Each hit removes one health. The drill stops cutting, keeps its progress and resumes after the hand returns. The game resolves existing tower and creature hits before the hand acts. If the drill breaks first, its hand cannot finish a strike that tick. Several defenders can attack, and there is only one kill reward. The [simulation tests](simulation/README.md) cover interruptions, duplicate kills, posted hands and removal of a machine. The [animation check](animation/README.md) verifies both directions and both lenses. It uses background patterns for the hand so the extra motion takes zero additional hardware sprites.

The live encounters in [practice 06](practice/README.md) begin from one ordinary signed journal. Both lenses recorded six hits on mine ticks 459, 471, 483, 495, 507 and 519. The fungus appeared at tick 450. The drill resumed at 522 and cut two more ore at 534. It finished at 4/12 HP. One recording uses the saved journal. A second signs it again from the opening and then plays it back. The MP4 files and [event reports](film/natural.json) matched byte for byte. The movie has 1,868 consecutive frames and 48 kHz cartridge audio. The [short silent animation](../release/Undertaking-Defence.gif) uses the separate rank V setup below.

## Research and opportunity cost

In Core open **Work → Patents and research → Svc → Discipline**. The patent works across the House. Each rank requires Recruiting of that rank. At higher levels check Mentoring on the Recruiting page. In [file 03](research/lesson.json), the House starts with $39. Buy Recruiting I for $12 and Discipline I for $17. You end with $10 after half a shift. The [all-rank controller test](research/evidence.json) starts with a funded copy so it can buy every prerequisite and all five ranks. It saves, reloads, and checks the same rank in two mines.

| Discipline | Cost of this rank | Delay between hits | Fungus falls at tick | Drill HP left | Ticks off the drill | Ore cut |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Untrained | $0 | 12 | 63 | 2 | 65 | 4 |
| I | $17 | 11 | 58 | 2 | 60 | 4 |
| II | $26 | 10 | 53 | 4 | 55 | 6 |
| III | $39 | 9 | 48 | 4 | 50 | 6 |
| IV | $56 | 8 | 43 | 6 | 45 | 6 |
| V | $77 | 7 | 38 | 6 | 40 | 6 |

The [17 controlled cases](integration/comparison.md) start a six-health fungus next to the facility, with timings chosen to isolate the defence. A quiet drill cut 12 ore in the same test window. With a vacant post or an unpaid crew, the drill broke. The turret stopped the fungus at tick 28 with 8/12 drill health left. The tower trial posted the hand to the tower and left the drill empty. Each funded case paid the same $16 in wages. These are comparison results for one setup. Practice 06 starts before the creature appears and gives it a different approach.

## Other shifts

On an away shift the existing Wilds check can cause an incident. A paid drill post can reduce its severity by one when there is no working turret cover, the mine owes nothing and its till covers the full away payroll. The highest severity a crew can affect is 1 plus its Discipline rank. At rank II a 3 falls to 2 and a 4 passes through. The chance of an incident remains unchanged. Inspect **Wilds** on the Risk sheet to see the current limit. The result travels in the ordinary report. [Twenty-nine checks](away/report.json) cover all six ranks, short wages, debt, other protections, sites, other hazards and the delayed report.

## What the player sees and hears

- [Speech](../voices/lines/README.md) draws from 168 lines in 27 groups. A post can talk about a cut or sale, a low till, poor light, a stalled cart, the approaching creature and the return to work. Urgent events take priority. The visual response can proceed when there is no room to show a whole bubble.
- [Damage](../plant/README.md) gets a short burst at the machine. The persistent cross marks a broken plant. Two bars mean it has stopped for another reason. Choose Info to check the reason before spending money.
- [Sound](audio/README.md) uses a brief high accent for the hand and a deeper one for a machine hit. One tick can play one accent. Equipment damage has priority. Reading a creature card, the later debris frames, pause and mute cannot retrigger a hit.
- [Creature cards](../creatures/README.md) show the actual form, current health and behaviour of the selected target. A crowded square first lets the player choose the target. B returns to the same field view.
