# House of Hours case graph

**Story spoilers.** The step labels identify signed choices and the ledger names each heirloom.

Generated from the four production docket files by [graph.mjs](graph.mjs).

A dossier needs stages 1, 2 and 3 in order. Then sign A or B. Either verdict closes the file and grants the same reward ID.
A completed stage opens dependent orders immediately. A discount keyed to a verdict starts only after that verdict is signed.

The ledger gives base case fees and material consumed on signature. Combine eligible discounts with a minimum fee of $1.
Travel takes shifts. Lease, patent, canvass and market fees are separate. Pit and ward family names vary by deed.
This ledger uses case IDs 00–23. An in-game reference to “File 1” means case 00.

## Dependencies

Solid arrows mark a required step or closed file. Dashed arrows show a fee discount. Edge labels identify the receiving step.
See each receiving step below for the exact threshold and the qualifying verdict.

```mermaid
flowchart LR
  subgraph cycle0["The Bell Below"]
    c0["00 The Six Coats"]
    c1["01 Strix's Spare Hour"]
    c2["02 A Day's Red"]
    c3["03 The Dead Quorum"]
    c4["04 The Hush Pipe"]
    c5["05 The Last Name"]
  end
  subgraph cycle1["The Hollow Stag"]
    c6["06 A Gate for One Cow"]
    c7["07 The Widow's Hound"]
    c8["08 Droz's Third Signal"]
    c9["09 The Drowned Lane"]
    c10["10 The Hungry Mile"]
    c11["11 The Road as Witness"]
  end
  subgraph cycle2["The Moth Queen"]
    c12["12 The Second Sitting"]
    c13["13 A Full Bobbin"]
    c14["14 The Second Census"]
    c15["15 The Lamp Ward"]
    c16["16 Stock in Transit"]
    c17["17 Ada's Winter Face"]
  end
  subgraph cycle3["Civic petitions"]
    c18["18 Bread on the Tally"]
    c19["19 The Standing Fare"]
    c20["20 The Dust Register"]
    c21["21 Keys for Bare Rock"]
    c22["22 The Pledged Pew"]
    c23["23 The Weight of a Name"]
  end
  c0 -->|01.1| c1
  c1 -->|02.1| c2
  c2 -->|03.1| c3
  c3 -->|04.1| c4
  c4 -->|05.1| c5
  c6 -->|07.1| c7
  c7 -->|08.1| c8
  c8 -->|09.1| c9
  c9 -->|10.1| c10
  c10 -->|11.1| c11
  c12 -->|13.1| c13
  c12 -->|14.1| c14
  c0 -->|14.2| c14
  c12 -->|15.1| c15
  c13 -->|15.3| c15
  c13 -->|16.1| c16
  c15 -->|17.1| c17
  c16 -->|17.2| c17
  c18 -->|21.2| c21
  c14 -->|22.A| c22
  c19 -->|23.2| c23
  c22 -->|23.3| c23
  c2 -->|23.A| c23
  c0 -. 01.1 .-> c1
  c3 -. 04.1 .-> c4
  c3 -. 05.2 .-> c5
  c0 -. 09.1 .-> c9
  c10 -. 11.3 .-> c11
  c12 -. 13.3 .-> c13
  c0 -. 14.2 .-> c14
  c13 -. 15.3 .-> c15
  c8 -. 16.2 .-> c16
  c16 -. 17.3 .-> c17
  c14 -. 17.A .-> c17
  c4 -. 20.3 .-> c20
  c11 -. 21.A .-> c21
  c14 -. 22.A .-> c22
  c2 -. 23.A .-> c23
```

The ledger contains 23 required links and 15 choice-dependent fees.

## Case ledger

### The Bell Below

#### 00 · The Six Coats

Antagonist **The pay clerk**. Heirloom **Ferry Sixpence** (`HR_FERRY_SIXPENCE`).

| Step and order | Station | Fee and materials | Additional requirements | Standing on signature |
| --- | --- | --- | --- | --- |
| 00.1 · Take Corda's crossing | Dove Relay | $2 | — | — |
| 00.2 · Salt the ticket stubs | Iron Depot | $3 · 1 SALT | — | — |
| 00.3 · Hear the six widows | Ash Chapel | $2 | — | — |
| 00.A · Print the crossing roll | Saint Orra | $5 | — | Pit Union +8, Engine Hall −5 |
| 00.B · Bury the names under wax | Ash Chapel | $3 | — | Ash Chapel +6, Pit Union −4 |

#### 01 · Strix's Spare Hour

Antagonist **Herr Strix**. Heirloom **Still Clock** (`HR_STILL_CLOCK`).

| Step and order | Station | Fee and materials | Additional requirements | Standing on signature |
| --- | --- | --- | --- | --- |
| 01.1 · Call the train porters | Iron Depot | $4 · −$2 if 00.A | 00.2 earned | — |
| 01.2 · Wire a second dial | Dove Relay | $4 · 1 COIL | — | — |
| 01.3 · Open Strix's timebook | Saint Orra | $4 · −$1 per Archives rank | — | — |
| 01.A · Strike the missing hour | Iron Depot | $5 · 1 CINDER | — | Pit Union +7, Engine Hall −6 |
| 01.B · Sign for a silent shift | Saint Orra | $3 | — | Engine Hall +7, Pit Union −6 |

#### 02 · A Day's Red

Antagonist **The works surgeon**. Heirloom **Red Thimble** (`HR_RED_THIMBLE`).

| Step and order | Station | Fee and materials | Additional requirements | Standing on signature |
| --- | --- | --- | --- | --- |
| 02.1 · Hear the cuff mender | Saint Orra | $3 | 01.3 earned | — |
| 02.2 · Dress the scalds | Home pit | $5 · 1 TONIC | — | — |
| 02.3 · Read the salve invoices | Iron Depot | $4 | — | — |
| 02.A · Demand a wash day | Saint Orra | $6 | — | Pit Union +9, Physic Row −6 |
| 02.B · Buy salve in confidence | Saint Orra | $4 | — | Physic Row +7, Pit Union −5 |

#### 03 · The Dead Quorum

Antagonist **The bank of Reuss**. Heirloom **Dead Stamp** (`HR_DEAD_STAMP`).

| Step and order | Station | Fee and materials | Additional requirements | Standing on signature |
| --- | --- | --- | --- | --- |
| 03.1 · Read the dividend book | Saint Orra | $4 · −$1 per Archives rank | 02.2 earned | — |
| 03.2 · Trace the death slips | Ash Chapel | $4 · 1 GLASS | — | — |
| 03.3 · Unpack the postal votes | Iron Depot | $5 | — | — |
| 03.A · Strike the dead votes | Saint Orra | $6 | — | Exchange Bank −9, Cinder Club +6 |
| 03.B · Witness the dead proxies | Saint Orra | $4 · 1 SEAL | — | Exchange Bank +8, Ash Chapel −6 |

#### 04 · The Hush Pipe

Antagonist **The Cinder Club**. Heirloom **Hush Pipe** (`HR_HUSH_PIPE`).

| Step and order | Station | Fee and materials | Additional requirements | Standing on signature |
| --- | --- | --- | --- | --- |
| 04.1 · Buy Vesna an audience | Saint Orra | $4 · −$2 if 03.B | 03 closed (either verdict) | — |
| 04.2 · Record the valve knocks | Iron Depot | $5 · 1 COIL | — | — |
| 04.3 · Follow the return pipe | Home pit | $5 | — | — |
| 04.A · Let the pipe testify | Home pit | $6 | — | Pit Union +9, Physic Row −7 |
| 04.B · Glaze the hearing room | Saint Orra | $4 · 1 GLASS | — | Physic Row +8, Pit Union −6 |

#### 05 · The Last Name

Antagonist **Mr Bell of the Club**. Heirloom **Name Clapper** (`HR_NAME_CLAPPER`).

| Step and order | Station | Fee and materials | Additional requirements | Standing on signature |
| --- | --- | --- | --- | --- |
| 05.1 · Ask the clerk of deaths | Ash Chapel | $4 | 04.3 earned | — |
| 05.2 · Take the bronze rubbing | Saint Orra | $6 · 1 CINDER · −$3 if 03.A | — | — |
| 05.3 · Hear the bronze tongue | Ash Chapel | $5 · −$1 per Archives rank | — | — |
| 05.A · Join the two death rolls | Saint Orra | $7 · 1 SEAL | — | Ash Chapel +10, Cinder Club −8 |
| 05.B · Ring for one without name | Ash Chapel | $5 | — | Cinder Club +8, Pit Union −8 |

### The Hollow Stag

#### 06 · A Gate for One Cow

Antagonist **District bailiff**. Heirloom **Hazel Gate Peg** (`HR_HAZEL_PEG`).

| Step and order | Station | Fee and materials | Additional requirements | Standing on signature |
| --- | --- | --- | --- | --- |
| 06.1 · Walk with the drover | Home pit | $2 | — | — |
| 06.2 · Salt the bare hinge | Home pit | $3 · 1 SALT | — | — |
| 06.3 · Read the yard lease | Saint Orra | $4 · −$1 per Archives rank | — | — |
| 06.A · Fence a cattle lane | Home pit | $6 | — | Pit Union +5, Engine Hall −3 |
| 06.B · Hire a common stall | Saint Orra | $4 | — | Engine Hall +5, Pit Union −3 |

#### 07 · The Widow's Hound

Antagonist **The Marquis**. Heirloom **Tine of Black Oak** (`HR_BLACK_OAK`).

| Step and order | Station | Fee and materials | Additional requirements | Standing on signature |
| --- | --- | --- | --- | --- |
| 07.1 · Hear Sister Liv | Ash Chapel | $3 | 06 closed (either verdict) | — |
| 07.2 · Warm the horn clasp | Dove Relay | $4 · 1 CINDER | — | — |
| 07.3 · Examine the kennel roll | Saint Orra | $5 · −$1 per Archives rank | — | — |
| 07.A · Give Peel the horn | Ash Chapel | $7 | — | Ash Chapel +6, Cinder Club −5 |
| 07.B · Buy her a pension | Saint Orra | $5 | — | Cinder Club +5, Ash Chapel −4 |

#### 08 · Droz's Third Signal

Antagonist **Droz Railway Board**. Heirloom **Inquest Lantern** (`HR_INQUEST_LANTERN`).

| Step and order | Station | Fee and materials | Additional requirements | Standing on signature |
| --- | --- | --- | --- | --- |
| 08.1 · Take the driver's word | Iron Depot | $3 | 07 closed (either verdict) | — |
| 08.2 · Glaze the old lamp | Red Pit lease | $5 · 1 GLASS | Lease Red Pit lease | — |
| 08.3 · Check the signal book | Iron Depot | $4 | — | — |
| 08.A · File the signal book | Saint Orra | $8 | — | Pit Union +7, Engine Hall −6 |
| 08.B · Wire a second signal | Iron Depot | $6 · 1 COIL | — | Engine Hall +7, Pit Union −5 |

#### 09 · The Drowned Lane

Antagonist **Reuss mortgage clerk**. Heirloom **Iron Water Key** (`HR_WATER_KEY`).

| Step and order | Station | Fee and materials | Additional requirements | Standing on signature |
| --- | --- | --- | --- | --- |
| 09.1 · Set the old landing | Dove Relay | $5 · −$2 if 00.A | 08 closed (either verdict) | — |
| 09.2 · Sound the old sluice | Dove Relay | $5 · 1 COIL | DRAINAGE I or higher | — |
| 09.3 · Unroll Reuss's grades | Saint Orra | $4 · −$1 per Archives rank | — | — |
| 09.A · Lift the lower sluice | Dove Relay | $8 | — | Pit Union +6, Exchange Bank −6 |
| 09.B · Fund a higher ferry | Saint Orra | $6 | — | Exchange Bank +6, Pit Union −4 |

#### 10 · The Hungry Mile

Antagonist **Company surveyor**. Heirloom **White Milepost** (`HR_WHITE_MILEPOST`).

| Step and order | Station | Fee and materials | Additional requirements | Standing on signature |
| --- | --- | --- | --- | --- |
| 10.1 · Take Corda's measure | Dove Relay | $3 | 09 closed (either verdict) | — |
| 10.2 · Salt a freight wagon | Iron Depot | $5 · 1 SALT | Commissioned rail line or a freight standing order | — |
| 10.3 · Call in the surveyor | Saint Orra | $5 | — | — |
| 10.A · Concede a drove mile | Saint Orra | $8 · 1 SEAL | — | Pit Union +7, Engine Hall −7 |
| 10.B · Covenant a footbridge | Iron Depot | $7 · 1 GLASS | — | Engine Hall +7, Pit Union −5 |

#### 11 · The Road as Witness

Antagonist **Reuss and the Board**. Heirloom **The Passing Ring** (`HR_PASSING_RING`).

| Step and order | Station | Fee and materials | Additional requirements | Standing on signature |
| --- | --- | --- | --- | --- |
| 11.1 · Hear the buried claim | Ash Chapel | $4 | 10 closed (either verdict) | — |
| 11.2 · Lift the old survey pin | Home pit | $6 · 1 SALT | — | — |
| 11.3 · Call a ward member | Saint Orra | $6 · −$3 if 10.A | 1 ward vote | — |
| 11.A · Record a right to pass | Saint Orra | $10 · 1 SEAL | — | Pit Union +9, Exchange Bank −8 |
| 11.B · Buy the House a truce | Saint Orra | $9 · 1 SEAL | — | Exchange Bank +8, Pit Union −7 |

### The Moth Queen

#### 12 · The Second Sitting

Antagonist **Apollon Vey**. Heirloom **Iris Plate** (`HR_IRIS_PLATE`).

| Step and order | Station | Fee and materials | Additional requirements | Standing on signature |
| --- | --- | --- | --- | --- |
| 12.1 · Sit in Vey's studio | Saint Orra | $2 | — | — |
| 12.2 · Wash the iris plate | Saint Orra | $3 · 1 SALT | — | — |
| 12.3 · Ask Mara about Rose | Iron Depot | $3 | — | — |
| 12.A · Buy back Mara's face | Saint Orra | $5 | — | Pit Union +6, Glassworks −4 |
| 12.B · Renew the Sunday lease | Saint Orra | $3 · 1 GLASS | — | Glassworks +6, Pit Union −3 |

#### 13 · A Full Bobbin

Antagonist **Mistress Ansel**. Heirloom **Brass Bobbin** (`HR_BRASS_BOBBIN`).

| Step and order | Station | Fee and materials | Additional requirements | Standing on signature |
| --- | --- | --- | --- | --- |
| 13.1 · Weigh the wage skein | Iron Depot | $2 | 12 closed (either verdict) | — |
| 13.2 · Warm the brass bobbin | Saint Orra | $4 · 1 CINDER | — | — |
| 13.3 · Read Ansel's indenture | Saint Orra | $5 · −$2 if 12.A · −$1 per Archives rank | — | — |
| 13.A · End the indenture | Saint Orra | $7 | — | Pit Union +7, Cinder Club −4 |
| 13.B · Bind Ansel to the wage | Saint Orra | $4 · 1 SEAL | — | Seal Court +6, Pit Union −3 |

#### 14 · The Second Census

Antagonist **Census clerk Ried**. Heirloom **Census Thimble** (`HR_CENSUS_THIMBLE`).

| Step and order | Station | Fee and materials | Additional requirements | Standing on signature |
| --- | --- | --- | --- | --- |
| 14.1 · Call both names | Ash Chapel | $3 | 12 closed (either verdict) | — |
| 14.2 · Fetch the ferry roll | Saint Orra | $5 · −$3 if 00.A · −$1 per Archives rank | 00 closed (either verdict) | — |
| 14.3 · Show the widow his face | Ash Chapel | $4 · 1 GLASS | — | — |
| 14.A · Count Tomas as Tomas | Saint Orra | $7 · 1 SEAL | — | Ash Chapel +6, Exchange Bank −4 |
| 14.B · Leave one name standing | Saint Orra | $4 | — | Exchange Bank +5, Ash Chapel −3 |

#### 15 · The Lamp Ward

Antagonist **The College examiners**. Heirloom **Night Lamp** (`HR_NIGHT_LAMP`).

| Step and order | Station | Fee and materials | Additional requirements | Standing on signature |
| --- | --- | --- | --- | --- |
| 15.1 · Attend the lamp ward | Saint Orra | $3 | 12 closed (either verdict) | — |
| 15.2 · Ask a patient to speak | Home pit | $4 · 1 TONIC | — | — |
| 15.3 · Hear the surgeon's terms | Saint Orra | $5 · −$2 if 13.B | 13 closed (either verdict) | — |
| 15.A · Pay for a night surgeon | Saint Orra | $6 · 1 TONIC | — | Physic Row −3, Pit Union +6 |
| 15.B · Set terms for the lamp | Saint Orra | $4 · 1 ICHOR | — | Physic Row +7, Pit Union −3 |

#### 16 · Stock in Transit

Antagonist **Ansel's freight agent**. Heirloom **Silk Receipt** (`HR_SILK_RECEIPT`).

| Step and order | Station | Fee and materials | Additional requirements | Standing on signature |
| --- | --- | --- | --- | --- |
| 16.1 · Listen to the freight | Dove Relay | $3 | 13 closed (either verdict) | — |
| 16.2 · Rig a siding signal | Iron Depot | $5 · 1 COIL · −$3 if 08.B | — | — |
| 16.3 · Ask the silk conductor | Dove Relay | $4 | — | — |
| 16.A · Stop the van and cut silk | Iron Depot | $6 | — | Pit Union +8, Engine Hall −4 |
| 16.B · Run the van to the mill | Dove Relay | $4 · 1 ICHOR | — | Engine Hall +6, Pit Union −5 |

#### 17 · Ada's Winter Face

Antagonist **The masters of the mill**. Heirloom **Pearl Locket** (`HR_PEARL_LOCKET`).

| Step and order | Station | Fee and materials | Additional requirements | Standing on signature |
| --- | --- | --- | --- | --- |
| 17.1 · Open Vesna's locket | Ash Chapel | $4 | 15 closed (either verdict) | — |
| 17.2 · Raise Ada's likeness | Saint Orra | $5 · 1 GLASS | 16 closed (either verdict) | — |
| 17.3 · Hear Ada at the glass | Saint Orra | $6 · 1 ICHOR · −$2 if 16.A | — | — |
| 17.A · Give Ada her own lamp | Ash Chapel | $8 · 1 GLASS · −$2 if 14.A | — | Ash Chapel +7, Cinder Club −5 |
| 17.B · Assign her face to the mill | Saint Orra | $6 · 1 SEAL | — | Cinder Club +8, Ash Chapel −5 |

### Civic petitions

#### 18 · Bread on the Tally

Antagonist **Morel paymaster**. Heirloom **Aster's Blue Tally** (`HR_BLUE_TALLY`).

| Step and order | Station | Fee and materials | Additional requirements | Standing on signature |
| --- | --- | --- | --- | --- |
| 18.1 · Read the bakehouse slate | Saint Orra | $2 | — | — |
| 18.2 · Warm the tally box | Home pit | $2 · 1 CINDER | — | — |
| 18.3 · Compare the debt books | Saint Orra | $3 · −$1 per Archives rank | — | — |
| 18.A · Demand wages in coin | Saint Orra | $5 | — | Pit Union +7, Glassworks −4 |
| 18.B · Guarantee the bakehouse | Saint Orra | $3 | — | Glassworks +6, Pit Union −3 |

#### 19 · The Standing Fare

Antagonist **Eberl freight factor**. Heirloom **Voss's Fare Clip** (`HR_FARE_CLIP`).

| Step and order | Station | Fee and materials | Additional requirements | Standing on signature |
| --- | --- | --- | --- | --- |
| 19.1 · Count the wet fares | Dove Relay | $2 | — | — |
| 19.2 · Mark the old platform | Iron Depot | $3 · 1 SALT | — | — |
| 19.3 · Open the rate schedule | Saint Orra | $4 · −$1 per Archives rank | — | — |
| 19.A · Reserve the last carriage | Saint Orra | $5 | — | Pit Union +6, Engine Hall −4 |
| 19.B · Lease the Sunday path | Iron Depot | $3 | — | Engine Hall +6, Pit Union −3 |

#### 20 · The Dust Register

Antagonist **Falk pit inspector**. Heirloom **Moss's Breath Glass** (`HR_BREATH_GLASS`).

| Step and order | Station | Fee and materials | Additional requirements | Standing on signature |
| --- | --- | --- | --- | --- |
| 20.1 · Read the discharge bills | Saint Orra | $3 | — | — |
| 20.2 · Take a dust plate | Home pit | $4 · 1 GLASS | — | — |
| 20.3 · Compare the lung reports | Saint Orra | $6 · −$3 if 04.A | — | — |
| 20.A · Name it a pit disease | Saint Orra | $7 | — | Pit Union +7, Engine Hall −4 |
| 20.B · Endow a quiet ward | Saint Orra | $4 · 1 TONIC | — | Physic Row +6, Pit Union −4 |

#### 21 · Keys for Bare Rock

Antagonist **Midnight Bank receiver**. Heirloom **Arno's Second Seal** (`HR_SECOND_SEAL`).

| Step and order | Station | Fee and materials | Additional requirements | Standing on signature |
| --- | --- | --- | --- | --- |
| 21.1 · Price the empty leases | Saint Orra | $3 | — | — |
| 21.2 · Trace the wage pledges | Saint Orra | $4 | 18 closed (either verdict) | — |
| 21.3 · Take the second cast | Saint Orra | $5 · 1 SEAL | — | — |
| 21.A · Contest the foreclosures | Saint Orra | $8 · −$3 if 11.A | Seal Court standing ≥ 42 | Seal Court +6, Exchange Bank −7 |
| 21.B · Move the debt downhill | Saint Orra | $5 | — | Exchange Bank +6, Seal Court −4 |

#### 22 · The Pledged Pew

Antagonist **Weiss burial trustee**. Heirloom **Rill's Pew Key** (`HR_PEW_KEY`).

| Step and order | Station | Fee and materials | Additional requirements | Standing on signature |
| --- | --- | --- | --- | --- |
| 22.1 · Read the dues by lamplight | Ash Chapel | $3 | — | — |
| 22.2 · Read the rubbed names | Saint Orra | $4 · 1 GLASS | — | — |
| 22.3 · Hear the two claimants | Ash Chapel | $4 | — | — |
| 22.A · File both names in court | Saint Orra | $8 · −$3 if 14.A | 14 closed (either verdict) | Pit Union +6, Ash Chapel −5 |
| 22.B · Found a common grave | Ash Chapel | $5 | — | Ash Chapel +6, Pit Union −3 |

#### 23 · The Weight of a Name

Antagonist **Orra watch inspector**. Heirloom **Shaw's Brass Weight** (`HR_BRASS_WEIGHT`).

| Step and order | Station | Fee and materials | Additional requirements | Standing on signature |
| --- | --- | --- | --- | --- |
| 23.1 · Weigh the two samples | Home pit | $4 | 2 mine leases | — |
| 23.2 · Print the freight return | Dove Relay | $5 · 1 COIL | 19 closed (either verdict) | — |
| 23.3 · Match the names | Saint Orra | $5 · −$1 per Archives rank | 22 closed (either verdict) | — |
| 23.A · Open the safety hearing | Saint Orra | $9 · −$4 if 02.A | 02 closed (either verdict) | Pit Union +10, Engine Hall −7 |
| 23.B · Take the repair bond | Home pit | $6 | — | Engine Hall +7, Pit Union −6 |
