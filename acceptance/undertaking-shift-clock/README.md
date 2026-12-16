# Undertaking · Clock Edition

[Download the offline kit](release/Undertaking-Clock-Edition-546c5bca.zip?raw=1) · [GBC ROM](release/undertaking.gbc?raw=1) · [Release checks](release/verification.json) · [Reproduce the build](REPRODUCE.md)

Extract the ZIP. Open **START-HERE.html**. Choose **Open the illustrated guide** and start on page 4. To follow the same campaign, choose **Start your House**, click the game and press **Z** on **Enter**. On **A New Deed**, press **Shift** for `51A7`. If Tutorial is off, press **X**. Press **Z** to sign.

## What to try

| Where | What to look for |
| --- | --- |
| Pit Station | Close the book and wait for Inez. Follow the moving envelope. When the truck sells its first load, read the new **First Load** page under **Mine Status**. |
| First four orders | Draw surplus, hire Inez, post her to Nine Bells and hire one hand. The [brass dial](dial/README.md) fills clockwise and clears when Shift 2 starts. Reading a quote leaves the time unchanged. |
| Hiring Hall | Choose **Portraits**. Use **Up** and **Down** to look through the [seven paintings](art/motion/undertaking-founders-gallery.gif). **A** opens an interview. **B** returns to the same person. |
| The Well or Ash Chapel | Watch [the original porcelain mask](art/motion/undertaking-the-well.gif). The dark sockets, jade tears and tiny glints move independently. [Portrait comparisons](art/README.md) |
| Mine works | At 3/4, review **Send to pit $24**. A sale can return cash above $28 to the House. [Check the till](playtest/first-shift/paid-work/README.md) before building. |
| Red Abbey | In **Forecast**, compare the chance of a quiet check with a steward, a fresh patrol, or a vacant post. Cancel the quote to keep the current cover. |
| Town and the Council | The [selected action](controls/README.md) indicates a review, an immediate choice or a signature. See the price of a vote, time spent and the cash that remains after the bell. [Worked examples](accounts/README.md) |

## Evidence

* [Review decisions](design/README.md) connect the two original book reviews to the changes in the cartridge and the six subsequent Guide readings.
* [Guide and Atlas](books/README.md) include a source archive, picture checks and page counts. The Atlas contains answers to investigations and endings.
* [Playtest](playtest/README.md) covers the main walkthrough, other options, 100 played histories, the live mine, two emulators and save interchange. [Release](release/README.md) identifies the exact files and their checksums.

**Build identity.** `undertaking-clock@r1` covers ONO-246 through ONO-250. The locally qualified Clock Edition ROM starts with SHA-256 `546c5bca`. The earlier [Player 01 write](hardware/README.md) was ONO-251, `undertaking-portrait-player01@r1`. That operation used First Shift `185fe5a6`. It does not establish physical play or save retention for either edition.
