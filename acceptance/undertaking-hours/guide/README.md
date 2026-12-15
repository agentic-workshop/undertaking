# ONO-200 · The House of Hours field guide

The Hours cartridge has a separate illustrated Codex, Quill cards and primer. The Codex keeps the engravings, specimen plates, index, related articles and gated summit leaves. Its Contents adds House of Hours. Up and Down move through the choices and continue vertically between leaves. The parent line shows the current leaf and the number of leaves. A follows a link. B restores the previous article, leaf and selected choice.

The revised texts explain how to read a quote, keep wages and coal funded, commission a mine plan, appoint an officer, judge the four hazards, buy a patent and follow a case. The first repair still requires an opening note and a separate $12 payment from the pit till. Later recovery advises comparing live equipment, pit arrears, staff and bunker stock. The Handbook uses House cash for coal lots and pit cash for wages, and explains the difference between a signed quarter and a free inspection. The older editions keep their original text and horizontal page turns.

## Evidence

| Check | Result |
| --- | --- |
| [Compiler and decoder](compiler.json) | 141 records, 323 leaves and six gated alternates. Every body, link, mark and caption fits the native layout. All outputs are deterministic. Rejected malformed and private entries. Checked the current recovery, staffing, fuel, time, industry and casebook copy. |
| [Controller](trail.json) | 1,044 links across all 323 leaves verified using the same C button controller as the ROM. Tested the Broken lift route, reverse traversal, boundaries and exact focus restoration. |
| [Primer and tutorial](layout.json) | Rendered 216 primer scenarios, 80 live and reviewed tutorial cards and eight chapter pages through the real page builders and letterpress. The widest occupied line was 142 pixels, including its inset. |
| Native compilation | Compiled the primer, tutorial, tutor pages, reader and trail with GBDK. Bank 124 uses 11,851 bytes for the trail and its share of the Codex, leaving 4,533 bytes. |
| v5 and v6 | Regenerated and decoded both catalogues. Each set of six data-bank C files and its dispatcher matched the corresponding existing edition byte for byte. The original horizontal trail suite also passed against the v6 vector. |
| [PyBoy](replay.json) | At a broken lift, paused at X10 D4 on tick 42. Read both Broken lift leaves, returned to the same field and confirmed the $12 fitting. After repair, opened Coal bunker from the Journal and returned to the exact Guide choice. Reviewed and closed Price a lot without changing the shift, quarters, purses, goods or prices. The replay binds these observations to the ROM hash in its report. |

- [Broken lift, first leaf](broken-lift.png)
- [Fitting advice, second leaf](lift-fitting-advice.png)
- [Bunker advice from the Journal](coal-bunker-advice.png)
- [Quill reviews the Exchange](quill-price-a-lot.png)

The controller and layout checks run on the host. The replay runs the linked cartridge through PyBoy. This evidence contains no browser or physical-cartridge observation.

## Reproduce

From the project root, run:

```sh
work=$(mktemp -d)
(cd mine && node house/art/export.mjs "$work")
node mine/campaign/codex/compiler/pack.mjs "$work" --hours
node mine/campaign/codex/compiler/verify.mjs "$work" --hours

cc -std=c99 -Wall -Wextra -Werror -pedantic -DMINE_HOURS \
  -Imine/src -Imine/campaign/codex/navigation -I"$work" \
  mine/campaign/codex/navigation/trail.c acceptance/undertaking-hours/guide/trail.c \
  -o "$work/trail"
ids=$(node -p 'const rows=require(process.argv[1]).records; ["first","drum","first_note","pit_credit"].map(key=>rows.find(row=>row.key===key).id).join(" ")' "$work/codex.json")
# Split the four generated record IDs into individual arguments.
printf '%s\n' "$ids" | xargs "$work/trail"

cc -std=c99 -Wall -Wextra -Werror -pedantic -fsanitize=address,undefined \
  -DMINE_HOURS -DMINE_TRIAL -DMINE_HOUSE -DMINE_CAMPAIGN \
  -Imine/src -Imine/campaign -Imine/house -I"$work" \
  mine/campaign/primer.c mine/campaign/tutorial.c mine/campaign/tutor_pages.c \
  acceptance/undertaking-hours/guide/layout.c -o "$work/layout"
"$work/layout"

UNDERTAKING_HOURS=1 python3 -B acceptance/undertaking-hours/guide/replay.py "$work/replay"
```

The replay requires PyBoy and a linked Hours cartridge with its adjacent symbol table. For a linked-bank check, run `node mine/campaign/codex/compiler/verify.mjs mine/build/campaign-hours mine/build/campaign-hours/undertaking.gbc --hours` against the current build.
