# House of Hours journal

ONO-173 keeps two 4,096-byte SRAM slots. Each slot reserves 16 bytes for the commit marker, sequence, record length, claim mask and CRC. The writer invalidates the destination, verifies its writes and decodes the result in a checkpoint bank before committing. The reader tries the prior slot if the newest slot fails either check.

## Capacity

The v7 record stores the packed Realm followed by each owned claim. Each claim keeps all 441 fixed bytes and a 100-byte occupancy map. A floor with tracks and lamps takes half a byte. An ore stock from 1 to 127 takes one byte. A floor with a structure adds one byte to its floor entry. This includes both the arc anchor and its capacitor.

| Item | Bytes |
| --- | ---: |
| Fixed claim data and occupancy | 541 |
| Up to 272 floors | 136 |
| Up to 182 ore cells | 182 |
| Up to 48 structural cells | 48 |
| Maximum packed claim | 907 |
| Three claims and the 1,340-byte Realm | 4,061 |
| Three claims at the 1,344-byte Realm limit | 4,065 |
| Available per slot | 4,080 |

The bookmark omits six immutable bedrock rows in each claim and restores those rows as solid rock. All mutable bytes are copied directly. A full bookmark with the current Realm is 6,143 bytes against 6,176 available, and the compile-time Realm limit allows 6,147 bytes.

## Compatibility and reproduction

The v4, v5 and v6 prefixes were 912, 1,008 and 1,013 bytes. The importer inserts six empty officer slots between the original officers and the chronicle. It preserves the existing officers, money, carried goods, RNG, accounts, excavations and ore amounts. The new House starts with the four economic terms and any valid paid Chapel visits. The old East permit expires. Existing drill and tower posts carry over to the crew ledger. The patent book adopts research already present in any owned mine and applies it across the holdings. Hours derives its market quotes and mineral labels from the new edition's rules. A later save writes the other slot.

Run the packed host test after building the Hours cartridge. Supply an existing output directory to export a v4 SRAM fixture, a full v7 SRAM image and a packed Realm followed by its three raw claims. Run the native checks with the project's PyBoy Python. Set `JOURNAL_BUILD_DIR` to the absolute build directory when checking an isolated link.

```sh
fixtures=$(mktemp -d)
sh acceptance/undertaking-hours/journal/host.sh "$fixtures"
"${REPLAY_PYTHON:-python3}" -B acceptance/undertaking-hours/journal/native.py \
  --rom mine/build/campaign-hours/undertaking.gbc \
  --volatile mine/build/campaign-hours/undertaking-volatile.gbc \
  --fixtures "$fixtures"
sh acceptance/undertaking-trials/journal/host.sh
```

## Results

The integrated packed host suite imported a v4 record derived from the archived shift-24 v5 deed, the original v5 record, and v6 records from shifts 31 and 147. It checked inherited posts and patents, including separate technologies from two mines, then compared the restored mine bytes after patent reconciliation. It verified retired permits, retained Chapel visits and fallback to each older format. The capacity fixture packed 4,061 bytes with 72 machines, 12 officers, cases, heirlooms, plans, crews and recorded officer identities. It exercised 4,072 torn write prefixes, CRC errors, CRC-valid malformed records, overflow, sequence rollover and live-state isolation.

The linked GBDK cartridge passed pad-driven PyBoy cold imports of all four archived fixtures and cold resumed their subsequent v7 commits. It also cold resumed the full v7 fixture, committed its 4,061 bytes, preserved the previous SRAM slot and fell back when the newer slot was damaged. The no-SRAM cartridge restored the full 6,143-byte bookmark across both WRAM banks, preserved the unused bytes of the checkpoint span and lost the bookmark after a power cycle.

| Tested GBDK image | SHA-256 |
| --- | --- |
| Battery | `20797cdfaa2c9c87a4874409b5ed43b1c06183416969e5ed78c35d8fc6808938` |
| No SRAM | `548510da1c529710e5a0918a9046d30d5cd03c8cc6c20ba8fd97ba87b0949743` |

The Classic and Trial host suites passed. Their GBDK journal objects matched the objects compiled from revision `3902f10` byte for byte.
