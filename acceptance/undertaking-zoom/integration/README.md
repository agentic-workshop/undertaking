# Undertaking Zoom integration

The 128 KiB CGB cartridge reproduced from an empty build with ROM digest `18b33391c2844767f9f2797799ba3c5711c41ed2264173a4fbb9829c2f7debc1` and matching symbol digest `79159f25d8f34a9d557e6cf589cb4b3ae92063d82d36177c550bd63084a42e8a`. The source archive and file hashes are recorded with the compiled cartridge. [Rebuild identity](rom-identity.json) · [Source and hashes](../source.json)

All 28 instrumented host programs and 11 rejection checks passed. Coverage reached 5,379 of 5,477 executable lines and 3,560 of 3,954 branch outcomes. The model checked 193,356 runtime transitions with zero undefined transitions. [Coverage](../coverage/summary.txt) · [Model replay](../model/summary.json)

The same ROM passed 28 overview regression checks, native pad navigation, loaded timing and hardware stress, same-site fallback, and three paid mine replays at matched ticks. The full test run used `make -C mine -j4 qualify`. [Native suite](zoom-suite.json) · [Full log](qualify.log)

This receipt identifies the integration candidate for independent visual and resource review. [ONO-045 review inputs](ONO-045.json)
