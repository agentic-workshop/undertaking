# ONO-195 · The Hollow Stag's disputed crossings

Undertaking, the House of Hours (`MINE_HOURS`). Cases 6–11 follow a drover's right into a hunting inheritance, a fatal train order, a drowned roadway, a stolen mile and a trespass committed by the House's own ancestor. The Stag wants a road kept open across deeds and generations. No testimony identifies the deed's Sleeper.

| File | Evidence earned | Verdict 0 | Verdict 1 |
| --- | --- | --- | --- |
| A Gate for One Cow | Salt impression at the home pit | $6 to keep the drove lane. Pay carts lose the yard turn. | $4 for a town stall. Mrs Peel gives up the path and walks farther. |
| The Widow's Hound | Cinder exposes the inherited horn's inscription | $7 to give Peel the hunt. The House pays when the Marquis withdraws. | $5 for Peel's pension. The hunt and the spring risk stay with the shepherds. |
| Droz's Third Signal | Red Pit title and Glass for the signal lamp | $8 to file the order. The crew keeps its defence and the coal run slows. | $6 and a Coil for safer service. The Board's responsibility stays private. |
| The Drowned Lane | Drainage patent and Coil to locate the sluice | $8 to uncover the old road and sandbag threatened cellars. | $6 to preserve the dry bank and fund a ferry. Drovers pay to cross. |
| The Hungry Mile | Active rail service and Salt to trace the erased road | $8 and a Seal to return the mile. Freight must take the long way. | $7 and Glass to provide a footbridge. The road stays closed to herds. |
| The Road as Witness | Salt at the survey pin and one Council vote | $10 and a Seal to recognise passage. The House bears damages and moves its fences. | $9 and a Seal for one winter lane. The bond survives and the Stag comes back. |

Either verdict advances the Stag chain. Publishing Corda's roll in Bell case 0 lowers the drowned lane survey from $5 to $3. Returning the drove mile in Stag case 10 lowers the ward testimony in case 11 from $6 to $3. The case rules apply the real quoted costs, good consumption, faction changes and heirloom award. The outcomes give the consequences for the roads, trains and estates in the story.

## Evidence

- Docket validation passed for six cases, 18 stages and 12 verdicts. The production generator measured native glyphs for every label and wrapped prose.
- The generated Stag docket compiled through host C99 syntax checking and GBDK. The banked code area occupied `0x166A` bytes.
- The isolated [case model](model.c) used the real case kernel and generated Stag docket with fixture adapters for the economy, votes, standing and relic award latch. All 64 Stag verdict sequences ran under both Bell verdicts. It checked refusal and unchanged state on wrong site, insufficient cash or missing goods, case order, required title, Drainage, rail service and ward vote. It also checked both choice-specific discounts, exact payments, progress, faction adjustments and rejection of repeat claims.
- Evidence covers authored content, generated native code and the isolated case model. Controller, browser, save persistence and hardware observations belong to integrated campaign checks.

Run from the repository root.

```sh
node --check mine/campaign/hours/stories/stag.mjs
node mine/campaign/hours/docket.mjs --story stag
stag_dir="$(mktemp -d /private/tmp/undertaking-stag.XXXXXX)"
node mine/campaign/hours/docket.mjs --story stag "$stag_dir/docket_stag.c"
cc -std=c99 -Wall -Wextra -Werror -pedantic -DMINE_HOURS -DMINE_TRIAL \
  -DMINE_HOUSE -DMINE_CAMPAIGN -Imine/src -Imine/campaign -Imine/house \
  -Imine/campaign/hours -Imine/build/campaign-trial -o "$stag_dir/model" \
  acceptance/undertaking-hours/stag/model.c mine/campaign/hours/cases.c \
  "$stag_dir/docket_stag.c"
"$stag_dir/model"
"$HOME/Library/Application Support/modretro-chromatic/toolchain/.local/gbdk/bin/lcc" \
  -DMINE_BANKED_ROM -DMINE_HOURS -DMINE_TRIAL -DMINE_HOUSE -DMINE_CAMPAIGN \
  -Imine/src -Imine/campaign -Imine/house -Imine/campaign/hours \
  -Imine/build/campaign-trial -Wf-bo70 -c -o "$stag_dir/docket_stag.o" \
  "$stag_dir/docket_stag.c"
rg '^A _CODE' "$stag_dir/docket_stag.o"
```
