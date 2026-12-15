# House of Hours Council and ward votes

The Election tab keeps Stand for Lord Provost as the first choice in Saint Orra. Its checklist opens the matching Codex topics for mine leases, ward votes, the Seal, surety, cash, signing time, and the crisis. The vote count uses current city conditions. The cash bond uses the last delivered mine statements. The Offices tab keeps the regent, debts and advances, College, ascent, financing, and town map links.

The Four Votes opens on Support. Each ward links to its character sheet, explains its support and eligibility, and opens ward business in town. Away from Saint Orra it shows the filed vote data and offers the town journey. Guard shows current vote protection, its frontage contribution, and stewards, with separate Leverage and Heat articles. Advances shows the amount and due shift of each family note and keeps the dispatches and town map routes.

## Host controller and LCD composition

Run from the repository root.

```sh
sh acceptance/undertaking-hours/flow/layout.sh acceptance/undertaking-hours/flow/council/check.c
```

The focused run produced 109 cards and 1,565 measured rows, with 585 exact help returns, two cancelled reviews, and zero layout failures. The widest Council row was 146 pixels with the option inset. The widest vote row was 142 pixels with the inset. The fixture exercised all 48 officer names, the 12-choice city comparison, ward sheet and business returns, and differing live and filed support.

The election fixture held two live working leases whose filed conditions still showed idle rigs and arrears. The preview and the signed outcome used the bond for two idle mines. The controller refused the underfunded election without changing the Realm, warned at the last quarter of the last crisis shift, and cancelled that review without advancing the clock. A successful election paid the quoted bond, retained the qualifying Seal, and advanced one quarter while awakening the Sleeper.

## Native object

```sh
work=$(mktemp -d)
lcc="$HOME/Library/Application Support/modretro-chromatic/toolchain/.local/gbdk/bin/lcc"
"$lcc" -DMINE_BANKED_ROM -DMINE_HOURS -DMINE_TRIAL -DMINE_HOUSE -DMINE_CAMPAIGN \
    -Imine/src -Imine/campaign -Imine/house -Imine/build/campaign-trial \
    -Wf-bo24 -c -o "$work/borough.o" mine/campaign/borough.c
awk '/^A _CODE_24/{print}' "$work/borough.o"
```

The Hours Borough object occupied 8,618 bytes (`0x21AA`) in bank 24 and added zero static data. Complete v5 and v6 Borough objects matched their `3902f10` baselines. The comparison used the same compiler and bank, compiled `git show 3902f10:mine/campaign/borough.c` in a scratch directory, omitted `MINE_HOURS` in both editions, and enabled `MINE_TRIAL` in v6 only.

This run covers the production controller and native LCD row compositor in a host process plus native object compilation. Emulator and physical LCD review remain separate.
