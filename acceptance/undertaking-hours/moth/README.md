# Moth Queen investigations

House of Hours, ONO-196. The six case records are in [moth.mjs](../../../mine/campaign/hours/stories/moth.mjs). Each has three paid evidence steps, two verdicts with distinct costs or faction effects, and one named heirloom shared by both verdicts.

The Queen remembers Ada because Ada once kept a lamp for her. The works have turned that act of gratitude into a claim on the bodies, wages and skills of people who come back. The cases test different things a borrowed face might carry, including a daughter's prayers, a sister's wages, a widow's standing, a surgeon's skill and a trade.

| Case | Evidence and choice | Heirloom |
| --- | --- | --- |
| 12 · The Second Sitting | Wash Vey's plate with Salt and hear Mara at the depot. Restore her face or let one weekly sitting pay her rent. | Iris Plate |
| 13 · A Full Bobbin | Warm Ilse's bobbin with Cinder and read the mill bond. Buy out her indenture or recover her sister's arrears at the price of another year of service. | Brass Bobbin |
| 14 · The Second Census | Compare Corda's roll against the widow's testimony and the face in Glass. Give Tomas his own papers and levy the ferry for her pension, or let her live on his pay under the old name. | Census Thimble |
| 15 · The Lamp Ward | Bring Tonic to a pit patient and find out whose hands saved his eye. Hire a replacement surgeon and let Kit sleep, or pay Kit to lend his hands one night a week. | Night Lamp |
| 16 · Stock in Transit | Stop a van of breathing cocoons with a Coil signal. Open the cocoons and end the bonds, or take the spinners to the mill for another life in its service. | Silk Receipt |
| 17 · Ada's Winter Face | Raise Ada's likeness in Glass and hear her through Ichor. Keep her in a willing body, or let a hundred hands share her craft at her wage. | Pearl Locket |

Case 12 opens independently. Case 14 needs the closed Bell case *The Six Coats*. Either Bell verdict makes the evidence available. The following cash figures come from the authored rules at Archives rank zero.

| Earlier verdict | Later order | Usual price | Price with aid |
| --- | --- | ---: | ---: |
| Buy back Mara's face | Read Ansel's indenture | $5 | $3 |
| Print the crossing roll | Fetch the ferry roll | $5 | $2 |
| Bind Ansel to the wage | Hear the surgeon's terms | $5 | $3 |
| Wire a second signal | Rig a siding signal | $5 | $2 |
| Stop the van and cut silk | Hear Ada at the glass | $6 | $4 |
| Count Tomas as Tomas | Give Ada her own lamp | $8 | $6 |

## Validation

Ran from the repository root.

```sh
node --check mine/campaign/hours/stories/moth.mjs
node mine/campaign/hours/docket.mjs --story moth
node mine/campaign/hours/docket.mjs --check

moth_build_dir=$(mktemp -d /private/tmp/undertaking-moth.XXXXXX)
node mine/campaign/hours/docket.mjs --story moth "$moth_build_dir/moth.c"
cc -std=c99 -Wall -Wextra -Werror -pedantic -fpack-struct=1 \
  -DMINE_HOURS -DMINE_TRIAL -DMINE_HOUSE -DMINE_CAMPAIGN \
  -Imine/src -Imine/campaign -Imine/campaign/hours -Imine/house \
  -Imine/build/campaign-trial -fsyntax-only "$moth_build_dir/moth.c"
"$HOME/Library/Application Support/modretro-chromatic/toolchain/.local/gbdk/bin/lcc" \
  -DMINE_BANKED_ROM -DMINE_HOURS -DMINE_TRIAL -DMINE_HOUSE -DMINE_CAMPAIGN \
  -Imine/src -Imine/campaign -Imine/campaign/hours -Imine/house \
  -Imine/build/campaign-trial -Wf-bo70 -c \
  -o "$moth_build_dir/moth.o" "$moth_build_dir/moth.c"
rg '^A _CODE' "$moth_build_dir/moth.o"
```

The Moth validator accepted six cases, 18 stages and 12 verdicts. The full docket accepted 24 cases, 72 stages and 48 verdicts. Those checks cover text width and row count, case IDs, prerequisite and aid references, goods, distinct outcomes and faction effects. The generated C passed the host compiler's strict syntax check. The GBDK object reported `A _CODE_70 size 14E8 flags 0 addr 0`, or 5,352 bytes.

This evidence covers authored rules and compilation. The shared case engine checks cover payments, rewards and repeated claims. The controller, browser and physical observations are separate integrated checks.
