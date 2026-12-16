from first_shift import *


def trade_receipts(b, p):
    t = mast(b, p)
    limit = tipline(b, p)
    gutter = 24
    col = (U - gutter) / 2
    columns = (L, L + col + gutter)
    labels = (
        ('Local sale', '$32 + $28', '$60', 1, 'Shift 20, 1/4 elapsed'),
        ('Express shipment', '$32 + $35 + $1', '$68', 4, 'Shift 21, 0/4 elapsed'),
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
    for x, label in zip(cols, ('Ingredients', 'Makes', 'Workshop', 'Required patent')):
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
          'The Signal Office wants two panes. Compare cash, time and what each sale does to Eberl’s stamp.',
          '@rail',
          [
              'Each family gets one stamp every six shifts. Express, Sixth Bell waybill and Commission Glass share it.',
              'In LESSONS.html, play Glass for White Stair. Click the game. Choose Enter, then Resume the House. '
              'Check F7 Exchange, Shift 20, $32 and three panes.',
              'Run 1 uses page {glass-local}, then pages {glass-bids} and {glass-stamp}. '
              'For Run 2, start at page {glass-train} and read through page {glass-stamp}.',
          ],
          [('glass-rail', 'Price a trade in your campaign'),
           ('glass-local', 'Run 1. Sell locally, then check the bid and stamp'),
           ('glass-train', 'Run 2. Reset, ship by Express and repeat the checks')])

    pair('glass-local', 'Sell two panes locally',
         'Use one quarter of shift 20 to sell two panes for $28.',
         ('cash/exchange-pin', 'At F7 Exchange, the screen shows A Enter.'),
         ('cash/local-quote', 'Check Quantity 2 of 3 and House earns $28. A Sign accepts the sale.'),
         [
             '1|Use *Z* for A, *X* for B and *Shift* for Select. If *F7 Exchange* shows *A Enter*, press *A* for the list of wares.',
             '2|Choose *Glass*. From *Cinder*, move *Down* three times. Press *A*. Choose *First to sell $14*.',
             '3|Press *Right* once to set *Quantity* to *2 of 3*. Check *House earns $28* and *Time 1/4*. '
             'Press *A* to sell the two panes, or *B* to cancel.',
             '4|Check for *SOLD Glass* and *House now $60*. You have one pane left. The sale uses the first quarter of shift 20.',
         ],
         ('Before you reset',
          'Leave SOLD Glass open. Use pages {glass-bids} and {glass-stamp} to record the local bid and stamp status. Then return to the Express route on page {glass-train}.', 'glass-bids'),
         width=221, next=('glass-bids', 'Check the bid before you reset'))

    side('glass-train', 'Ship two panes by Express',
         'Send two panes to White Stair for $35 after the booking fee.',
         ('train/eberl', 'The offer closes in four shifts. Express +$35 opens the current shipment quote.'),
         ('train/freight-quote', 'Compare Paid to House +$35 with Local bid for 2 $28 in 1/4. Express uses the family stamp.'),
         [
             '1|If you started fresh, go to step 2. After the local checks, read the save box below. '
             'Click *Reset lesson*. Click the game. Choose *Enter*, then *Resume the House*. Check *F7 Exchange*, *Shift 20* and *$32*.',
             '2|Press *Select* to open the Cabinet. Use *Left* or *Right* to reach *Works*. Press *Down* to *Rail and roads*. Choose *Consignment Office*. In this lesson, choose *Eberl*.',
             '3|Choose *Express +$35*. Check *To White Stair*, *Load 2 Glass* and *Time 1 shift*. Check *Gross $38*, *Fee $3* and *Paid to House +$35*. Compare *Local bid for 2 $28 in 1/4*.',
             '!Before you sign|Read *Spends shared family stamp*. Express leaves *Sixth Bell waybill* and *Commission Glass* locked until *Shift 24*. '
             'Press *B* to cancel the quote. If it says *Closes this shift*, signing ends the shift.',
             '4|Choose *Sign*. Check *LOADED BY EXPRESS* and *Family stamp spent*. You stay in Saint Orra.',
         ],
         ('Before you reset',
          'Reset lesson discards this copy. To keep it, use Save to cartridge. Choose Export lesson .sav from the book button.', 'practice'),
         width=225, reverse=True)

    leaf('glass-ledgers', 'Compare cash and time',
         'Local pays $28 in one quarter. Express pays $35 in one shift and uses Eberl’s stamp.',
         [
             'Both routes leave one pane. Express earns *$7* more and takes three extra quarters. '
             'At the bell in this run, the rail line adds *$1* in passenger fares. The purse reaches *$68*.',
             'A local sale keeps Eberl’s stamp available. Express raises Eberl’s standing by 1 and uses the stamp. Check the last pane’s bid on page {glass-bids} and the stamp on page {glass-stamp}.',
         ],
         [('cash/local-receipt', 'SOLD Glass shows $28 earned and $60 in the purse. Press B to close the receipt.'),
          ('train/freight-receipt', 'LOADED BY EXPRESS shows $35 from freight and Family stamp spent.')],
         ('Check the clock',
          'Read the shift number below the brass dial. Press B to close the receipt. Press Select. On Desk, check the quarters elapsed. Press B to return.', 'glass-bids'),
         kind='trade-receipts')

    leaf('glass-bids', 'Check the bid for your last pane',
         'Use the forecast to see what the Exchange would pay for one more pane.',
         [
             'After a local sale, press *B* if the receipt is open. At the Glass counter, choose *Prices and forecast*.',
             'After Express, press *B* if the receipt is open. At Eberl’s offer, choose *Market for Glass*. Choose *Prices and forecast*.',
             '*Shelf* counts panes at the Exchange. *Held* counts your panes. '
             '*Bid now* is what you receive for the next pane you sell. *Ask now* is what you pay. *Next* estimates next shift’s price.',
             'Record *Bid now*. The local sale adds two panes to the shelf. Express leaves fewer panes and adds *$2* to demand in shift 21. Both help raise the bid.',
         ],
         [('cash/local-forecast', ''), ('train/freight-forecast', '')],
         ('Freight demand',
          'In this lesson, demand adds $2 in shift 21 and $1 in shift 22. The bonus ends in shift 23. A new trade can change the forecast.'),
         kind='trade-forecast',
         forecasts=(('After the local sale, shift 20', '$13', '4'), ('After Express, shift 21', '$16', '2')))

    pair('glass-stamp', 'Check Eberl’s family stamp',
         'Check both doors after each sale. Signed and Stamp used mean the family stamp is spent.',
         ('cash/commission-quote', 'Commission Glass after a local sale. The Club offers $13 and one leverage for a pane.'),
         ('train/commission-stamped', 'Commission Glass after Express. Stamp used blocks the order until Shift 24.'),
         [
             '1|From the forecast, follow step 2 on page {glass-train}. Choose *Sixth Bell waybill*. *Invoice +$33* means the order is available. Choose it to preview. Choose *Leave unsigned* to keep your pane. After Express, read the status “*Signed. Wait for the bell.*” Stay on this shift.',
             '2|Press *Select*. Open *Trade*. Scroll to *Exchange and College*. Choose *Trade at the Exchange*. Choose *Commission Glass*.',
             '3|After a local sale, choose *Review delivery*. The Club pays $13 and one *leverage*. You can spend that favour for ward support on page {ward-votes}. '
             'Press *B* to close the quote. After Express, *Stamp used. Wait for a new book.* means wait until *Shift 24*.',
             'After Express, press *Select*. Open *Deed*, then *Reputation & patrons*. Choose *Eberl*. '
             '*51 Open* shows standing. Press *Right* for *Record*. Check for *Freight delivered*.',
         ],
         ('Choose the next run',
          'After the local sale, record the stamp and reset on page {glass-train}. After Express, turn to page {glass-batch}.', 'glass-train'),
         width=219)

    side('glass-batch', 'Make a pane at Glassworks',
         'Start a fresh run of Glass for White Stair. To make Glass in your own campaign, use the recipe map on page {glass-recipes}.',
         ('make/salt-quote', 'One Salt costs $10. You already hold nine Cinder.'),
         ('make/batch-made', 'Made 1 Glass confirms the batch. Held 4 shows how many panes you have.'),
         [
             '1|To keep your old run, save and export first. Reset the lesson to start with three panes. '
             'Click the game. Choose *Enter*, then *Resume the House*. At *F7 Exchange*, press *A* to enter.',
             '2|Choose *Salt*. Choose *First to buy $10*. Keep *Quantity* at *1*. Press *A* to sign the lot. Check for *BOUGHT Salt*. On a fresh run, you have *$22* left.',
             '3|Press *B* twice to return to *The Exchange*. Choose *Glass*. Choose *Refine in Glassworks*. Choose *Make one $4*.',
             '4|Check the quote for *1 Cinder*, *1 Salt*, *$4* and *Time 2/4*. Choose *Sign*. Check for *Made 1 Glass*. On a fresh run, look for *Held 4* and *House $18*.',
             '5|The purchase takes one quarter. The batch takes two. Press *Select*. On *Desk*, check *Shift 20* and *3/4 elapsed*.',
         ],
         ('Optional second run after a local sale',
          'Reset and sell two panes on page {glass-local}. At SOLD Glass, press B twice. '
          'Buy one Salt and make one Glass. At Shift 21, check Held 2 and House $47. Start with $60, pay $14 and add $1 in fares.', 'glass-local'),
         next=('glass-recipes', 'Use the recipe map'), width=218)

    leaf('glass-recipes', 'Find a recipe before you buy',
        'Leaving a lesson? Save and export to keep your work. Click Close lesson. Open Undertaking.html. Choose Enter, then Resume the House.',
        [
            '1|Press *Select*. Go to *Trade*. Press *Down* until you see *Exchange and College*. Choose *Recipes & workshops*.',
            '2|The map opens on *Glass*. From *Glass*, press *Down* for *Tonic*. From *Glass*, press *Right* for *Coil*. Press *Right* again for *Seal*.',
            '3|In Saint Orra, press *A* on the product to open its workshop. Find Metallurgy and Binding under *Ind* in *Patents & research*.',
        ],
        [('make/glass-recipe', 'The white corners mark Glass. A guest fee pays for one batch at a workshop you have not leased.')],
        ('Plan a crafted Seal',
         'Start with two Cinder, two Salt and one Ichor. Four $4 guest batches cost $16 plus ingredients and patents. '
         'The Seal is an item for the election. Eberl’s stamp is permission to sign one order.', 'election-list'),
        kind='trade-recipes',
        recipes=[
            ('1 Cinder + 1 Salt', '1 Glass', 'Glassworks', 'None'),
            ('1 Salt + 1 Ichor', '1 Tonic', 'Physic Row', 'None'),
            ('1 Glass + 1 Cinder', '1 Coil', 'Engine Hall', 'Metallurgy I'),
            ('1 Coil + 1 Tonic', '1 Seal', 'Seal Court', 'Binding I'),
        ])

    pic('glass-rail', 'Price a trade in your campaign',
        'Start in Saint Orra. Check the deadline and rail costs before buying stock.',
        ('market-visit/white-stair-track', 'On deed 51A7, new track to White Stair costs $47 and takes one shift to build. The practice save already has that line.'),
        [
            '1|Open *Consignment Office* with step 2 on page {glass-train}. Choose the family whose row says *Glass*. '
            'Read the destination. Add *Closes in* to the current shift to find when this offer ends.',
            '2|If *Express* shows *Rail*, read *Once linked* below it for the expected pay. Open *Rail* to see *New track*. '
            'Allow one shift to build and one to ship. If *Express* shows a cash offer, read *Paid to House*. Press *B* to close the quote.',
            '3|If you see *Put 2 pieces in stock*, estimate Express pay from twice *Bid now* plus $7. '
            'The second bid can be lower. Freight bonuses can raise the pay. Read the live quote before shipping.',
            'Check *Held* before you buy. Two panes cost *$42* in this example. Shipping pays *$35*. Buying both loses *$7* before track or fares.',
        ],
        ('Decide before you spend',
         'Compare a sale, a shipment and the option to wait on the next page.', 'glass-delivery'),
        width=269, beside=2)

    side('glass-delivery', 'Decide whether to trade',
         'In your campaign, use current quotes to decide whether to sell, ship or wait.',
         ('make/batch-made', 'If you make Glass, Held shows your new pane count.'),
         ('train/freight-receipt', 'An Express receipt shows what left the Warehouse and what the House received.'),
         [
             '!Compare sales|1|If you hold two panes, compare *Local bid for 2* with *Paid to House* in the *Express* quote. '
             'If the line needs track, compare the local bid with *Once linked* minus *New track*. Check time, standing and the stamp.',
             '!Price missing stock|2|In *Trade*, choose *Trade at the Exchange*. Choose *Glass* or an ingredient, then *First to buy*. '
             'Set the quantity. Read *House pays*. Press *B* to leave the quote. '
             'For crafting, price the ingredients and guest fees on page {glass-recipes}. Allow one quarter per market lot and two per guest batch.',
             '!Spend or wait|3|If the trade pays off for you, sign the buy quote or choose *Make one* in Glassworks. '
             'Stop when *Held* reaches two. Wait if the costs or deadline make the trade a poor choice.',
             'To sell, choose *Glass*, then *First to sell*. Set *Quantity* to *2*. Press *A*. Look for *SOLD Glass*. '
             'To ship, open *Express* and sign. If track is missing, choose *Rail*, then *Commission this line*. '
             'Reopen the family’s offer after the shift and check its terms again.',
         ],
         ('Check the receipt',
          'After shipping, read Sent 2 Glass, Paid to House and Family stamp spent. Press B to close the receipt. '
          'Press Select. On Desk, read cash and time.', 'own-house'),
         next=('own-house', 'Choose your next job'), width=198)
