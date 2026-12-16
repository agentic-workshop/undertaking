# Two views of the running cartridge

[The Well](undertaking-the-well.gif) loops one complete 64-frame cycle. The second cycle on the cartridge matched the first. All eight combinations of the eye, tear and surrounding glints appear. [The seven founders](undertaking-founders-gallery.gif) uses 96 consecutive frames per painting. Each cut skips the button press and the change of page. All seven sitters have the same Shift 2 clock.

The player captures the 160 × 144 CGB display, including the text and the clock. Each source pixel occupies four by four screen pixels in the previews. Identical neighbouring frames share a GIF delay. The exporter rounds cumulative LCD time to hundredths of a second. It opens both files again and compares the decoded colours, timing and frame runs with the original game. The previews are silent.

[ROM, controller and frame checks](proof.json)

```sh
work=$(mktemp -d)
proof=acceptance/undertaking-shift-clock/art/motion
python3 -B "$proof/export.py" . --out "$work/clips"
cmp "$work/clips/proof.json" "$proof/proof.json"
```
