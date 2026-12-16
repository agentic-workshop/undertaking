# Hiring Hall and interviews

[Controller results](report.json) · [Native screens](lcd/) · [Card bytes](../cards/rom-report.json)

Start from the Shift 2 journal after hiring the spare hand. In **Hiring Hall**, open **Portraits**. The tab has seven pages. Every painting showed more than one animation state. Pressing **A** opened the matching interview and **B** restored the same person, tab and focus. Looking through all seven changed neither time nor cash. The complete journal was unchanged on exit.

| Painting | Interview |
| --- | --- |
| ![Inez Shaw](lcd/sitting-0.png) | ![Inez Shaw interview](lcd/interview-0.png) |
| ![Mlle Voss](lcd/sitting-1.png) | ![Mlle Voss interview](lcd/interview-1.png) |
| ![Herr Kurz](lcd/sitting-2.png) | ![Herr Kurz interview](lcd/interview-2.png) |
| ![Dame Aster](lcd/sitting-3.png) | ![Dame Aster interview](lcd/interview-3.png) |
| ![Abbé Rill](lcd/sitting-4.png) | ![Abbé Rill interview](lcd/interview-4.png) |
| ![Miss Cato](lcd/sitting-5.png) | ![Miss Cato interview](lcd/interview-5.png) |
| ![Lord Fenn](lcd/sitting-6.png) | ![Lord Fenn interview](lcd/interview-6.png) |

The replay checks all 48 interview identities and the House seal. It checks each staff appointment in a separate game and starts again from the signed battery. The 429 comparisons account for the live clock separately from the underlying card. The painting test allows two frames for the LCD to finish a tile change. It requires a recognised animation state after that interval.

Run from the project root with Node and PyBoy 2.9.0. Use a new output directory.

```sh
work=$(mktemp -d)
proof=acceptance/undertaking-shift-clock
python3 -B "$proof/art/gallery/replay.py" --rom "$proof/release/undertaking.gbc" --out "$work/hall"
cmp "$work/hall/report.json" "$proof/art/gallery/report.json"
```
