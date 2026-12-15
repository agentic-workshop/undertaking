# House of Hours civic petitions

ONO-197 adds six investigations to the [Civic casebook](../../../mine/campaign/hours/stories/petitions.mjs). A company wage ledger, crowded railway, dust illness, mortgage record, burial pledge and disputed load of props carry the story from the pay window to an official hearing. The blue tally and payroll record suggest the Bell Below. The old footway suggests the Hollow Stag. Dust plates and a coat claimed by two families suggest the Moth Queen. Wage fraud, false invoices, industrial exposure and missing papers give the witnesses reasons to dispute those accounts.

| Case | Who gains from either verdict | Material committed and another way to use it |
| --- | --- | --- |
| 18 · Bread on the Tally | Coin wages give the widow control of her pay. A guarantee keeps the bakehouse open and protects Glassworks credit. | Cinder opens the frozen tally box. It can go to fuel or Glassmaking. |
| 19 · The Standing Fare | A reserved carriage gives the shift a ride. A Sunday path keeps freight moving and preserves Ames's toll. | Salt marks the buried footway. It can become Glass or Tonic. |
| 20 · The Dust Register | Public recognition lets workers claim for dust disease. The private ward treats patients already admitted and preserves Physic Row's fever account. | Glass takes the dust impression and can become Coil. Tonic pays for the private ward and can be offered at Ash Chapel. |
| 21 · Keys for Bare Rock | Arno's suit leaves the tenants eligible for council lodgings. A Bank guarantee keeps them in new homes with a second deposit. | Seal proves the older stamp. It can be held for the election or a summit bargain. |
| 22 · The Pledged Pew | A hearing recognizes both families' claims and recovers duplicate dues. Rill's common burial protects the families' privacy and the Chapel's trustee. | Glass holds the curled evidence flat. It can be kept for a Warden offering. |
| 23 · The Weight of a Name | A safety hearing calls in workers' evidence and makes the owners answer for the timber. The repair bond pays for sound props and leaves the false shift roll in force. | Coil restores the freight wire. It can be made into a Seal or kept for a Warden offering. |

Both opening files accept a player with an empty casebook at Saint Orra and Dove Relay. Their complete trails need one unit each of Cinder and Salt and cost $22 for the two cheaper verdicts or $26 for the two costlier ones, before travel and acquiring the goods. The opening routes use ordinary stations. The late trail requires a second pit and signed findings from 19 and 22. Arno's court offer requires Seal Court standing of 42. A Bank guarantee is available with lower standing.

Bell testimony 4.0 discounts Moss's comparison. Stag verdict 11.0 discounts Arno's suit. Either Moth verdict in case 14 enables the public burial hearing, and 14.0 pays part of its filing fee. Either Bell verdict in case 2 lets Shaw open her public hearing, and 2.0 pays part of its hearing fee. The Chapel settlement and repair bond are available without those cross-cycle verdicts.

## Executed checks

- The production content compiler checked the complete 24-case docket, including 72 stages and 48 verdicts. It verified the schema and measured copy against the cartridge font and row limits. The native compiler separately built the petition docket as a 5,860-byte code bank.
- The [host model](model.c) ran both verdict paths against the production petition rules, payment ledger, reputation engine and awakening check. Both closed all six petitions by fixture turn 24, with no Council vote, summit visit or crisis. The fixture verified quote purity, refused orders, each material debit, faction impacts, and single acquisition of each relic. The [transcript](model.txt) records the 12 outcomes.
- The host starts with $120, one pit and neutral standing. It supplies station arrivals, refined and raw goods, a second pit, Archives rank II, cross-cycle results and a minimal relic bit writer. Its prices exclude travel and acquiring supplies. Controller navigation, rendered screens, actual travel and trade, hardware and persistent journals require integrated campaign evidence.

Run from the repository root on macOS.

```sh
out=$(mktemp -d /private/tmp/petitions.XXXXXX)
headers=(-Imine/src -Imine/campaign -Imine/campaign/hours -Imine/house -Imine/build/campaign-trial)
defs=(-DMINE_HOURS -DMINE_TRIAL -DMINE_HOUSE -DMINE_CAMPAIGN)
node --check mine/campaign/hours/stories/petitions.mjs
node mine/campaign/hours/docket.mjs --check
node mine/campaign/hours/docket.mjs --story petitions "$out/bank.c"
cc -std=c99 -Wall -Wextra -Werror -pedantic -ffunction-sections -fdata-sections \
  -Wl,-dead_strip "${headers[@]}" "${defs[@]}" -o "$out/model" \
  acceptance/undertaking-hours/petitions/model.c mine/campaign/hours/cases.c \
  mine/campaign/hours/standing.c mine/campaign/survey.c mine/campaign/sleeper.c "$out/bank.c"
"$out/model"
"$HOME/Library/Application Support/modretro-chromatic/toolchain/.local/gbdk/bin/lcc" \
  -DMINE_BANKED_ROM "${headers[@]}" "${defs[@]}" -Wf-bo70 -c -o "$out/bank.o" "$out/bank.c"
rg '^A _CODE_70 ' "$out/bank.o"
```
