# The Civic petitions

On deed `51A7`, the owner closes all six Civic files before standing for Lord Provost. The route begins with three wage depositions already filed in the shared `petition` journal. It then follows the scrip from Saint Orra to two lease books, railway receipts, burial dues and the timber supporting the working pits. Each petition signature takes one quarter. The owner earns wages, buys supplies and studies Metallurgy and Binding to make Coil and Seal.

| Petition | Signed verdict | Verdict fee | Standing at signature |
| --- | --- | ---: | --- |
| Bread on the Tally | Demand wages in coin | $5 | Pit Union 66 → 73, Glassworks 50 → 46 |
| The Standing Fare | Lease the Sunday path | $3 | Engine Hall 50 → 56, Pit Union 73 → 70 |
| The Dust Register | Endow a quiet ward | $4 and one Tonic | Physic Row 50 → 56, Pit Union 70 → 66 |
| Keys for Bare Rock | Contest the foreclosures | $8 | Seal Court 50 → 56, Exchange Bank 50 → 43 |
| The Pledged Pew | File both names in court | $5 | Pit Union 65 → 71, Ash Chapel 62 → 57 |
| The Weight of a Name | Open the safety hearing | $5 | Pit Union 74 → 84, Engine Hall 63 → 56 |
| The Weight of a Name | Take the repair bond | $6 | Engine Hall 63 → 70, Pit Union 74 → 68 |

The wage pledge refuses a signature until the bakehouse verdict is filed. The dust plate consumes one Glass before Moss offers a private ward. Arno's survey cast consumes one Seal. The owner receives another Seal by invoking Arno's heirloom and spends it on Tomas's verdict in *The Second Census*. The signed census opens Rill's public hearing and lowers its fee from $8 to $5. [Blocked wage pledge](wage-pledge-gate.png) · [Moss's verdict](moss-verdict.png) · [Arno's heirloom receipt](arno-seal.png) · [Rill's verdict](pew-verdict.png)

The owner weighs samples from the two leased pits and brings one Coil to Dove Relay to trace the freight after signing Voss's verdict. Matching the names waits for Rill's filed verdict. Archives I reduces that fee from $5 to $4. Shaw's public hearing remains closed until the Bell case *A Day's Red* has a verdict. Demanding a wash day there lowers Shaw's fee from $9 to $5. All four refused quotes omit the signature control and leave the ledger unchanged. [The unsigned dossier](shaw-verdicts.png)

Both branches open the same saved journal at shift 117, quarter 2. Each reviews and cancels its proposed verdict, then signs it. Naming the lost workers in public raises Pit Union standing. Taking the bond at Nine Bells preserves the disputed shift roll and raises Engine Hall standing. Both branches award Shaw's Brass Weight and spend it once to fit an iron grille against Wilds at Nine Bells. The two fresh boots at shift 120, quarter 1 retain the distinct verdicts, all six awards, the spent privileges and the new defence. The verification boots leave their battery images byte-identical. [Filed safety hearing](safety-hearing.png) · [Filed repair bond](repair-bond.png) · [Grille terms](brass-grille.png) · [Reloaded Treasury](treasury.png)

Rill's burial testimony also reaches Mara's Inkwell appeal, *A Face in Custody*. The branch that opens the safety hearing commutes Ari's sentence for $6 and receives a Glass. Glassworks rises from 52 to 59 and Ash Chapel falls from 57 to 53. The branch that takes the repair bond upholds Ari's sentence for $5 and receives two Salt. Glassworks falls to 47 and Ash Chapel rises to 63. Both branches review and abandon the other order first. On both fresh boots, the ruling remains filed and offers no further signature. [Commute](inkwell-commuted.png) · [Uphold](inkwell-upheld.png)

## Reproduction

Run from the repository root with Python and PyBoy. Put the matching `.noi` alongside the House of Hours ROM. Skip the first command if `routes` already contains the verified `petition` journal from that ROM.

```sh
rom=/path/to/undertaking.gbc
routes=/path/to/output

python3 -B acceptance/undertaking-hours/journeys/play.py "$routes" --rom "$rom" \
  --only deed --only commission --only leases --only petition
python3 -B acceptance/undertaking-hours/testimony/civic/play_civic.py "$routes" --rom "$rom"
```

[play_civic.py](play_civic.py) records timed pad inputs, reads the cartridge state to check the receipts and writes native 160 × 144 captures, ROM hashes and signed v7 battery images. All seven stages passed on PyBoy 2.9.0 with candidate 10, ROM SHA-256 `1ae0bf3dbeaec4002843e4179d8427dbf75aa72125532336432124e3b307905f`. The Civic stages used 4,994 pad inputs over 69,426 frames and produced 108 captures. These results come from native ROM emulation.

| Stage | Saved source | Evidence |
| --- | --- | --- |
| `civic-ledgers` | `petition` | Four verdicts, the wage pledge dependency and one Seal redeemed |
| `civic-witnesses` | `civic-ledgers` | The census opens the public burial hearing and the freight return reaches Shaw |
| `civic-weight` | `civic-witnesses` | Rill's burial ruling and the Bell testimony complete the final file |
| `civic-hearing`, `civic-bond` | `civic-weight` | Opposite verdicts, the grille and opposite Inkwell orders |
| `civic-hearing-check`, `civic-bond-check` | The respective signed branch | Six filed petitions, distinct rulings and intact journals |
