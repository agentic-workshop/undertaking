# ONO-194 · The Bell Below

This evidence covers the six Bell files in the native House of Hours edition. Their source is [bell.mjs](../../../mine/campaign/hours/stories/bell.mjs).

| File | Physical testimony | Public verdict | Private verdict | Heirloom |
| --- | --- | --- | --- | --- |
| 0 · The Six Coats | Salt lifts six names from the ferry tickets. | Print the crossing roll for pension claims. The Union hall takes in those evicted. | Liv seals the names. Families retain their works lodging and lose the claim. | Ferry Sixpence |
| 1 · Strix's Spare Hour | A second dial wired with Coil counts the lost hour. | Present the timekeeping for wages. Strix dismisses the men who signed. | Keep the third run and swear its living crew are ghosts. | Still Clock |
| 2 · A Day's Red | Tonic dresses scalds concealed by a change of cuffs. | File the surgeon's list and win a wash day. The deputation loses its places. | Buy salve under confidence. The surgeon keeps the list and Reuss keeps the debts. | Red Thimble |
| 3 · The Dead Quorum | Glass and lamplight expose grave numbers on death slips. | Invalidate the dead directors' ballots. Reuss calls the widows' mortgages. | Witness the proxies in exchange for a year's reprieve. | Dead Stamp |
| 4 · The Hush Pipe | Coil lets Vesna record knocks in the ventilator valve. | Give the pipe to the magistrate. The pit works without the brass lung. | Soundproof the hearing room and keep the lung running. | Hush Pipe |
| 5 · The Last Name | Cinder takes an impression of the names cut on a clapper. | File the dead workers and their employers together. The House takes the obligation to hear claims. | Ring one common toll under an unsigned stone. The Club buys the bronze. | Name Clapper |

Corda's fares lead through Strix's clocks to the Claret paybooks. Reuss holds the dyers' debts and the directors' votes. The brass lung brings the voice of one director into the same record as the workers. The final testimony concerns who must answer the dead. Every file has three stages and two permanent verdicts. Both verdicts award the listed heirloom and produce different faction standing changes.

File 1 accepts testimony from file 0 and costs $2 less to open if its roll was printed. Either verdict on file 3 opens file 4. A witnessed proxy reduces the price of Vesna's audience by $2, while striking the proxies reduces the price of the final rubbing by $3. The Bell roll also affects Stag file 9 and Moth file 14. Printing it reduces the respective prices by $2 and $3. The Moth file accepts a closed Bell file from either verdict.

The clerks, instruments and testimony concern the Bell Below's claims. None of them identifies the deed's hidden Sleeper. The authored outcomes describe the fiction of each verdict. Cash, goods, faction standing, case state and relic identity are the inputs to the shared case model.

## Validation

Ran from the repository root on 2026-12-15 in Brisbane.

```sh
node --check mine/campaign/hours/stories/bell.mjs
node mine/campaign/hours/docket.mjs --story bell
mkdir -p /private/tmp/undertaking-bell
node mine/campaign/hours/docket.mjs --story bell /private/tmp/undertaking-bell/bell.c
cc -std=c99 -Wall -Wextra -Werror -pedantic -fpack-struct=1 \
  -DMINE_HOURS -DMINE_TRIAL -DMINE_HOUSE -DMINE_CAMPAIGN \
  -Imine/src -Imine/campaign -Imine/campaign/hours -Imine/house \
  -Imine/build/campaign-trial -fsyntax-only /private/tmp/undertaking-bell/bell.c
"$HOME/Library/Application Support/modretro-chromatic/toolchain/.local/gbdk/bin/lcc" \
  -DMINE_BANKED_ROM -DMINE_HOURS -DMINE_TRIAL -DMINE_HOUSE -DMINE_CAMPAIGN \
  -Imine/src -Imine/campaign -Imine/campaign/hours -Imine/house \
  -Imine/build/campaign-trial -Wf-bo70 -c \
  -o /private/tmp/undertaking-bell/bell.o /private/tmp/undertaking-bell/bell.c
rg '^A _CODE_70' /private/tmp/undertaking-bell/bell.o
```

All commands passed. The dossier validator reported six cases, 18 stages and 12 verdicts. It checked printable text, native type widths, 39-character wrapped rows, three-row prose limits, known holdings and materials, backward-only case links and verdict aid, and distinct outcomes and standing effects. Native compilation produced a 5,749-byte bank section (`0x1675`) with zero bytes in the object's RAM sections. This is source, generator and isolated native object evidence. No controller, browser or hardware run was performed for this packet.
