# Steward work orders

ONO-319 verifies that a player can understand what work a steward may order, give separate authority for crew and coal, and stop a standing order after an expansion.

## Goal journeys

| Goal | Controller path and outcome |
| --- | --- |
| Appoint a steward before delegating | In Practice 01, recall Inez Shaw from the Nine Bells statement. Open Core → Work → Plans and budget, switch to Standing, and review Yield. The signature is unavailable. Open the appointment list directly, then press B and check that the quote and Standing tab return at the same cash balance and quarter. Return to the appointment list and post Inez again. The mine has a steward and no signed work order. |
| Get a working extension while away | In Practice 07, remove the bundled standing coal bid so the player chooses the new ceiling. Check the four priorities on both tabs. Open Standing Yield. The mine is already working and has no free hand. Read the crew and coal pages from the quote, then return without signing and check the accounts. Sign a $3 hire, leave the hand idle, and review the owner-job alternative. Return to Standing and separately set the coal bid to $4 per sack. Sign Yield after reading the job, project destination, cost estimate, and lifetime spending limit. |
| Read completed work, then stop | Save the signed order and cold resume. Travel to Red Abbey and work three paid shifts. Open Holdings → Nine Bells → Steward → Read work order. Inspect the completed drill and House spend from Red Abbey. Return to Nine Bells, verify the connected and staffed drill, then withdraw the order. Check that withdrawal costs $0 and an additional shift leaves the completed-work record intact. |
| Keep an existing single project | Use released Build 001 to sign Yield and save to cartridge. Resume the resulting v7 journal on the candidate. The original project is still on file with its original budget and officer. Trying Standing Yield cannot replace it. Back returns to the Standing tab and the House accounts stay the same. |

## Reproduce

Run the pad replay from the repository root with PyBoy and Pillow installed. Supply the candidate ROM and its adjacent linker symbols.

```sh
UNDERTAKING_HOURS=1 PYTHONPATH="$PWD/mine/campaign:$PWD/mine/tools/replay" \
  python3 -B acceptance/undertaking-stewards/instruction/replay.py \
  --rom "$candidate_rom" --out /tmp/ono-319-replay
```

The replay reads the cartridge symbols for assertions. All changes use the Game Boy pad, and cold resumes use data saved through the in-game Journal. Each journey records the pad timings and native LCD images. The verdict identifies the exact ROM and linker symbols and records the installed drill's position and spend.
