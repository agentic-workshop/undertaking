# Dated holding reports

Accounts and Steward each open on the delivered statement. The filed shift, report age, condition and any reported cause appear above the accounts or appointments. A delivered warning of severity 5 or greater offers recall as the first choice in both tabs while someone remains assigned. A report of idle rigs directs the owner to inspect the site.

The second section shows the current shift and the next delivery. Accounts also shows any cargo received with the filed statement, current warehouse stock at a pit, and the opening agreement where applicable. Steward shows the appointment on file beside the owner's assignment. Ward support comes from the delivered statement, while the batch order reflects the current order.

## Host and controller evidence

Run from the repository root.

```sh
sh acceptance/undertaking-hours/flow/layout.sh acceptance/undertaking-hours/flow/statements/check.c
sh acceptance/undertaking-hours/audit/check.sh
sh acceptance/undertaking-hours/flow/layout.sh
```

- The focused fixture evaluated 929 cards and 13,489 occupied lines. It checked 3,690 returns from the matching contextual articles and 452 cancelled recall reviews, with zero layout failures. It tested every officer name at every holding. The widest report content was the delivered cargo row for 99 Cinder at 144 pixels including the option inset, against a 151-pixel edge.
- The fixture checked that an in-transit warning does not change either tab, that delivery reveals the named cause and recall in both tabs, and that idle rigs carry inspection advice. It checked the difference between filed and ordered appointments, between cargo received and stock held, and between filed ward support and a signed batch order.
- The audit used the real mail and injury model. The two-shift trip arrived after Shaw died when the owner rode without recall. Signing recall before the same trip kept Shaw alive and the signed repair restored lift service, payroll and ore sales.
- The complete host flow checked 26,094 cards and 252,556 lines with zero layout failures. The longest report footer was 149 pixels. No report row dropped a mark.

## GBDK object evidence

```sh
work=$(mktemp -d)
lcc="$HOME/Library/Application Support/modretro-chromatic/toolchain/.local/gbdk/bin/lcc"
"$lcc" -DMINE_BANKED_ROM -DMINE_HOURS -DMINE_TRIAL -DMINE_HOUSE -DMINE_CAMPAIGN \
    -Imine/src -Imine/house -Imine/campaign -Imine/build/campaign-hours \
    -Imine/campaign/hours -Imine/build/campaign-hours/hours -Wf-bo27 \
    -c -o "$work/directory.o" mine/campaign/directory.c
awk '/^A _CODE_27/{print}' "$work/directory.o"
```

The Hours directory object occupied `0x1ACE` bytes in bank 27. For the legacy comparison, the same compiler and bank flags built the previous and current `directory.c` with `MINE_HOURS` unset. The v5 build also omitted `MINE_TRIAL` and the v6 build kept it. The previous source came from `git show HEAD:mine/campaign/directory.c` at `3902f10`. `cmp` verified that the complete directory object for each edition was byte-identical to its previous version.

These results cover the production controller and LCD row compositor in a host process and native object compilation.
