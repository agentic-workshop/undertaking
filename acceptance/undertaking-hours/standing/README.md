# ONO-180 · Standing in Saint Orra

The House of Hours has four deed-specific families and four institutions with standing from 0 to 100. Every faction starts at 50. Below 35, public amends are available for one quarter and bring standing up by 8 without a gift. A paid audience takes one quarter, costs one named ware or the quoted cash, and can earn one leverage at 65 or higher. The book states which rival will object, what each standing will become, and which door to visit. Three shift bells reopen the same door. The record keeps the last source of a change and any past alliance or hostility in the existing audience byte.

Hostile families add $3 to canvassing and remove two points of vote guard. Allied families do the reverse. The Pit Union's alliance adds one guard in all wards. A living Voice officer adds one, or two at rank II. Diplomacy adds half its rank, rounded down, to guard and softens the audience's rival penalty by the same amount. Patronage adds one point of standing per rank to paid audiences and sponsored tenders. A trained Voice officer with the Petition Docket adds a further point to a paid audience.

Bank standing adjusts the surety rate by $3. A missed note or a customs writ damages standing. A cleared note restores it. The Cinder Club buys current commissions for the Exchange bid with a $3 premium or penalty from standing. Recent matching ward work can add $3. The quote remains below the same shelf purchase price and takes the ward's six-shift tender stamp. Cases, leases, public works, patrols, freight and Chapel offerings provide ways to earn standing through ordinary play.

## Observations

| Check | House of Hours host result |
| --- | --- |
| Opposite choices on deed `51A7` | A Glassworks audience produced Glassworks 72 and Engine Hall 34. The two canvass fees were $13 and $19. Against the same intrigue draw, guard 5 held three Glassworks support and guard 1 lost one Engine Hall support. An Engine Hall audience from the same starting state produced 56 and 50, with Engine Hall's fee $16 and guard 3. |
| Refusal and recovery | Inspecting a quote left the realm byte-identical. Signing the same favour twice returned the second order unchanged. Scores clamped at 0 and 100. Five amends recovered from 0 to 40 with an empty purse and stockroom. Ash Chapel required a visit and took exactly one Tonic. |
| Staff, research and finance | A living rank II Voice officer added two guard and a trained Docket added one standing. Diplomatic rank IV reduced the rival's loss from four points to two. The same market paid $12, $15 or $18 as Club standing changed and $21 after matching production. Buying the same unit cost $22. The commission page and payout agreed, and a spent stamp blocked a repeated settlement. The Bank surety modifier produced $21, $18 and $15 against an $18 base. |
| Defaults and audit | A missed Exchange note and a customs writ reduced Bank standing from 50 to 37. Redirecting funds to settle the note raised it to 43. The Club's record also registered the writ. |
| Page construction | 274 detail, list, receipt, commission and review cards used the native row builders and letterpress. Widest content row was 150 px. Options stayed at or below 138 px. |
| Compilation | GBDK compiled the standing model (`0x875` code bytes), faction pages (`0x15A2`), council (`0x741`) and finance (`0x2308`) as separate objects. Council and finance compiled with the standard and Trial flags also matched the corresponding objects compiled from `3902f10` byte for byte. |

The [host fixture](standing_test.c) runs the real deed, clock, market, tenders, finance, intrigue, careers, skill and page-building routines. It supplies an isolated shift runner without live mine simulation, and stubs unrelated profile and world calls. These observations cover the model and row composition. Controller navigation, linked ROM execution and physical LCD checks are covered by the integrated build review.

## Reproduce

From the repository root with the generated Trial face headers available:

```sh
standing_out=$(mktemp -d /private/tmp/undertaking-standing.XXXXXXXX)
cc -std=c99 -Wall -Wextra -Werror -pedantic -fpack-struct=1 \
  -ffunction-sections -fdata-sections -Wl,-dead_strip \
  -DMINE_HOURS -DMINE_TRIAL -DMINE_HOUSE -DMINE_CAMPAIGN \
  -Imine/src -Imine/campaign -Imine/house -Imine/build/campaign-trial \
  acceptance/undertaking-hours/standing/standing_test.c \
  mine/campaign/{council,finance,sleeper,streets,survey,trade,letters,tenders}.c \
  mine/campaign/hours/{standing,factions,clock,careers,research,talents,market,regional,loyalty,risk,relics}.c \
  -o "$standing_out/standing_test"
"$standing_out/standing_test"
```

Compile each changed unit with GBDK. The scratch bank assignment can be any available bank, as these checks produce objects only.

```sh
standing_lcc="$HOME/Library/Application Support/modretro-chromatic/toolchain/.local/gbdk/bin/lcc"
for source in hours/standing hours/factions council finance; do
  "$standing_lcc" -DMINE_BANKED_ROM -DMINE_HOURS -DMINE_TRIAL \
    -DMINE_HOUSE -DMINE_CAMPAIGN -Imine/src -Imine/campaign -Imine/house \
    -Imine/build/campaign-trial -Wf-bo70 -c \
    -o "$standing_out/${source##*/}.o" "mine/campaign/$source.c"
done
```
