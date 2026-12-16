# Undertaking offline player

Open the packed HTML in a browser. Choose **Guide & journal** with the book icon or use Tab to reach it and Enter to open it. In the game, **Z** presses A, **X** presses B, **Shift** presses Select, and **Enter** presses Start. The on-screen pad has the same controls. When a button has focus, Enter activates it. Use Tab to reach the on-screen Start button from the guide. The native cartridge uses the Game Boy buttons directly.

| Control | Result |
| --- | --- |
| Select | Open Core after the lift repair. Use Left and Right to move between Go, Staff, Work, Trade, and Guide. |
| Up or Down, then A | Highlight a row and open it. In a reading, follow a marked term to see its definition. |
| Tap B | Return one step or cancel the open order. |
| Hold B for half a second | Close the menus and return to the last mine or live map. |
| A and B together | Change the mine lens or map view. |
| Start | Open the Journal in town or in the books. Pause from the live mine view. |

| Core Go | Core Work | Menu layout | Save receipt |
| --- | --- | --- | --- |
| ![Core Go with the House, Holdings, City and Region rows](core-go.png) | ![Core Work with paid jobs and patents](core-work.png) | ![Menu layout with Half selected](layout-half.png) | ![Signed and sealed journal receipt](signed.png) |

From **Core → Guide → Menu layout**, choose **Half** for large scenes, **Quarter** for a strip of art, or **Full** for lists and figures. Use **Journal → Save to cartridge** to keep the selection and your progress. In the offline player, the journal light turns green after a save. Use **Guide & journal → Export .sav** to keep a portable copy.

To bring in an earlier 8 KiB *Undertaking* journal, choose **Import .sav → Open copy & restart**. Choose **Enter → Resume the House** on the cartridge screens. Save in the Journal when ready to keep the copy. The earlier browser edition keeps its own save.

## Reproduce the browser check

Use Python with Playwright, Chromium and Pillow. Supply the packed HTML, matching ROM, and generated `face.h` beside the ROM or via `--face`. Use `--chromium` for an alternate installed headless Chromium executable.

```sh
python3 -B acceptance/undertaking-navigation/player/smoke.py \
  --html /path/to/Undertaking.html \
  --rom /path/to/undertaking.gbc \
  --face /path/to/face.h \
  --out /path/to/player-results
```

The check compares every embedded ROM byte with the input ROM and opens the file with Chromium offline. A second throwaway context serves only those same HTML bytes on loopback and aborts other page requests. It tests keyboard access to the guide and Start button, cancellation of a v7 import, browser storage isolation, resume in Saint Orra, the Go, Staff and Work tabs, the held B return, and recovery of a saved layout after a reload and an unsaved layout change. The signed cartridge slot and downloaded file are checked byte for byte. The report records the input hashes, LCD text positions and capture hashes, and browser errors. The captures come from the player canvas.
