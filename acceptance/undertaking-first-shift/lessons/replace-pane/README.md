# Replace the Glass after Eberl’s audience

Stay in **One more vote** after Eberl’s audience. The House has won office at **Shift 49 +3/4** with **$89**, **28 shifts left**, and **Glass Need 1 Held 0** on the Warden tab. Buy or make the replacement in Saint Orra. [Missing provision](lcd/buy-glass-needed.png)

## Buy a pane

1. On the Warden page, press **B** to return to the Lord Provost receipt. Press **Down, A** on **Return**. At **F7 Exchange** press **A** again to enter. [Town pin](lcd/buy-return-to-exchange.png)
2. Press **Down three times**, then **A** on **Glass**. Press **A** on **First to buy**. Check **Quantity 1** and **House pays $21**, then press **A** to sign the lot. The receipt shows $68 at signature. The bell adds $9 in rent, so the House has **$77** at **Shift 50, T27**. [Lot quote](lcd/buy-buy-one-glass-quote.png) · [Receipt](lcd/buy-glass-bought.png)
3. Press **B** to close the receipt. Press **Select → Deed → The three paths**. On this route, from Select press **Right four times**, **Down six times**, then **A**. Confirm **Held 1** against Glass, Coil and Seal. [Packed provisions](lcd/buy-glass-coil-seal-held.png)
4. From the first Warden page, press **Down six times**, then **A** on **Mount Orra 1 shift**. Choose **Set out**. At **Shift 51, T26**, press **Start → Save to cartridge**. The summit save keeps all three goods. [Road quote](lcd/buy-road-quote.png) · [Signed summit](lcd/buy-signed-summit.png)

## Make a pane in the same lesson

From the Warden page, open **Select → Deed → City Council → Compare ward support → Glassworks: Manage support → Refine → Make one → Sign**. The House already has Cinder and Salt. One batch uses **1 Cinder and 1 Salt**, takes **two quarters**, and has a **$0 fee** at your leased Glassworks. The owner premium pays $1. The bell adds $9 in rent, leaving **$99** at **Shift 50 +1/4, T27**. Tremors rise from 94 to 95. Return to **The three paths** and follow the same road to **Shift 51 +1/4, T26**. [Workshop quote](lcd/make-workshop-glass-quote.png) · [Batch receipt](lcd/make-workshop-glass-receipt.png)

## Replay evidence

Both routes were verified from the distributed **One more vote** starter with PyBoy 2.9.0 and release **185fe5a6**. At the summit, **Seal the mountain → Give 1 Glass → Give 1 Coil → Give 1 Seal** reached **THE WARDEN** at Shift 53, T24, Resolve 5. In-game restore returned to the signed summit with all three goods.

From the checkout, run `python3 -B acceptance/undertaking-first-shift/lessons/replace-pane/replay.py`. Select **`--route buy`** or **`--route make`** to verify one. Use **`--rom`** and **`--journal`** to locate other copies of the release ROM and starter. Verification runs in memory. [Pad schedules and image hashes](controller.json) · [Observed quotes and results](observations.json)
