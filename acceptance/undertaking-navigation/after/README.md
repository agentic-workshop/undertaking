# Navigation feedback and final reruns

This record covers ONO-272 and ONO-273. The four reports under [before](../before) and the four reports under [after](.) are pilot playtests. Their observations and ROM hashes describe those sessions. The final integrated pad reruns used ROM SHA-256 `49d1a0f7c05f2cb5da0dceb700c09ce6f79b9df1a07854e83335e97f4e901b24`. They revisit selected routes from that feedback. These are scripted replays of the changes identified by the independent sessions.

The [qualification archive](../release/README.md) includes the traces for `after-mine`, `after-house`, `after-trade`, `after-civic` and `quay`. The selected captures here are original 160 × 144 LCDs.

## Mine

The earlier player had trouble finding the House, returning from Options, and following crew and fuel advice. In the pilot retest, Core offered House and Nine Bells separately, Options returned to the paused row, and linked notes returned to their selected terms. The final rerun follows these routes and the drill and fuel notes. The notes still require a separate trip to Crew Register or Fuel locker for live values or orders. The pilot looked for another tab on Mine status and costs. The released sheet uses selectable rows. The [money replay](../cash/status.py) opens Expense line and Field order costs with A and returns through Depth and Shaft distance to the same link. It also checks that a warehouse stock of two Ichor stays separate from 55 units still underground.

The pilot also found the Giant fungus portrait covering two notes. Final pixel checks pass on both, with zero leaked portrait pixels and 303 and 353 note-ink pixels in the checked areas. See the [second page](final/mine-fungus-page.png). The [occupied square](final/mine-giant-offer.png) now identifies Info Giant fungus. The linked article offers Select Core.

## House

The original pilot could spend a quarter of a shift appointing the incumbent to the same post. The retest found the incumbent marked as already serving and offered eligible actions. The retainer receipt led directly to working posts, the Practical link opened specific effects, and the patrol price opened a cancellable review. The patrol tab and row survived reentry. The final controller rerun covers these paths.

The House pilot retest reported missing names in appointment readings and an unexplained increase in authority. Final captures now show the [site names and current occupants](final/house-working-posts.png) and identify [Master of Works +1](final/house-authority.png). The [second House visit](house/revisit/README.md) repeats the unfunded lease and the Red Abbey round trip separately.

## Trade

The original pilot found that work could advance a shift without a review and that comparing freight required a long detour. The final routes show a cancellable quay review and a direct freight comparison. A two-Glass local sale quote showed $28 and one quarter of a shift. Its Express comparison showed $38 gross, a $3 fee and one shift. The Coil route bought Metallurgy for $20, made one Coil for $4, and cancelled a $31 sale before taking quay work.

The pilot retest could not account for the $10 cash increase after a $9 job. In the final [result](final/trade-quay-result.png), the lot displays `Quay +$9 House $18`. The separate quay check records cash $8 to $18, receipts $250 to $260 and unchanged expenses of $242. The $9 job and $1 rail fare explain the $10 increase. The [freight reading](final/trade-freight.png) now names Express, Rail, Market and Both. Its values are still compact, so the full quote is useful when comparing an actual shipment.

## Civic

The earlier pilot sought a direct route to ward votes and clearer canvass terms. The final objective opens Ward votes. The live Council route names the wards and shows the support needed. The [canvass review](final/civic-canvass.png) shows $14, support 2/5 to 3/5, and a one-shift warning. Core, Journal, Warehouse and House Politics detours return to the unsigned offer. After signing, the shift advanced from 49 to 50 and the [tally reached 3/3](final/civic-votes.png). The player stopped at the Lord Provost offer.

The four civic traces contain 187 pad events, 79 captures and 21 passing return comparisons. Two remote map comparisons mask the eight blinking B5 cursor pixels. The other asserted comparisons use full LCD pixels. The signature footer now includes Sel Core. Start also opens the Journal during review. A remote Council preview and cancelled road offer were checked. Travel was not signed.

## Repeat the checks

From the repository root, use PyBoy 2.9.0 and Pillow. Supply the exact ROM above and its adjacent `.noi` file. The scripts load their named checkpoint journals into memory and stop without saving. Each output path must be new. For example, set `ROM` to the cartridge path and `OUT` to a new parent directory, then run the following commands.

```sh
shasum -a 256 "$ROM"
python3 acceptance/undertaking-navigation/after/mine/replay.py --rom "$ROM" --out "$OUT/mine"
python3 acceptance/undertaking-navigation/after/house/replay.py --rom "$ROM" --out "$OUT/house"
UNDERTAKING_HOURS=1 PYTHONPATH=mine/campaign:mine/tools/replay python3 acceptance/undertaking-navigation/after/trade/replay.py --rom "$ROM" --out "$OUT/trade"
python3 acceptance/undertaking-navigation/after/civic/replay.py --rom "$ROM" --out "$OUT/civic"
```

Inspect the output PNGs and JSON logs for the controller steps and return checks. The [quay trace](trade/bell/README.md) separates the job from other receipts at the bell.

## After the Red Abbey comparison

A return to [Red Abbey](house/revisit/README.md) on the first integrated cartridge `3e0a4c11` showed that the player could attempt a $53 lease with $51. The economy rejected the purchase without changing anything. The current [lease screen](house/revisit/fixed/lease-review.png) shows the $2 gap and offers paid work before signature. Both [directions of travel](house/revisit/fixed/nine-bells-journey.png) show **No fare** and the arrival shift. A second run completed the job from that review and signed once for $53. The campaign acquired the second mine with $30 in the House.

The [family loan](../cash/loans.json) shows the same behaviour. At [$25](final/credit-short.png) the House can look for work. At [exactly $26](final/credit-exact.png) it can sign and finish with $0. With the ordinary $199 House in practice 08, the advance leaves $173 and the [filed note](final/credit-repayment.png) promises $37 in four shifts. At shift 26 the family pays automatically. Receipts that shift were $37 plus $51 from other activity. Expenses were $8, so the House gained $80. The profit on this note alone was $11.

Use the [guide](../release/Undertaking-Power-Menu.pdf#page=17) and the two additional journals in the kit to repeat both decisions. The [holding page](final/mine-holdings.png) and the [price example](final/mine-price.png) show how Up and Down select individual terms on a reading.
