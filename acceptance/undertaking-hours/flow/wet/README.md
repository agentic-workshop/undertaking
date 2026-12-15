# Drainage on a live work ticket

At the active pit, a wet plan's review shows how much the next Drainage rank would save on the displayed work list. Each remaining wet cut above its $1 floor contributes $1. Survey and Second Survey discounts already count toward that floor. A one-job ticket applies the comparison only to the job the owner can sign on that ticket. At rank V the line shows the rank in force and $0 more. An away ticket says when the survey will take place.

The estimate shares the quote's actual job prices and chosen route. It comes from one byte in the transient quote. The review opens the Drainage Manual at the estimate and B returns to the same ticket and selection.

## Matched work lists

| Work on deed 51A7 | Current price | Same work at the next rank | Ticket saving |
| --- | ---: | ---: | ---: |
| First shallow wet cut with Drainage II | $2 | $1 at III | $1 |
| Shallow face at column 6, depth 23 with Drainage IV | $43 | $43 at V | $0 |
| Deep face at column 5, depth 39 with Drainage IV | $75 | $72 at V | $3 |
| Deep face with Drainage V | $72 | V in force | $0 more |
| Deep face with Drainage II, Survey II and Second Survey | $63 | $63 at III | $0 |

The focused host proof checks both routes at every Drainage rank, including refusal before I. It checks a dry shaft job on a plan with later wet cuts and an away ticket while the wet mine is still active in memory. It checks the exact cancellation and Manual return positions and compares the realm, simulation and terrain bytes and wave random state before and after review. Signing the shallow job at II charges the House $2 and opens the quoted pad. The wider combinations suite still obtains the original route totals at every rank.

## LCD and controller

The host production compositor checked 16 cards and 214 occupied rows with zero layout failures. The widest row, including its option inset, was 150 pixels. Seven Manual visits and eight ticket cancellations preserved the original selection.

PyBoy 2.9.0 resumed four prepared v7 journals, opened each ticket with the native pad, and followed the estimate to the Drainage Manual. Each B return restored the same focus and an identical 160×144 quote image. B from the ticket restored the chosen plan without changing the realm. Signing the one-job ticket deducted $2. Signing each managed mandate left the House cash unchanged. [Replay results and ROM identity](replay.json)

| Native LCD | Witness |
| --- | --- |
| [Shallow job, Drainage II](shallow-ii.png) | $2 now and $1 saved at III |
| [Shallow plan, Drainage IV](shallow-iv.png) | $43 survey and $0 saved at V |
| [Deep plan, Drainage IV](deep-iv.png) | $75 survey and $3 saved at V |
| [Deep plan, Drainage V](deep-v.png) | $72 survey with the maximum rank in force |

Run from the workspace root. Set `ROM` to a linked Hours ROM with its `.noi` file next to it, and `PYTHON` to a Python environment with PyBoy.

```sh
sh acceptance/undertaking-hours/flow/layout.sh acceptance/undertaking-hours/flow/wet/check.c
sh acceptance/undertaking-hours/combinations/run.sh

work=$(mktemp -d)
WET_FIXTURE_DIR="$work" CC="$PWD/acceptance/undertaking-hours/flow/wet/save-fixtures.sh" \
    sh acceptance/undertaking-hours/flow/layout.sh acceptance/undertaking-hours/flow/wet/check.c
"$PYTHON" -B acceptance/undertaking-hours/flow/wet/replay.py "$ROM" "$work" "$work/lcd"
```

The fixture exporter adds a readout to a temporary copy of the host journal so it can write the production v7 battery bytes. The native replay reads these journals through the cartridge's Resume card and uses pad input for every action.

## GBDK objects

GBDK 4.5.0 compiled `orders.c` to `0x11A0` bytes in bank 95 and `plans.c` to `0x1A0B` bytes in bank 96. The following uses Hours build headers and puts the resulting objects in scratch space.

```sh
work=$(mktemp -d)
lcc="$HOME/Library/Application Support/modretro-chromatic/toolchain/.local/gbdk/bin/lcc"
for pair in orders:95 plans:96; do
    source=${pair%:*}
    bank=${pair#*:}
    "$lcc" -DMINE_BANKED_ROM -DMINE_HOURS -DMINE_TRIAL -DMINE_HOUSE -DMINE_CAMPAIGN \
        -Imine/src -Imine/campaign -Imine/house -Imine/build/campaign-hours \
        -Imine/campaign/hours -Imine/build/campaign-hours/hours "-Wf-bo$bank" \
        -c -o "$work/$source.o" "mine/campaign/hours/$source.c"
done
```
