# The account book

[Open Accounts.html](Accounts.html) · [Ichor comparison](Accounts.html#ichor) · [Play a saved shift](../../undertaking-pit-books/release/visit/Saved-shifts.html)

The book runs from disk. **City ledger** compares two recorded controller journeys from the same signed $277 purse. Move the slider to see each settlement. The arrows browse separately dated LCD captures. **Mine life** shows the old reserve reading, actual warehouse consumption at Physic Row and a comparison of prepared mines. **Investments** compares 11 policies at three horizons across all deeds or on one of seven named deeds. **Trials** shows experimental rules used only in the C model.

The [underlying accounts](../README.md) explain which decisions were made by hand, which used a scripted controller and which used the native model. The game behind the link is the actual [Pit Books cartridge](../../undertaking-pit-books/release/README.md). Its seven journals are private copies. No login, network or ordinary player save is required.

## Verification

The [desktop ledger](accounts.png), [desktop Ichor view](ichor.png), [390-pixel comparison](ichor-390.png) and [320-pixel ledger](phone-320.png) were captured in Chromium. The [offline test](browser.json) checked every one of the 207 recorded settlement points, 264 investment rows, nine named pit examples and six matched Physic Row positions. All 89 first-journey captures were checked against their recorded RGB hashes. It also tested playback, keyboard scrubbing, gallery arrows, tabs, disclosures and the popup's first playable selection. The [unpacked ZIP](../../undertaking-pit-books/release/checks/portable.json) passed the same checks. Neither run made an external request.

The in-app browser check exposed a header overrun on a 320-pixel screen and currency labels outside the plot. After changing the narrow masthead and reserving space for both sets of tick labels, inspection at 320 × 568 showed the full link and axes. The 1,280 × 800 view displayed the signed 34 ore and four Ichor next to the matching cartridge panel. The automated checks cover twelve sizes including landscape.

### Comparison with the 1,536 × 1,024 concept

| Element | Observation in the browser |
| --- | --- |
| Heading and copy | The question, two-sentence answer, deed, edition, saved-shift link and four tabs match the proposed first view. |
| Type | The italic title, large serif headline and numeric totals keep the hierarchy. Local fonts change the widths of the subtitle and tabs slightly. |
| Palette | The ink background, ivory text, brass button, copper rules, mint rents and orange pit line follow the reference. |
| Layout | The map and caption occupy the left column. The ledger, scrubber and three totals occupy the larger right column. The taller native map moves the footer slightly lower. |
| Game image | The map is a recorded 160 × 144 LCD at shift 145. It replaces the concept's illustrative city and invented legend. Its date remains visible beside the closing figures from shift 151. |
| Chart and controls | The two-choice comparison, play control, slider, totals and disclosures are interactive. Step changes show real settlements, including periods with no pit income. |

## Reproduce

The packer uses the standard library. The browser check also needs Pillow, Playwright and Chromium. Use the [qualification environment](../../undertaking-pit-books/release/checks/README.md). The optional output path receives screenshots.

```sh
book=acceptance/undertaking-balance/book
scratch=$(mktemp -d)
python3 -B "$book/pack.py" --check
python3 -B "$book/check.py" --out "$scratch/captures"
python3 -m zipfile -e acceptance/undertaking-pit-books/release/6de07564/Undertaking-Pit-Books-6de07564.zip "$scratch/kit"
python3 -B "$book/check.py" --kit "$scratch/kit"
```

To regenerate the page after editing [sheet.html](sheet.html), omit `--check`. The packer derives the data and LCDs from the recorded evidence. Edit the template and inputs before rebuilding the page.
