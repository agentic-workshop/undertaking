# Visual scanout in a running CGB mine

Recorded 2026-12-11 from local PyBoy and Binjgb runs. The game and its release decisions live in Notespike. The ROM for this observation was `18b33391c2844767f9f2797799ba3c5711c41ed2264173a4fbb9829c2f7debc1`.

- At one station, the queue of 8 × 8 object entries already described the next pose while the LCD still showed the older one. The following image matched all 70 recorded ooze pixels. Pairing the visible frame with the preceding object's geometry, patterns and palette allowed an exact comparison. [Object memory and LCD replay](../../acceptance/undertaking-zoom-qa/sprites/README.md)
- Both emulators showed 18 consecutive uniform field frames during one western Down tap. The bottom 16 rows remained readable and the simulation tick held. A test for any changed pixel could therefore pass while the player had lost sight of the mine. [Frame timings and reproduction](../../acceptance/undertaking-zoom-qa/README.md)
- Reconstructing the background with all objects omitted exposed an entire drill under its animated body. Comparison of both layers against all 576 pixels of the same authored site distinguished a background mapping error from an object error. [Layer reconstruction](../../acceptance/undertaking-zoom-qa/layers/starter-drill-layers.png)
