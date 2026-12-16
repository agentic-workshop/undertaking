# Staff and patrol acceptance

ONO-269 gives named qualifications their own reader links and gives hiring, appointment, recall and patrol purchases explicit actions. The [before replay](../before/house/report.md) found an incumbent appointment that took a quarter, a named trait that opened general help, and a priced patrol row that opened a glossary.

- The interview, officer card and Work record open the definition of the actual quirk. Experience opens its own definition. The tactical kit and equipped-skill sheet use the ID of the named skill. Veteran traits show their exact authority gain and loss on the Work record. [Hiring and officer cards](../../../mine/campaign/hours/roster.c), [Work sheet](../../../mine/campaign/hours/profiles.c), [skills](../../../mine/campaign/hours/tactics.c)
- Choosing an appointment from a new retainer receipt opens that officer's working posts. Unleased posts display their status, and the current post is identified separately from a replacement or recall. The holding roster identifies the incumbent and offers only other officers for appointment. The quote and the settlement handler both refuse an unchanged appointment. [Roster and appointment review](../../../mine/campaign/hours/roster.c), [settlement guard](../../../mine/campaign/estates.c), [clock settlement](../../../mine/campaign/sleeper.c)
- On site, Protection lists one `Hire patrol $12` action. Its quote names two checks, shows the expected odds, and says that a quiet check uses coverage. The checks-left row opens the Patrol explanation. Holding sheets and forecasts link to service or explain risk without offering a second patrol purchase. [Service and Protection](../../../mine/campaign/land.c), [forecast and quote](../../../mine/campaign/hours/watch.c), [holding sheets](../../../mine/campaign/hours/sheets.c)

## Native controller results

The [replay](people-check.py) loaded an untouched `a-spare-hand` save for each route in PyBoy. It used pad presses for all changes and recorded state and frame hashes in the [private build result](people-native.json).

| Controller step | Observed |
| --- | --- |
| Open Inez Shaw's steward roster at Nine Bells | Inez was shown as already serving. No appointment for her existing post was offered. House cash was $27 at shift 2, with 0 quarters spent. |
| Open Lamp Round from Inez's kit | The reader titled the article Lamp Round. B restored that skill row. |
| Read Practical from Ansel Beck's interview | A opened the specific Practical topic ID. B restored the Practical row. The private build used provisional civic IDs, so this check verified the route and the return position. |
| Review, cancel, reopen and sign Ansel's retainer | Cancellation preserved cash, clock and selection. Signing cost $14 and one quarter. Inez still held the Nine Bells post. |
| Choose an appointment from the retainer receipt | One A opened Ansel's working posts with his status and unleased holdings visible. B restored the receipt. |
| Review, cancel and sign the Nine Bells appointment | The quote named Inez as current and Ansel as incoming. Cancel restored the same row and left the shift, cash and steward unchanged. A second B restored Ansel's receipt with his correct name. Signing cost one quarter and $0, placing Ansel at Nine Bells with $13 in House cash. |
| Read Patrol and cancel its purchase | The checks-left row opened the Patrol explanation. The single priced action opened the $12 two-check quote. B returned to that priced action without spending cash or time. |
| Reopen and sign the patrol | The House moved from $27 to $15, spent one quarter and gained two patrol checks. |

I checked 403 changed text combinations against the generated font advances, including every candidate name on the occupant and appointment rows. The widest checked option measured 132 pixels against the 145-pixel budget. The widest checked text measured 137 pixels against the 150-pixel budget.

The replay result covers the private feature build. That build applied the proposed receipt return rule and used temporary civic IDs so the staff routes could be exercised while the full reader and controller were being integrated. The release qualification must replay the route with the generated Practical topic ID from its own link.

```sh
python3 -B acceptance/undertaking-navigation/writing/people-check.py \
  --rom mine/build/campaign-hours/undertaking.gbc \
  --out /private/tmp/undertaking-people-check \
  --practical-topic "<linked HI_QUIRK_0 value>"
```
