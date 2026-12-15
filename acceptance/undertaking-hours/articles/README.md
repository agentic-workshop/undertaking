# ONO-237 Public articles

The House of Hours chamber opens from the Staff tab. Each charter calls for two distinct office holders, one at Lieutenant or above, and the listed House patent at rank I or higher. Ratification takes one quarter of a shift. The House can hold one article at a time and repeal it without spending cash or time. Both risk provisions suspend when a required office becomes vacant. The filing remains and takes effect again when qualified sponsors return.

| Article | Required offices | Patent | Fee | Exposure per 64 | First ratification standing |
| --- | --- | --- | --- | --- | --- |
| Foundry Article | Master of Works and Keeper of the Purse | Metallurgy I | $10 | Darkness −7, Politics +3 | Pit Union +5, Exchange Bank −4 |
| Ward Compact | House Envoy and Keeper of the Purse | Diplomacy I | $12 | Politics −8, Crime +4 | Exchange Bank +5, Ash Chapel −4 |
| Moor Passage | Master of Works and Keeper of Lanterns | Logistics I | $8 | Wilds −8, Darkness +3 | Ash Chapel +5, Pit Union −4 |
| Watch Article | House Envoy and Keeper of Lanterns | Watch I | $14 | Crime −7, Wilds +4 | Cinder Club +5, Ash Chapel −4 |

## Observed in the House of Hours host build

- Each article signed with both seating orders, including when either officer held the qualifying rank and the other offices were vacant. Missing or duplicate office holders, missing rank or patent, short cash, a competing article, duplicate signatures and invalid order arguments all refused without mutating the realm. Each fee charged exactly, each initial standing change posted once and all four history bits accumulated. Repeal worked at zero cash. The receipt retained the fee and patron changes when a signature closed the shift.
- The production forecast and incident code agreed for all 64 draws at the first mine, second mine, Iron Depot and Engine Hall. Each seating order exercised the neutral and signed cases and the full incident draw after normalisation. Each article eased its advertised hazard and raised its other hazard in multiple holdings. The chamber comparison isolated the terms of the article from changes in Politics pressure due to standing.
- A working steward died on a damaged holding. Both chamber leaves stayed identical before the report arrived, while the live policy suspended immediately. A signature checked the sponsors on file. Delivery removed the appointment and exposed the suspension. A replacement restored the provision after promotion.
- The production controller and compositor built 111 cards and 1,660 rows. The fixture exercised all 48 candidate names, 38 exact Codex returns and eight quote cancellations. Its controller journey signed from the Staff chamber, opened a patent entry and returned to the sponsoring leaf at the same tab, cursor and scroll position.
- The version 7 journal retained both the filed article and its ratification history. After a free repeal and restore, a later signature had no standing effect. Out-of-range articles, missing ratification bits and stray history bits were rejected. An isolated GBDK compile used 6,946 bytes of switched ROM and zero bytes of static RAM for `articles.c`.

## Reproduce

Run the [host fixture](check.c) from the repository root.

```sh
acceptance/undertaking-hours/flow/layout.sh acceptance/undertaking-hours/articles/check.c
```

To compile the article bank independently with the local GBDK toolchain, run the following from the repository root with the generated Campaign Trial headers available.

```sh
article_out=$(mktemp -d /private/tmp/hrs-articles.XXXXXXXX)
article_lcc="$HOME/Library/Application Support/modretro-chromatic/toolchain/.local/gbdk/bin/lcc"
"$article_lcc" -DMINE_BANKED_ROM -DMINE_HOURS -DMINE_TRIAL -DMINE_HOUSE -DMINE_CAMPAIGN \
  -Imine/src -Imine/campaign -Imine/house -Imine/build/campaign-trial \
  -Wf-bo70 -c -o "$article_out/articles.o" mine/campaign/hours/articles.c
rg '^A (_CODE_70|_DATA|_INITIALIZED)' "$article_out/articles.o"
```

The fixture uses the production page builder, letterpress, controller, journal, appointments, reputation and incident functions. It supplies the prerequisite study ranks and officer XP. The isolated GBDK compile measures the bank footprint. Integrated cartridge evidence belongs with the candidate build.
