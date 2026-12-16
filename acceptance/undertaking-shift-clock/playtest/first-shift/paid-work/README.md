# Paid work after the first sale

These controller replays start on deed 51A7 from the six-unit sale in the guided opening. Both use Clock Edition candidate H (`546c5bca`) and skip the manual draw from the pit. The first paid job earns its $6 and advances one shift. Nine Bells also sells ore and sends surplus to the House, so the balance rises to $45.

| Checkpoint | Shift | Quarters used | House | Pit | Coal |
| --- | ---: | ---: | ---: | ---: | ---: |
| First sale recorded | 1 | 0/4 | $0 | $61 | 12 |
| One paid job | 2 | 0/4 | $45 | $28 | 10 |
| Inez posted and spare hand hired after one job | 2 | 3/4 | $34 | $28 | 10 |
| First transfer runs the bell | 3 | 0/4 | $39 | $28 | 8 |
| Repeat transfer | 3 | 1/4 | $15 | $52 | 8 |
| Two paid jobs | 3 | 0/4 | $57 | $28 | 8 |
| Inez posted and spare hand hired after two jobs | 3 | 3/4 | $46 | $28 | 8 |

From **Mine works**, choose **Run the works**, then **Work a gang +$6**. The job runs as soon as you choose it and stays highlighted. If House cash is still below $11, choose it again. Press **Select** to open the Cabinet from the work screen. Press **Right** from Desk to Staff. Hire Inez through **Search the hiring hall** → **Inez Shaw** → **Review retainer $8** → **Sign**. On the receipt, choose **Choose an appointment** → **Choose a working post** → **Nine Bells** → **Sign**. Press **Select** to return to the Cabinet. On Desk choose **Here Nine Bells**, then **Hands, rigs and coal** → **Hire a hand $3** → **Sign**.

At 3/4, the transfer quote says **Check the till after the bell.** It explains that if ore sells, cash above $28 goes to the House by post. The warning fits alongside the quarter count, **Sign**, and the footer controls. Pressing **B** cancels and returns to the highlighted **Send to pit $24** without changing any sampled House, pit, crew, or elapsed-time readings.

After signing at 3/4, read the pit balance. In this replay, it held $28. **Send to pit $24** stayed highlighted in Mine Works. Press **A** to open the new quote. It shows **Used 0/4** and has no bell warning. **Sign** is already highlighted. Press **A** again and check for a pit till of $52. Choose **Take command**, then press **Start** to pause. The second branch also tested working another job at 3/4. The job advanced the shift and kept 3/4 used.

The LCD captures show the [closing-shift quote](lcd/transfer-at-last-quarter.png), [cancelled transfer](lcd/transfer-cancelled.png), [resulting pit balance and highlighted transfer](lcd/transfer-swept.png), [repeat quote](lcd/transfer-at-new-shift.png), [funded pit](lcd/drill-funding.png) and [paused mine](lcd/paused-at-command.png). The [observations](observed.json) identify the ROM, inputs and frame hashes. To reproduce from the repository root, use PyBoy 2.9.0 with candidate H’s linked `.noi` beside the ROM and a new output directory.

```sh
python3 -B acceptance/undertaking-shift-clock/playtest/first-shift/paid-work/replay.py \
  --rom /path/to/undertaking.gbc \
  --out /path/to/new-directory
```
