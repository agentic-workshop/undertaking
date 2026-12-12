# Field Codex authoring

The cartridge has no keyboard. Find a rule either by its subject in Contents or by a symptom, name or synonym in A to Z. [shelf.mjs](shelf.mjs) assigns every source key a single home. The two entries in `example` are a build fixture with two leaves and a deliberate cycle. Keep keys stable if display titles change. Numeric IDs are local to the linked ROM. The reader writes nothing into the save.

Each lane supplies one default-exported JavaScript array in `entries/<lane>/index.mjs`. Make the entries in the same form as the fixture. Use all the keys for that lane, exactly once. Use a title of at most 130 pixels, a unique set of index aliases and a source path relative to mine. The icon key comes from [plates.mjs](../specimens/plates.mjs). The compiler adds the heading, parent subject, page count, marker, captions and footer. Give each leaf up to two ordered `see` links to article keys. Reciprocal links and longer cycles are welcome. Keep links, title, aliases and copy safe to show on a fresh cartridge.

## Space for one idea

| Leaf | How to specify it | Lines available |
|---|---|---|
| Engraving | Use an `art` key in `banners` | 8 |
| Portrait | Choose a key in `portraits` | 3 |
| Specimens | Choose a banner and a separate `plate` key | 3 below the specimens |
| Worked ledger | Use `art: 'NONE'` | 13 |

Break the text into a `lines` array. Each string fits at most 150 pixels and 39 printable cartridge characters. A blank string leaves a line of breathing room. Use plain quotes, hyphens, numerals and the button names A, B, Start, Select and D-pad. The actual House typeface determines the width. Aim for concise practical advice. A player who only sees one leaf should still find a useful answer. Prices that vary by deed need to be labelled as examples. A chapter can point to a menu or quote but cannot place an order.

## Disclosure

The default policy is `public` for the entire book, including all aliases and links. Keep regional examples generic and never use a chosen power, ending, pending event or unseen personal status in the catalogue. A later explanation may carry the general heading of an event by which the player unlocks it. Keep the same title, illustration, links and leaf count. That leaf may supply `known` as a second array of lines plus `requires: 'crisis'` to replace only the body after a public awakening. The safe `lines` remain the sole title version. No active memory is consulted at the title.

## Routing

Lists use up to eight rows. Contents includes a route to A to Z on each leaf. Index ranges are ordered groups of letters. Numbers and dollar signs sort by the first letter of the spoken term. A blank range has no active entry. On all lists Up and Down move the marker, Left and Right turn pages, A opens the chosen row and B retraces the last step. Select goes to Contents. Start exits directly. The same entry has the same key and content from every entrance.


## Cartridge replay interface

The compiler writes `build/campaign/codex.json` with a top-level `records` array in numeric order. Each record is `{id,key,title,kind,home,pages,...}`. The `kind` is contents, ranges, section, index or article. Contents is ID 0 (key contents). A to Z is ID 1 (key ranges). Subject keys match the shelves. Each index group uses key index_ABC, index_DEF and so on. Article home is the shelf key.

Each zero-based `pages[leaf]` has `{template,art,plate,aside,start,targets,icons,runs,known,...}`. Art, plate and icons are string keys. An absent image uses NONE. Targets are integer IDs in cursor order. Runs have the same roles, native positions, text and styles as layout.mjs. If present, `known` is a replacement runs array with the complete visible page after awakening. Other fields are unchanged. A fresh title always uses runs.

While in the book the selected WRAM bank is 2. The reader's trail starts at $D3C0 with four bytes id, leaf, cursor, depth. Album at $D400 has page PG_CODEX, ref equal to id, cursor and choices in the usual places and ready at offset 6. Read only with bank 2, page PG_CODEX and ready 1. The selected ID, leaf, focus and depth are stable then. Wait for neutral before the next input. The title and mine pause entrances take the existing Codex rows. At the House use Start, then the Read Codex row with OP_CODEX. Follow the existing campaign playtest conventions for symbols, button duration and physical 160 by 144 captures.
