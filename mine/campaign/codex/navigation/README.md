# Reading trail

The reader owns a `CodexTrail` for the duration of a lookup. Start it with
`codex_trail_open`. After composing each leaf, pass its leaf count, number of
visible choices, WRAM vector of target IDs and total number of IDs to
`codex_trail_key`. Supply the raw held pad on every poll, including zero.
Keep the leaf's target vector valid through release of A.

| Result | Reader action |
| --- | --- |
| `TRAIL_NONE` | Keep the current display. |
| `TRAIL_CURSOR` | Move the row marker to `cursor`. |
| `TRAIL_REDRAW` | Compose `id`, `leaf` and mark `cursor`. |
| `TRAIL_BACK` | Restore the caller's entry row. |
| `TRAIL_EXIT` | Use the caller's direct Start return. |

Both exits require the caller to consume still-held buttons before handing
control back. The trail ignores input until the first neutral sample on
entry. A and B fire once, on release or after two further samples. Sampling
both together cancels a pending press until neutral, including a staggered
release. An overlapping face button cannot follow Select into Contents.
Each direction fires immediately, repeats after 16 polls and then every
six polls. Multiple simultaneous directions have no effect.

IDs and positions begin at zero. Contents is ID 0. Left and Right wrap
between leaves and move focus to the first row. A one-leaf article keeps
its focus. Up and Down wrap within the visible rows. An empty range still
accepts turn, Back, Select and Start. A missing target, an out-of-range
ID or a link to the exact current position leaves the trail intact.

Each list leaf is one viewport. A bookmark stores its ID, leaf and row,
so B restores the same text and selection. Select remembers the previous
position and jumps to the first row of Contents. Repeating Select there
does nothing. B retraces until the trail is empty and then exits. Start
always offers a direct way out.

The first departure from Contents reserves slot 0. Slots 1 through 15 hold
the most recent visits in a ring. Older intermediate visits fall away as
the ring fills. Retracing and then following a different link keeps the
same root. The state takes 55 bytes, seven active bytes and sixteen
three-byte bookmarks. It contains no pointers, game actions or journal
fields.

## Controller proof

Run from `mine/` in a private copy. The command prints a JSON trace.

```sh
clang -std=c99 -Wall -Wextra -Werror -pedantic -O2 -Isrc \
  campaign/codex/navigation/trail.c campaign/codex/navigation/trail_test.c \
  -o /tmp/trail-test
/tmp/trail-test
```

For the complete book, add `-DCODEX_AUDIT -Ibuild/campaign` after generating
`codex_audit.h`. Its `codex_audit` array contains one `CodexAuditLeaf` per
leaf in ascending ID and leaf order. Each record supplies ID, leaf index,
total leaves for that ID, row count and the visible target vector. The
test walks the graph from a fresh Contents screen with pad input, checks
every link and reversal, and rejects unreachable or malformed records.
Keep assertions enabled.

The standalone trace includes a lookup and its full reversal, held
buttons, the repeat schedule, a twelve-page list, invalid destinations,
and the surviving trail after 65,536 links with repeated forks.
