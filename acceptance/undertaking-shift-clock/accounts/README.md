# ONO-249 · Accounts at the bell

The Exchange receipt carries the signed cash and stock figures, the current House purse, and the net cash change if the bell settled other business. The mine books show the source and destination of a draw. A crew receipt can show the newly filed output and costs when its order closes the shift. Both mine statement tabs lead to the named pit's live bunker. A standing bid shows its trigger and the four-sack cost plus the $12 kept in the House.

| First Shift example | Observed result |
| --- | --- |
| Pages 8–9, first sale and draw | Six ore brought in $30 gross. The quote shows $4 wages paid, $7 note paid, $23 sales after the note, and $61 in the pit till. The draw moves $37 and keeps $24 at the pit. |
| Pages 13–14, hiring at the bell | The fourth quarter closed with two ore sold for $10. The filed costs were $5 including $3 wages. The pit kept $28 and House cash was $27. |
| Pages 43–44, trade and mail | The Ichor sale showed $36 at signature and $36 current cash. The $13 Cinder buy took the signature purse from $18 to $5. The live House had $17 after the $12 bell change. |
| Page 50, standing coal bid | A $3 ceiling requires $24 at the ceiling, including $12 kept. A $7 House shows a $17 gap. Signing the instruction spends a quarter and still permits the next delivery when the funding and work conditions are met. |
| Pages 58 and 98, remote coal | From Red Abbey, four sacks cost $4 and took the Nine Bells bunker to five. A direct statement link reached the same bunker and retained the selected mine on return. |

[Native controller replay](replay.py) · [Observed screen text and cartridge identity](observed.json)

## Reproduce

Run from the project root with GBDK and PyBoy installed. The replay uses the original First Shift pad routes and disposable copies of the version 7 lesson journals. The output includes 160×144 LCD images and the ROM and symbol digests.

```sh
make -C mine campaign-hours-check
python3 -B acceptance/undertaking-shift-clock/accounts/replay.py \
  --rom mine/build/campaign-hours/undertaking.gbc --out /tmp/undertaking-accounts
python3 -B acceptance/undertaking-hours/settlement/replay.py \
  /tmp/undertaking-settlement --rom mine/build/campaign-hours/undertaking.gbc \
  --require-corrected-receipts
sh acceptance/undertaking-hours/colliery/host.sh
sh acceptance/undertaking-hours/flow/layout.sh \
  acceptance/undertaking-hours/flow/statements/check.c
```

The accounts build passed the 128-bank link check. The settlement route also verified cancellation, 11-unit lot prices, the $4 debt debit and the terminal crisis receipt. The colliery suite verified exact funding with $12 held, refusal with $11 left, and one reserve shared by two eligible bids. The statement fixture checked 929 report cards and 3,690 glossary returns with zero layout failures.

The recorded LCDs and observations use the integrated Clock Edition candidate identified in [the link record](../controls/candidate-link.json).

## Last-quarter transfer

At 3/4 the next quarter closes the shift. An ore sale can send cash above $28 back to the House by post. In [the paid-work example](../playtest/first-shift/paid-work/README.md) the first deposit takes the House from $34 to $10 at signature. The sale and remittance leave $39 in the House and $28 in the pit. The second deposit at 0/4 leaves $15 in the House and $52 in the pit. The new warning appears only on a valid transfer that closes the shift. Cancel keeps the balances, time and selection.

The $10 at signature is $34 minus $24. The first displayed House balance after signing is $39.
