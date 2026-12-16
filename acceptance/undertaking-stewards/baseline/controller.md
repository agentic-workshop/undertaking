# Player route on Build 001

In the retail kit, start with **07 Red Abbey**, deed `51A7`. The House starts at Nine Bells in shift 9 with $51, Inez Shaw already posted, and two hands already assigned. The player authorizes the expansion locally, earns wages at Red Abbey and returns to inspect the result.

## Reproduce with a controller

1. At the title press A on **Enter**, then A on **Resume the House**. At Nine Bells choose **Enter live mine**. From the lift press Right once and Down four times for a view of the eastern gallery at column 11, depth 8. B opens Mine books.
2. Choose **Mine works → Crew and stations → Hire a hand $3**. Sign and close the receipt with B. Crew shows **Hands 3, Idle 1, Vacant 0**. Leave the new hand idle.
3. In **Mine works → Survey and work orders**, choose **Yield / best return**. A shorter route is **Select → Work → Plans and budget**. The review names Inez Shaw, quotes **Lay rails** at column 12, depth 8 for the first $4 job, and estimates $19 for the survey. Sign and choose **Read the work order**. It says **Survey due next shift**. Press Start and choose **Save to cartridge**. A cold restart preserves the order at shift 9.
4. **Select → Go → Region**. From Nine Bells move Left once and Up twice to Red Abbey. Press A for local actions, choose **Review journey**, then **Set out**. Close the arrival record. At Red Abbey choose **Run the works → Work a gang +$6 → Take the job**. Take four jobs. Save at shift 14 and cold restart. The House resumes at Red Abbey.
5. To check remotely, open **Select → Go → Holdings → Nine Bells**. Press Right for **Steward**, then choose **Read work order**. The work order says **Instruction completed**, **Last Fit drill**, column 13, depth 8, and **House spent $19 of $100**. The accompanying accounting statement displays a three-shift-old filing.
6. **Select → Go → Region**. From Red Abbey move Right once and Down twice to Nine Bells. Review the journey and set out. Back at Nine Bells in shift 15, revisit **Mine works → Survey and work orders → Read work order**. Enter the live mine again for the matching view. Save and cold restart once more to verify the rails, excavation and drill remain.

The rail at (12,8), excavation at (13,7) and (13,8), and connected, powered drill at (13,8) survived the final restart. The plant count rose from four to five. The signed cap was $100, the actual order spend was $19, and the House kept a $12 reserve. The $3 hire was a separate debit.

[Crew after hire](screens/crew-after-hire.png) · [Review](screens/yield-review.png) · [Signed order](screens/yield-signed.png) · [Shift 9 save](screens/saved-at-mine.png) · [Paid job](screens/paid-job.png) · [Away save](screens/saved-away.png) · [Completed order at Red Abbey](screens/remote-completed.png)

## Where the player gets stuck

- The untouched Practice 07 crew has zero idle hands. **Yield** shows **No hand free** and still permits **Sign**. The receipt says **Instructions signed** and the filed order initially says **Survey due next shift**. Taking three paid jobs in Red Abbey and returning at shift 14 yielded **No hand free** and $0 spent. Terrain and the four-machine register stayed unchanged. The **Terms** tab links “hand” to a glossary explaining the $3 hire and the crew list. The Review tab has no hiring action.
- The two menu labels are **Plans and budget** and **Survey and work orders**. **Yield / best return** becomes concrete once the review names a job. The retail guide introduces field hires and officer appointments separately. Practice 07 is presented as a lease lesson.
- The mine overview reads **Open   Steward Inez Shaw** after the player returns. Work Orders shows the last completed job and total spend. The live mine shows the physical extension.

[Blocked review](screens/blocked-review.png) · [Blocked after the trip](screens/blocked-after.png) · [Retail field guide](../../undertaking-edition/release/Undertaking-Build-001.pdf)
