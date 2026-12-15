# ONO-176 · The House of Hours

The House opens from the pit or Saint Orra. The desk shows your place, shift and quarter, cash, crisis time, unread dispatches and the next objective. An arrears notice opens the signed report or city debt ledger. A vacancy opens a posting sheet. The most urgent reported damage opens its holding's report. Remote damage and a death awaiting delivery leave the desk unchanged until the report arrives.

| Tab | Where it leads |
| --- | --- |
| Desk | Here, clock and cash help, Night Post, notices, the current objective and Council readiness |
| Staff | Company register, hiring hall, four House offices and the city regent |
| Works | Shift orders, mine plans, crews, coal, danger and defences, title reports, sheets, maps, rail and the Consignment Office |
| Trade | Treasury, balance sheet, debt, credit, market forecast, warehouse, recipes and patents |
| Deed | Owner and House sheets, reputation, casebook, save and restore, field guide and manual |

## Host evidence

Run from the repository root after generating `mine/build/campaign-trial/face.h` or set `FACE_DIR` to the generated Hours font directory.

```sh
sh acceptance/undertaking-hours/house/host.sh
```

The fixture exercised 46 cards and 462 rendered text lines across the pit, Saint Orra and country, covering both House page IDs and all five tabs. It checked the three notice routes, city debt and writ, the crisis countdown, maximum cash and shift, packed selection rows, public versus undelivered information, valid text on the native letterpress, and the destinations in the table. Page construction left the campaign record byte-identical. The widest selectable text was 126 pixels against a 137-pixel allowance. The widest prose was the 149-pixel shared footer, which is centred outside the scroll track.

GBDK compiled `cabinet.c` warning-free with the Hours edition flags. The separate test allocation in ROM bank 70 contained 5,968 bytes of code and constants.

## Cartridge replay

`replay.py` is the controller check for an integrated Hours ROM. It opens the desk from both the pit and city, enters destinations with A, checks exact B return positions, verifies Start, and records LCD captures. The host fixture provides the seeded alert conditions, independently of controller or hardware observations.

```sh
python3 acceptance/undertaking-hours/house/replay.py /private/tmp/undertaking-house-replay
```

The [linked replay](house.json) passed on `eef7ce4a` using 145 pad presses and 3,085 LCD frames. Compare the same desk [at a mine](house-from-pit.png) and [in town](house-from-city.png), then [the hiring hall](house-hiring-hall.png). Physical handheld inspection is outstanding.
