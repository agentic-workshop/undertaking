# Mine Office and site orders

The native replay at seed `51A7` exercised the cartridge menus by pressing buttons from power-on. The captures below come from the 32,768-byte ROM with SHA-256 `5027324d314d80e3e79dbe4502ec11f07cacc967e8254a2fee483d4831442f48`. A second cold boot reproduced the recorded images. [Input tape and LCD measurements](../integration/native-replay.json) · [Independent verification](../integration/independent-input-verification.json)

| Selection | What the player sees |
| --- | --- |
| Select | [Mine Office](../integration/02a-mine-office.png) offers Economy, Research and Surface. [Accounts](../integration/02-first-sale-accounts.png) shows the first shipment and its operating costs. |
| A on a shaft tip | [Shaft orders](../integration/03a-shaft-orders.png) offers Sink. [Confirmation](../integration/04-sink-confirmation.png) quotes $8. |
| A on a rock face | [Rock face orders](../integration/06a-dig-face-orders.png) offers Tunnel. Once cut, the [dark drift](../integration/08-unlit-rail-denial.png) identifies the missing lamp for a rail order. |
| A on a machine | Compare the [operating drill](../integration/09a-working-drill-orders.png) and [damaged drill](../integration/12a-damaged-drill-orders.png). A damaged drill offers a priced repair. |
| A at maximum depth | The [bottom overlay](../integration/20-bottom-overlay.png) preserves the selected cell above the window. The native replay checks the reticle sprite location against the overlay for every active menu capture. |

Each time below counts LCD frames from a pad press. The first change measures any changed pixel. Completion requires the framebuffer to match the final, settled image. The `performance.pad_taps` array in the input tape contains the measurements for each action.

| Input | Starting frame | First change | Complete |
| --- | ---: | ---: | ---: |
| A at the starter shaft tip | 1,851 | 2 | 4 |
| Select at the same shaft tip | 1,860 | 2 | 4 |
| Select from the field after the starter sale | 1,777 | 2 | 4 |
| A to open site actions at the bottom | 13,254 | 2 | 4 |

Of 134 measured panel taps, 131 changed the image. Their first change occurred within four frames and the complete image within five. Three taps on disabled items retained their displayed reason. The menu froze the shift clock. B cancelled a quoted shaft extension, and Select cancelled a tunnel quote and opened the Mine Office. The terrain, cargo and ledger matched their pre-order state after cancellation. A separate run paused a six-unit load in the lift during a shaft purchase, cancelled once, then confirmed the work and delivered the same ore for $30. [Functional playthrough](../integration/native-review.md) · [Loaded-lift checkpoints](../model-snapshots/README.md)
