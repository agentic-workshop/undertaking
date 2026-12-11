# ONO-049 cartridge refresh QA

The flashed build blanks the mine during an ordinary one-cell surface pan in 3×, even with the simulation tick held constant. From site (4,6), pressing Down immediately selects (4,7) in the game state. The displayed field then becomes entirely dark brown for 18 consecutive LCD frames, around 301 ms. The destination and all four reticle corners appear on frame 22, around 368 ms after the press. The HUD stays visible. A linked-instruction diagnostic on a repeat confirmed that the retained skyline exceeded the 24-cell atomic update queue, selecting the hidden rebuild path. Every field hash matched the uninstrumented run. [Native frames](detail-west-surface-down.png) · [Per-frame trace](light-frames.json.gz)

## Scale changes and Return to Surface

The archived Player 01 image ran directly in PyBoy 2.7.0 with matching linker symbols. Timing starts with a sampled A press in the already-focused Mine Office. The field mask fills all 160 × 128 field pixels with RGB (56, 32, 24). The 16-pixel HUD stays at the bottom, and the LCD remains enabled. Dark-frame counts use the actual pixels because the map register can lead the LCD by one frame.

| Action | Uniform dark field | Correct terrain and reticle | Later sprite detail in the same displayed scene tick |
| --- | --- | --- | --- |
| Surface zoom to 3× | 20 frames, F3–22 | F23 | F28 and F33 |
| Surface zoom to 1× | 11 frames, F3–13 | F14 |  |
| Depth 54 zoom to 3× | 15 frames, F3–17 | F18 | No additional ink measured in this quiet fixture |
| Depth 54 zoom to 1× | 10 frames, F3–12 | F13 |  |
| Paid mine zoom to 3× | 17 frames, F3–19 | F20 | F24 |
| Paid mine zoom to 1× | 11 frames, F3–13 | F14 |  |
| Return to Surface from depth 33 in 3× | 18 frames, F3–20 | F21 | F26 and F31 |

The first complete surface terrain and reticle arrive around 385 ms after zoom confirmation. More visible sprite ink arrives around 469 ms and 553 ms. The two expansions add 239 and 52 verified LCD pixels in the same simulation tick. The next scene tick can start the expansion again. The paid deep scene adds 67 verified LCD sprite pixels at F24. There is no fixed delay after which the animated field stops changing. [Surface zoom frames](surface-zoom-in.png) · [Paid zoom frames](paid-zoom-in.png) · [Return to Surface frames](detail-return-to-surface.png)

## Continuous movement

A single 3× adjacent move which stays inside the camera displays the reticle in 3 frames. A held direction then uses the programmed initial repeat delay. The result below measures the intervals between subsequent visible cell changes across the legal portion of each hold.

| Held pad | Initial gap between visible moves | Subsequent intervals | Uniform dark field |
| --- | --- | --- | --- |
| 1× starter surface Right | 14 frames | 5 frames | 0 |
| 3× starter surface Right | 15 frames | 7–10 frames | 0 |
| 3× starter site Down | 15 frames | 5–14 frames | 0 |
| 3× west surface Right+Down | 15 frames | 10–24 frames | 18 consecutive frames during the third move |
| 3× paid deep Right | 18 frames | 8–12 frames | 0 |
| 3× paid deep Right+Down | 18 frames | 9–13 frames | 0 |

The west surface Right+Down hold shows the second reticle destination at F18 and the third at F42. The single Down tap isolates the same camera movement from (48,40) to (48,64) without the horizontal input or a simulation tick. Eight alternating 4-frame Right/Left holds all produce visible destinations, with no dark field. The test also includes one-frame alternation as a separate input stress case. [Held diagonal frames](detail-diagonal-held.png) · [Reversal frames](detail-fast-reversals.png) · [Paid diagonal frames](detail-paid-diagonal-held.png)

Elapsed LCD time and the mine clock differ. Unattended tick intervals measured 15–16 frames in light 1×, 16–18 in light surface 3×, 17 in paid 1×, and 18–19 in paid 3×. Continuous camera motion can extend tick intervals further. The quiet underground fixture also displays identical field pixels for 141 sampled frames while the mine clock advances. The same-pixel run alone cannot indicate a rendering stall. The repeat timer counts game-loop polls, so a nominal five-poll repeat can take longer during streaming. [Game loop](../../../mine/src/game.c#L120) · [Light measurements](light-summary.json) · [Paid measurements](loaded-summary.json)

## Menus under load

The paid fixture reached 24 installed machines, three live threats, a returning loaded lift, loaded carts and powered deep defence through pad play. The detail checkpoint coframed the lift, a loaded cart, defence and one threat anchor. The Site Actions border first draws on F3 and its text and focus match the LCD by F10, both at the surface and in the paid mine. The loaded Mine Office is readable at F8. B restores the field and reticle in 3 frames for both menus. A B press issued 3 frames into the Site Actions reveal cancels it, with restoration at F6 of the combined sequence. No measured menu trial blanks the field. [Loaded Site Actions opening](paid-detail-context-open.png) · [Loaded Site Actions closing](paid-detail-context-close.png)

## Fix priorities

Keep a valid field visible during a one-cell pan. Use the west-side Down tap and held diagonal as regression cases for any change to skyline composition or camera streaming. Preserve camera, reticle, HUD and overlap publication together. For true full rebuilds such as scale changes, measure time to target terrain and time to the visible sprite refinements separately. Reduce the cadence variation under held movement by keeping input polling and repeat timing independent of streaming work. Track the compact-to-expanded sprite changes in the LCD because a settled camera can precede the visible detail by 10 frames. [Skyline preflight and rebuild selection](../../../mine/src/zoom_render.c#L435) · [Atomic queue capacity](../../../mine/src/hal.h#L47) · [Incremental object expansion](../../../mine/src/render.c#L1194)

## Reproduce

From the project root, use the repository's installed Chromatic PyBoy interpreter.

```sh
replay_python="$HOME/Library/Application Support/modretro-chromatic/toolchain/.local/pyboy-venv/bin/python"
"$replay_python" acceptance/undertaking-zoom-qa/refresh/probe.py \
  --out /private/tmp/ono-049-refresh-replay
```

The probe verifies the 131,072-byte ROM against SHA-256 `18b33391c2844767f9f2797799ba3c5711c41ed2264173a4fbb9829c2f7debc1` and the adjacent symbols against `79159f25d8f34a9d557e6cf589cb4b3ae92063d82d36177c550bd63084a42e8a`. It uses fresh ROM boots, the public pad API and one framebuffer per LCD frame at approximately 59.73 Hz. The keypad sample, logical site, requested camera, displayed raster coordinates, sprite pixels and tick are observed separately. Selected branches use an in-memory checkpoint reached entirely through pad play. Game memory observations are read-only, and PyBoy stops without saving SRAM. The diagnostic repeat uses one linked PyBoy instruction hook and retains the uninstrumented pixel measurements as the primary evidence. Physical LCD and controller latency remain unmeasured. [Probe](probe.py) · [Flashing receipt](../../undertaking-zoom/hardware/player-01-flash.json)

Two independent runs produced identical traces, summaries and images across 29 trials and 2,107 sampled frames. The compressed traces retain the held sets within each trial, timing, LCD-region hashes, verified menu rows and the paid fixture coordinates. The HUD stayed at row 128 with no LCD-off frame or zoom fallback reason in any measured trial. [Light trace](light-frames.json.gz) · [Paid trace](loaded-frames.json.gz)
