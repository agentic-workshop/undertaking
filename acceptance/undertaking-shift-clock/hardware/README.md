# Player 01 · portrait release

JC requested a flash of the finished portrait release before work resumed on the shift dial. The ModRetro vendor tool reported a successful write of the [2 MiB cartridge](../../undertaking-first-shift/release/undertaking.gbc) to the only detected connection, Chromatic Player 01, on 15 December 2026 at 12:14 UTC.

The qualified file, cartridge inspection and vendor result agree on SHA-256 `185fe5a6e5d8b46abebe6531c28ca1576f622571bb50dc704f366276cb71ca07`. The [vendor receipt](player-01.json) records one write, no automatic retry, no diagnostics and exit and close status zero. The SHA-256 is the vendor’s identification of the submitted ROM. There was no independent cartridge readback or observation of a physical boot or gameplay.

This operation did not request a save backup or a separate erase. Save retention was not measured. It predates the subsequent changes to the original portraits, the Well, the clock and the books. The subsequent Clock Edition has its own [emulator results](../playtest/README.md).
