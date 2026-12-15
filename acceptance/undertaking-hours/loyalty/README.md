# ONO-209 service record

Edition under test is the native House of Hours expansion with `MINE_HOURS` enabled.

## Results

The same mine post started at loyalty 60 and corruption 20. A remote shift with $6 in receipts ended at 61 and 21. Under direct command it ended at 61 and 19. Holding a House office alongside that post still settled the officer's conduct once. A breakdown dropped loyalty from 36 to 33 and increased corruption from 34 to 36, crossing both authority thresholds.

Crisis Command gave the same officer five authority instead of four and kept that authority after a transfer to a second mine. A repeat purchase changed neither the account nor the officer. Double Entry, Discipline II and equipped Open Books each reduced exposure in the same breakdown fixture. Swapping Open Books for Shared Table increased service loyalty by two and restored the higher corruption exposure. With Discipline III, a shift off duty reduced corruption by one. Crew Stewardship increased loyalty by one on top of normal service at the second mine.

An audit took corruption from 75 to 51 and loyalty from 30 to 24. A commendation restored 20 loyalty and changed no corruption. Actual promotion raised loyalty from 74 to 82 and advanced rank. High pressure and good service saturated both meters at their bounds over repeated shifts. Closed, unaffordable, invalid and repeated lesson orders left the full model unchanged. An unreported loss preserved the recorded estimate while blocking payment and removing live authority.

The host check exercised the production career, skill, patent, payment and training code, with a fixed deed fixture that rejects unexpected candidate rolls. It built 19 training, review and receipt cards. The longest rendered row was 127 pixels. Composing previews left the model unchanged.

## Reproduce the host check

Run from the workspace root. The existing campaign Trial build supplies the generated `face.h` metrics.

```sh
loyalty_check=$(mktemp -d /private/tmp/hours-loyalty.XXXXXXXX)
cc -std=c99 -Wall -Wextra -Werror -pedantic -fpack-struct=1 \
  -ffunction-sections -fdata-sections -Wl,-dead_strip \
  -DMINE_HOURS -DMINE_TRIAL -DMINE_HOUSE -DMINE_CAMPAIGN \
  -Imine/src -Imine/campaign -Imine/house -Imine/build/campaign-trial \
  -o "$loyalty_check/check" acceptance/undertaking-hours/loyalty/check.c \
  mine/campaign/hours/{loyalty,training,leaders,careers,talents,research}.c \
  mine/campaign/survey.c
"$loyalty_check/check"
```

Both modules also compiled independently with GBDK. The loyalty module occupied 1,786 bytes of banked ROM. The training module occupied 3,381 bytes. Both reported empty data and initialized sections. The model tests cover live transfers and orders. Save and restore, shared clock dispatch, controller navigation, browser playback and physical cartridge checks belong to the integrated edition.
