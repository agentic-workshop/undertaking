from first_shift import *


def trade_receipts(b, p):
    t = mast(b, p)
    limit = tipline(b, p)
    gutter = 24
    col = (U - gutter) / 2
    columns = (L, L + col + gutter)
    labels = (
        ('At the Exchange', '$32 + $28', '$60', 1, 'Shift 20, 1/4 elapsed'),
        ('On the Express', '$32 + $35 + $1', '$68', 4, 'Shift 21, 0/4 elapsed'),
    )
    bottom = t
    for x, shot, (label, *_rest) in zip(columns, p['pictures'], labels):
        b.cap(label, x, t + 13, 10.6, b.acc, maxw=col, sp=1.42)
        bottom = max(bottom, figure(b, shot, x, t + 26, col, 230))

    ledger = bottom + 19
    b.line(M, t + 3, M, ledger + 132, FAINT, .65)
    for x, (_, cash, purse, used, clock) in zip(columns, labels):
        b.rect(x, ledger, col, 132, mix(PAPER, b.acc, .072))
        b.line(x, ledger, x + col, ledger, b.acc, .7)
        b.cap('House purse', x + 13, ledger + 21, 9.4, b.acc, sp=1.3)
        b.text(cash, x + 13, ledger + 51, 'Ser', 21.5, TYPE, maxw=col - 28)
        b.text(purse, x + col - 12, ledger + 51, 'Black', 25, b.acc, 'r')
        b.line(x + 13, ledger + 64, x + col - 13, ledger + 64, FAINT, .55)
        b.cap('Time charged', x + 13, ledger + 78, 9.4, b.acc, sp=1.3)
        for quarter in range(4):
            b.rect(x + 13 + quarter * 25, ledger + 87, 18, 11,
                   b.acc if quarter < used else PAPER, b.acc, .65)
        b.text(clock, x + 13, ledger + 116, 'Sans', 13.1, TYPE, maxw=col - 26)

    bodyfit(b, p['body'], L, ledger + 151, U, limit, goal=16, minimum=14.2, method='top')
    foot(b)


types['trade-receipts'] = trade_receipts


def trade_forecast(b, p):
    t = mast(b, p)
    limit = tipline(b, p)
    col = (U - 24) / 2
    frame_width = 230
    scale = frame_width / 160
    for index, (shot, fields) in enumerate(zip(p['pictures'], p['forecasts'])):
        label, bid, shelf = fields
        x = L + index * (col + 24)
        picture_x = x + (col - frame_width) / 2
        picture_y = t + 24
        b.cap(label, x, t + 12, 10.6, b.acc, sp=1.2)
        bottom = figure(b, shot, x, picture_y, col, frame_width)
        # Mark the shelf count and current bid in the same LCD rows in both captures.
        b.rect(picture_x + 2 * scale, picture_y + 31.5 * scale,
               112 * scale, 16 * scale, None, MINT, 1.5)
        b.rect(x, bottom + 11, col, 36, mix(PAPER, b.acc, .10))
        b.text(f'Bid now  {bid}', x + 13, bottom + 34, 'Demi', 16, TYPE)
        b.text(f'Shelf  {shelf}', x + col - 13, bottom + 34, 'Demi', 16, TYPE, 'r')
    bodyfit(b, p['body'], L, bottom + 60, U, limit, goal=16.1, minimum=14.2)
    foot(b)


types['trade-forecast'] = trade_forecast


def trade_recipes(b, p):
    t = mast(b, p)
    limit = tipline(b, p)
    frame_width = 254
    gap = 28
    bottom = figure(b, p['pictures'][0], L, t + 4, frame_width)
    bodyfit(b, p['body'], L + frame_width + gap, t + 4, U - frame_width - gap,
            bottom, goal=16, minimum=14.2, method='top')

    top = bottom + 22
    cols = (L + 12, L + 181, L + 326, L + 465)
    b.rect(L, top, U, 30, mix(PAPER, b.acc, .13))
    for x, label in zip(cols, ('Ingredients', 'Makes', 'Workshop', 'Licence')):
        b.cap(label, x, top + 19, 9.5, b.acc, sp=1.1)
    for index, row in enumerate(p['recipes']):
        y = top + 30 + index * 33
        b.rect(L, y, U, 33, mix(PAPER, b.acc, .055) if index % 2 else PAPER)
        b.line(L, y, R, y, FAINT, .6)
        b.line(L + 153, y + 16.5, L + 168, y + 16.5, b.acc, .85)
        b.poly([(L + 164, y + 13), (L + 168, y + 16.5), (L + 164, y + 20)],
               None, b.acc, .85, False)
        for x, value in zip(cols, row):
            b.text(value, x, y + 21, 'Sans', 13.1, TYPE)
    bottom = top + 30 + 33 * len(p['recipes'])
    b.line(L, bottom, R, bottom, FAINT, .6)
    if bottom + 12 > limit:
        b.fail('recipe table', bottom, limit)
    foot(b)


types['trade-recipes'] = trade_recipes


def trade():
    ch('glass', 'Glass for White Stair',
       'Compare an Exchange sale, an Express shipment and a Glassworks batch.', 'The Exchange')
    story('glass', 'Glass for White Stair',
          'The Signal Office at White Stair needs two panes of Glass.',
          '@rail',
          [
              'For your campaign, go to page {glass-rail}. To practise, open Glass for White Stair in LESSONS.html. Click Play lesson. Choose Enter. Choose Resume the House.',
              'Use Z for A, X for B and Shift for Select. Check for F7 Exchange, shift 20 and $32.',
              'Run 1 uses pages {glass-local} and {glass-bids} to {glass-stamp}. Run 2 uses pages {glass-train} to {glass-stamp}.',
          ],
          [('glass-rail', 'Trade in your campaign'),
           ('glass-local', 'Run 1. Sell locally, then check the bid and seal'),
           ('glass-train', 'Run 2. Reset, ship by Express and repeat the checks'),
           ('glass-batch', 'Make one pane at Glassworks')])

    pair('glass-local', 'Sell two panes locally',
         'Use one quarter of shift 20 to sell two panes for $28.',
         ('cash/exchange-pin', 'At F7 Exchange, the screen shows A Enter.'),
         ('cash/local-quote', 'Quantity 2 of 3. The House earns $28. The sale takes one quarter.'),
         [
             '1|If you see *A Enter* at *F7 Exchange*, press *A*. If the list of wares is open, start at *Cinder*.',
             '2|From *Cinder*, press *Down* three times to highlight *Glass*. Press *A*. Choose *First to sell $14*.',
             '3|Press *Right* once to set *Quantity* to *2 of 3*. Check *House earns $28* and *Time 1/4*. Press *A* to sign the lot.',
             '4|Check for *SOLD Glass*. Your House has *$60* and one pane of Glass. In shift *20*, the clock shows *1/4 elapsed*.',
         ],
         ('Before you reset',
          'Leave SOLD Glass open. Use pages {glass-bids} and {glass-stamp} to record the local bid and seal status. Then return to the Express route on page {glass-train}.', 'glass-bids'),
         width=221, next=('glass-bids', 'Check the bid before you reset'))

    side('glass-train', 'Ship two panes by Express',
         'Send two panes to White Stair for $35 after the booking fee.',
         ('train/eberl', 'The offer closes in four shifts. Express +$35 opens the current shipment quote.'),
         ('train/freight-quote', 'The quote shows the $3 fee, the standing gain and the bonus to freight demand.'),
         [
             '1|If you start fresh, go to step 2. After the local checks, click *Reset lesson*. Click the game. Choose *Enter*. Choose *Resume the House*. Check *F7 Exchange*, shift *20* and *$32*.',
             '2|Press *Select* to open the Cabinet. Use *Left* or *Right* to reach *Works*. Press *Down* to *Rail and roads*. Choose *Consignment Office*. In this lesson, choose *Eberl*.',
             '3|Choose *Express +$35*. Check *To White Stair*, *Load 2 Glass* and *Time 1 shift*. The buyer pays *$38*. The booking fee is *$3*. Check *Paid to House +$35*.',
             '!Before you sign|The family seal lets you sign one order in each six-shift period. A crafted *Seal* is a workshop product. Express spends the stamp and blocks *Sixth Bell waybill* and *Commission Glass*. The stamp renews at shift 24.',
             '4|Choose *Sign*. Check for *LOADED BY EXPRESS*. You stay in Saint Orra.',
         ],
         ('Read the clock on the quote',
          'Closes this shift means signing ends the shift. Press B to cancel. Compare routes on page {glass-ledgers}. If Express shows Rail and a price, see page {glass-rail}.', 'glass-ledgers'),
         width=225, reverse=True)

    leaf('glass-ledgers', 'Compare cash and time',
         'Use the receipts to check how much each route earned and how much time it used.',
         [
             'Both routes leave one pane. Express takes three extra quarters. Freight earns *$35*, or *$7* more than the local sale. The rail line adds *$1* in passenger fares at the bell. The purse reaches *$68*.',
             'Check the price of your last pane on page {glass-bids}. Check standing and the family seal on page {glass-stamp}.',
         ],
         [('cash/local-receipt', 'The local sale adds $28 to the House purse.'),
          ('train/freight-receipt', 'Buyer payment $38. Fee $3. The House earns $35 from freight.')],
         ('Check the clock',
          'Press B to close the receipt. Press Select to check the shift and quarters in Desk. Press B to return to the counter or the offer.', 'glass-bids'),
         kind='trade-receipts')

    leaf('glass-bids', 'Check the bid for your last pane',
         'Use the forecast to see what the Exchange would pay for one more pane.',
         [
             'After a local sale, press *B* if the receipt is open. At the Glass counter, choose *Prices and forecast*.',
             'After Express, press *B* if the receipt is open. At Eberl’s offer, choose *Market for Glass*. Choose *Prices and forecast*.',
             '*Bid now* is what you receive for selling the next pane. *Ask now* is what you pay to buy one. *Next* estimates next shift’s price.',
             'Record *Bid now*. The local sale adds two panes to the shelf. Express leaves fewer panes and adds *$2* to demand in shift 21. Both help raise the bid.',
         ],
         [('cash/local-forecast', ''), ('train/freight-forecast', '')],
         ('Freight demand',
          'In this lesson, demand adds $2 in shift 21 and $1 in shift 22. The bonus ends in shift 23. A new trade can change the forecast.'),
         kind='trade-forecast',
         forecasts=(('After the local sale, shift 20', '$13', '4'), ('After Express, shift 21', '$16', '2')))

    pair('glass-stamp', 'Check Eberl’s family seal',
         'Check the waybill and commission after each sale. Signed and Stamp used both mean Eberl’s stamp is spent.',
         ('cash/commission-quote', 'The Club offers $13 and one leverage for one pane. Delivery uses Eberl’s family seal.'),
         ('train/commission-stamped', 'After Express, Stamp used means you must wait until Shift 24 for another order.'),
         [
             '1|From the forecast, follow step 2 on page {glass-train}. Choose *Sixth Bell waybill*. *Invoice +$33* means the order is available. Choose it to preview. Choose *Leave unsigned* to keep your pane. After Express, look for *Signed. Wait for the bell.*',
             '2|Press *Select*. Open *Trade*. Scroll to *Exchange and College*. Choose *Trade at the Exchange*. Choose *Commission Glass*.',
             '3|After a local sale, choose *Review delivery*. The Club pays $13 and one *leverage*, a favour you can spend for ward support. Press *B* to close the quote. After Express, look for *Stamp used. Wait for a new book.*',
             'After Express, press *Select*. Open *Deed*. Choose *Reputation & patrons*. Choose *Eberl*. Check standing *51* and status *Open*. Press *Right* for *Record*. Check for *Freight delivered*.',
         ],
         ('Rejoin the lesson',
          'Record the seal status. After the local sale, go to page {glass-train} and reset the lesson. After Express, go to page {glass-batch}.', 'glass-train'),
         width=219)

    side('glass-batch', 'Make a pane at Glassworks',
         'Start a fresh run of Glass for White Stair. To make Glass in your own campaign, use the recipe map on page {glass-recipes}.',
         ('make/salt-quote', 'One Salt costs $10. You already hold nine Cinder.'),
         ('make/batch-made', 'Made 1 Glass confirms the batch. Held 4 shows how many panes you have.'),
         [
             '1|To repeat this lesson from three panes, click *Reset lesson*. Click the game. Choose *Enter*. Choose *Resume the House*. At *F7 Exchange*, press *A* to enter.',
             '2|Choose *Salt*. Choose *First to buy $10*. Keep *Quantity* at *1*. Press *A* to buy it. Check for *BOUGHT Salt*. On a fresh run, you have *$22* left.',
             '3|Press *B* twice to return to *The Exchange*. Choose *Glass*. Choose *Refine in Glassworks*. Choose *Make one $4*.',
             '4|Check the quote for *1 Cinder*, *1 Salt*, *$4* and *Time 2/4*. Choose *Sign*. Check for *Made 1 Glass*. On a fresh run, look for *Held 4* and *House $18*.',
             '5|The purchase takes one quarter. The batch takes two. The clock shows shift *20* and *3/4 elapsed*.',
         ],
         ('Optional second run after a local sale',
          'Reset. Sell two panes on page {glass-local}. At SOLD Glass, press B twice. Buy one Salt as in step 2. Check for $50. Make one Glass as in steps 3 and 4. At Shift 21, check Held 2 and House $47. The bell adds $1 in fares.', 'glass-local'),
         width=218)

    leaf('glass-recipes', 'Find a recipe before you buy',
        'Use the recipe map to find the ingredients and open the workshop.',
        [
            '1|Press *Select*. Go to *Trade*. Press *Down* until you see *Exchange and College*. Choose *Recipes & workshops*.',
            '2|The map opens on *Glass*. From *Glass*, press *Down* for *Tonic*. From *Glass*, press *Right* for *Coil*. Press *Right* again for *Seal*.',
            '3|In Saint Orra, press *A* on the product to open its workshop.',
        ],
        [('make/glass-recipe', 'The four white corners mark Glass. Its panel shows the ingredients and the $4 guest fee.')],
        ('Plan a Seal from scratch',
         'Start with two Cinder, two Salt and one Ichor. Make Glass, Tonic and Coil before you make Seal. If you pay $4 for each guest batch, budget $16 plus the cost of ingredients and licences.'),
        kind='trade-recipes',
        recipes=[
            ('1 Cinder + 1 Salt', '1 Glass', 'Glassworks', 'None'),
            ('1 Salt + 1 Ichor', '1 Tonic', 'Physic Row', 'None'),
            ('1 Glass + 1 Cinder', '1 Coil', 'Engine Hall', 'Metallurgy I'),
            ('1 Coil + 1 Tonic', '1 Seal', 'Seal Court', 'Binding I'),
        ])

    pic('glass-rail', 'Price a trade in your campaign',
        'Start in Saint Orra. Check the deadline and rail costs before buying stock.',
        ('+journeys/market/white-stair-track', 'On deed 51A7, new track to White Stair costs $47 and takes one shift to build. The practice save already has that line.'),
        [
            '1|Open *Consignment Office* with step 2 on page {glass-train}. Choose the family whose row says *Glass*. Read the destination and *Closes in*.',
            '2|If *Express* shows *Rail* and a price, open it. Read *New track*. Allow one shift to build and one to ship. If *Express* shows a cash offer, open it. Read *Paid to House*. Press *B* to close the quote.',
            '3|Open *Recipes & workshops* on page {glass-recipes}. Check *Held* for Glass, Cinder and Salt. Allow a quarter per market purchase and two quarters per guest batch. If the work runs past the deadline, wait or sell locally.',
            '*Put 2 pieces in stock* means get two panes, then return. *Closes in* shows how long this offer lasts. At that bell, the offers change and each family can ship again.',
            'In the example, two panes cost *$42* to buy. The shipment pays *$35*. Buying both loses *$7* before track costs or passenger fares.',
        ],
        ('Get two panes and decide',
         'In your campaign, use the next page to compare quotes and complete the trade. To leave an optional computer lesson, click Close lesson.', 'glass-delivery'),
        width=269, beside=2)

    side('glass-delivery', 'Complete the trade',
         'In your campaign, use current quotes to decide whether to sell, ship or wait.',
         ('make/batch-made', 'A batch updates Held on the workshop screen. Check for at least two panes before you leave.'),
         ('train/freight-receipt', 'An Express receipt shows what left the Warehouse and what the House received.'),
         [
             '!Get two panes|If you hold two panes, go to Compare the quotes. Press *Select*. Open *Trade*. Under *Exchange and College*, choose *Trade at the Exchange*. Choose *Glass* or an ingredient. Choose *First to buy*. Set the quantity. Read *House pays*. Press *A* to buy or *B* to cancel.',
             'To craft, press *A* on *Glass* in the recipe map on page {glass-recipes}. Choose *Make one* or *Make 2*. Check cost and time. Choose *Sign*. Repeat until *Held* shows at least two.',
             '!Compare the quotes|At the Exchange, choose *Glass*. Choose *First to sell*. Set *Quantity* to *2*. Read *House earns*. Press *B*. Use page {glass-rail} to reopen the *Glass* offer. Read *Paid to House* or *Once linked*. Subtract stock costs from both payments. Subtract any new track cost from freight. Compare cash, time and standing.',
             '!Make the trade|Press *B* to decline. To sell locally, reopen the two-pane quote. Press *A*. Check *SOLD Glass*. To build, return to *Rail*. Choose *Commission this line*. Reopen the same family’s offer. If it expired, check the new route or sell locally. To ship, open *Express*. Check the payment and time. Choose *Sign*.',
         ],
         ('Check what changed',
          'For freight, check LOADED BY EXPRESS, Sent 2 Glass and Paid to House. Press B. Press Select. Check your cash and time. Subtract fees and ingredient costs. Choose your next job on page {own-house}.', 'own-house'),
         width=198)
