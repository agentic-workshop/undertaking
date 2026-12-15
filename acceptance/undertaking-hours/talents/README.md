# ONO-215 tactical kit

The House of Hours records one Order and one Drill per retained officer in the existing kit byte. A promotion, earned service level, House patent and compatible vocation or disposition govern each choice. Effect depends on the recorded post or office. The kit shows the current choice, the next unmet requirement and the skill-specific Codex entry. Reviewing a replacement shows what it will replace before confirmation.

## Observations

| Matched fixture | House of Hours host result |
| --- | --- |
| Earning and replacing | Rank, service, study and vocation gates refused changes without changing the realm. A Methodical Ward recruit earned Lamp Round with the same course and promotion as a Mine recruit. Replacing the Order preserved the Drill. Removal and replacement kept the other slot intact. Invalid kit nibbles failed validation. |
| Working posts | Lamp Round reduced Darkness from 26 to 20 tickets. Scout Line and Ward Hearing removed six matching tickets in their fixtures. Night Watch removed three Crime tickets and replacing Scout Line restored the Wilds tickets. Hired Guard reduced the same incident from force 5 to 4 with an identical RNG state afterwards. An unreported vacancy retained its filed forecast and lost its live protection. |
| Ore and hardware | An away crew at Red Pit extracted 3 ore. Adding Drill Roster increased extraction to 4. Equipping Cargo Tally alongside it and fitting the loading crane increased extraction to 5. Payroll was $2 and the seam lost exactly the produced ore each time. A staffed crane also added $2 to an open Relay; a fault or missing live officer disabled it. |
| Civic and service | Petition Docket raised a paid audience from 64 to 65 standing while serving as Envoy. Wage Book lowered a repair quote from $9 to $8 with the Purse posting. Swapping Open Books for Shared Table traded a higher corruption gain for two additional loyalty. Second Survey reduced the same shaft order from $6 to $4 at the mine appointment. |
| Native page builders | Built 180 kit, confirmation and Codex cards. The widest row was 146 px and the widest option was 116 px. Both choices and reviews used the production row builders and left the realm byte-identical. |

The [host check](check.c) uses the production model, native row composition, RNG, shift extraction, crew payroll, fuel and plan quotes. The fixture supplies two known recruit dispositions and omits rail, paper delivery and personal command. Controller navigation, save and restore, browser playback and physical cartridge execution remain for integrated testing. GBDK compiled `talents.c` to 2,647 bytes and `tactics.c` to 4,030 bytes in independent banks, both with empty data and initialized sections.

## Reproduce

From the repository root, with the generated Trial `face.h` present:

```sh
talents_out=$(mktemp -d /private/tmp/hrs-talents.XXXXXXXX)
cc -std=c99 -Wall -Wextra -Werror -pedantic \
  -ffunction-sections -fdata-sections -Wl,-dead_strip \
  -DMINE_HOURS -DMINE_TRIAL -DMINE_HOUSE -DMINE_CAMPAIGN \
  -Imine/src -Imine/campaign -Imine/house -Imine/build/campaign-trial \
  acceptance/undertaking-hours/talents/check.c \
  mine/campaign/hours/{talents,tactics,leaders,careers,research,science,risk,security,gear,standing,loyalty,crews,fuel,geology,plans,engineering}.c \
  mine/campaign/{survey,reach,shifts}.c \
  mine/src/{sim,sim_freight,world,world_sites,world_ore,placement}.c \
  -o "$talents_out/check"
"$talents_out/check"

talents_lcc="$HOME/Library/Application Support/modretro-chromatic/toolchain/.local/gbdk/bin/lcc"
"$talents_lcc" -DMINE_BANKED_ROM -DMINE_HOURS -DMINE_TRIAL -DMINE_HOUSE -DMINE_CAMPAIGN \
  -Imine/src -Imine/campaign -Imine/house -Imine/build/campaign-trial \
  -Wf-bo70 -c -o "$talents_out/talents.o" mine/campaign/hours/talents.c
"$talents_lcc" -DMINE_BANKED_ROM -DMINE_HOURS -DMINE_TRIAL -DMINE_HOUSE -DMINE_CAMPAIGN \
  -Imine/src -Imine/campaign -Imine/house -Imine/build/campaign-trial \
  -Wf-bo71 -c -o "$talents_out/tactics.o" mine/campaign/hours/tactics.c
```
