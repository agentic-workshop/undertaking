# ONO-161 Ash Chapel offerings

The first paid visit quotes 1 Tonic per offering. The second and later visits quote 2 in the playable trial. The first calibration went up to 3. A successful offering extends the clock by five shifts and fixes the price for the rest of the visit. A journey out of Ash Chapel ends the visit. Opening a travel ticket or entering the Chapel again while already there preserves the current quote.

The Chapel card shows the offering price and Tonic held before the player acts. After payment it previews the quote for the next visit. The pact still takes 1 Tonic, including on a visit where a ward costs 2.

## Host evidence

The check covers the playable cap of 2 and a sensitivity build capped at 3. It drives the production model, page builder, controls, glyph widths, and save codec. Fixtures set inventory and the opening crisis clock. Travel, wait, offers, pact signatures, saves, restores, and summit choices run through the game.

- At T28 an offering gives T33. At T29 or T33 it refuses without charging. An offering at T1 buys five additional shifts. Both accepted and refused offers leave the turn, RNG, and event index alone.
- Exact stock pays once. Short stock, missed visits, canceled travel, invalid travel, and same-place travel preserve the visit count. The test repeats departures past the cap and reloads both a paid Chapel visit and a ledger saved away from the Chapel.
- The checked pages show the right quotes at maximum stock. The pact can be canceled, refused for lack of stock, or signed at its one-Tonic price. All four endings remain reachable in the fixtures. The zero-rule control keeps the original price through two paid visits.

Run from the repository root. The packed host layout matches the cartridge journal.

```sh
out=$(mktemp -d /tmp/ono-chapel.XXXXXXXX)
make -C mine -f Makefile -f ../acceptance/undertaking-trials/chapel/chapel.mk \
  COUT="$out" -j2 campaign-chapel-trial-test
```
