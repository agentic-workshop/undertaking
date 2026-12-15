# ONO-202 · Decisions in the books

The same controls cover the House, cities, leases and their reports. **Left / Right** change the subject. **Up / Down** move through choices and continue onto the next leaf. The narrow brass rail shows the reading position. **A** on an information mark opens the appropriate entry. **B** restores the tab, leaf and selected row. Price and consequence appear before the signature. The atlas, recipe diagram and live field retain spatial movement.

| Decision | What the owner can see before acting |
| --- | --- |
| Can I pay this note? | [Finance](finance/README.md) separates the advance, amount to repay, remaining term and the exact bell when payment falls due. The collection date moves immediately if signing closes a shift. |
| How safe is this holding? | [Statements](statements/README.md) show the filing date, age, condition, cause, dispatch time and the officer on record. The [repair shortcut](../opening/focus/README.md) centres the faulty rig at either zoom. |
| Is a new study worth it? | [A locked skill](research/README.md) leads directly to its prerequisite. The [wet plan](wet/README.md) displays the saving for the quoted route, including $0 when every cut has reached its minimum. |
| What can the House change? | [Office sponsorship](../articles/README.md) quotes terms with and without an article. [Support, guard and advances](council/README.md) separate a ward’s vote from the cost of defending it. |
| Should I stand now? | The [Council checklist](council.png) shows qualifying mines, votes, Seal, surety, cash, signature time and crisis time. [Three paths](ascent/README.md) shows [supplies](provisions.png), [travel](road.png) and [resolve](resolve.png). This [late route](road-without-relief.png) cannot finish without more time. |
| What does this line mean? | The [illustrated reader](reader/README.md) covers 141 records on 323 leaves. The [Codex of terms](../glossary/README.md) includes a 155-entry index, live study levels and prices, and case-specific help that respects discovery. |

## Checks

The production row compositor measured 26,142 cards and 253,726 populated rows across 97 page types. The test found zero layout failures and no dropped ware marks. It followed 9,036 help links back to their original selections, cancelled 3,001 review tickets, settled 1,386 lots and confirmed 49 refusals remained unsigned. [Measurements](metrics.md) · [Full per-page output](layout.txt)

On native cartridge `2aee0694`, 1,674 sections produced 4,745 exact help returns across a played House, an empty fixture and a maximum fixture. Their 18,718 pad presses yielded no controller or semantic errors. The probes confirmed the rendered information mark and the restored cursor pixels and checked that inspection never changed either simulation or SRAM. [Procedure](../help_checks/README.md) · [Final build checks](../qualification/README.md)

Run from the repository root with the Hours toolchain. The host suites exercise controlled extremes. The native cases use the linked 160 × 144 cartridge.

```sh
a=acceptance/undertaking-hours
sh "$a/qualification/host/run.sh" flow statements council finance ascent research wet
for profile in live low high; do
    python3 -B "$a/help_checks/replay.py" "$OUT/$profile" \
        --rom mine/build/campaign-hours/undertaking.gbc --profile "$profile" --strict-topics
done
```
