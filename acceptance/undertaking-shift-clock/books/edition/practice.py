"""Practice lesson for the fourth wave at Nine Bells."""

from first_shift import *


def watch_wave_page(b, page):
    t = mast(b, page)
    limit = tipline(b, page)
    col_width = (U - 20) / 2
    width = 218
    y = t + 3
    label_positions = (
        ('Turret', 31, 48, 35, 65),
        ('Shaft', 57, 23, 58, 37),
        ('Fungus', 57, 94, 60, 67),
        ('Pointer', 96, 42, 94, 57),
        ('Track', 112, 90, 107, 75),
    )
    ends = [
        figure(b, shot, L + i * (col_width + 20), y, col_width, width, i + 1)
        for i, shot in enumerate(page['pictures'])
    ]
    x = L + (col_width - width) / 2
    scale = width / 160
    for label, lx, ly, px, py in label_positions:
        cx, cy = x + lx * scale, y + ly * scale
        ex, ey = x + px * scale, y + py * scale
        b.line(cx, cy, ex, ey, NIGHT, 2)
        b.line(cx, cy, ex, ey, GOLD, .9)
        badge_width = sw(label, 'Bold', 8.7) + 9
        b.rect(cx - badge_width / 2, cy - 6.3, badge_width, 12.6, NIGHT, GOLD, .65)
        b.text(label, cx, cy + 2.8, 'Bold', 8.7, CHALK, 'c')

    bodyfit(b, page['body'], L, max(ends) + 16, U, limit, goal=16.1, minimum=14)
    foot(b)


def watch_result_page(b, page):
    t = mast(b, page)
    limit = tipline(b, page)
    col_width = (U - 20) / 2
    ends = [
        figure(b, shot, L + i * (col_width + 20), t + 3, col_width, 212, i + 1)
        for i, shot in enumerate(page['pictures'])
    ]
    table = limit - 91
    bodyfit(b, page['body'], L, max(ends) + 15, U, table - 13, goal=15.7, minimum=14)
    b.rect(L, table, U, 89, mix(PAPER, b.acc, .08))
    columns = [L + 12, L + 171, L + 226, L + 314, L + 433]
    for x, label in zip(columns, ('Wave 4', 'Hits', 'End HP', 'Cost', 'Steam to fire')):
        b.text(label, x, table + 17, 'Bold', 10.6, b.acc)
    b.line(L + 12, table + 24, R - 12, table + 24, BRASS, .6)
    for y, row in [
        (43, ('Original turret', '5', '5/14', '$6 repair', '2 units')),
        (63, ('Arc Turret', '3', '20/20', '$24 upgrade', '3 units')),
    ]:
        for x, cell in zip(columns, row):
            b.text(cell, x, table + y, 'Text', 13.3, TYPE)
    b.text('The $24 includes the $4 tunnel.', L + 12, table + 82, 'Sans', 10.8, MUTED)
    foot(b)


def watch_own_page(b, page):
    t = mast(b, page)
    limit = tipline(b, page)
    w = (U - 18) / 2
    right = L + w + 18
    for x in (L, right):
        b.rect(x, t, w, 94, mix(PAPER, b.acc, .08))
        b.line(x, t, x + w, t, BRASS, .65)
    b.cap('From the lift at Nine Bells', L + 12, t + 17, 9.1, b.acc)
    b.text('Start at X 10, depth 4', L + 12, t + 41, 'Ser', 15.2, TYPE)
    b.text('Left once, then Down four times', L + 12, t + 60, 'Text', 14.3, TYPE)
    b.text('Build at X 9, depth 8', L + 12, t + 80, 'Ser', 14.7, b.acc)

    b.cap('Shaft bottom at X 10, depth 12', right + 12, t + 17, 9.1, b.acc)
    b.text('Turret at depth 8', right + 12, t + 37, 'Bold', 10.05, TYPE)
    b.text('Across + down', right + 112, t + 37, 'Bold', 10.05, TYPE)
    b.line(right + 12, t + 43, R - 12, t + 43, FAINT, .6)
    for depth, count, result, offset in [
        ('X 9', '1 + 4 = 5', 'In range', 59),
        ('X 8', '2 + 4 = 6', 'Out of range', 80),
    ]:
        b.text(depth, right + 12, t + offset, 'Text', 12.9, TYPE)
        b.text(count, right + 112, t + offset, 'Text', 12.9, TYPE)
        b.text(result, R - 12, t + offset, 'Bold', 10.5, b.acc, 'r')
    bodyfit(b, page['body'], L, t + 108, U, limit, goal=15.4, minimum=14.2, gap=10)
    foot(b)


def watch_creatures_page(b, page):
    t = mast(b, page)
    top = t + 4
    height = 324
    mid = M
    b.rect(L, top, U, height, NIGHT, BRASS, .85)
    b.rect(L + 5, top + 5, U - 10, height - 10, None, '71505f', .5)
    b.cap('Giant Fungus', mid, top + 33, 11.5, GOLD, 'c', 300, 2)
    b.divider(mid, top + 48, 141, BRASS)

    poses = (
        ('@GIANT_FUNGUS_0', L + 144, 'Walking'),
        ('@GIANT_FUNGUS_2', R - 144, 'Preparing to push'),
    )
    for art, center, label in poses:
        b.pic(art, center - 78, top + 54, 156)
        b.line(center - 79, top + 201, center + 79, top + 201, '745064', .6)
        b.cap(label, center, top + 225, 11, CHALK, 'c', 180, 1.6)
    b.line(mid - 26, top + 130, mid + 24, top + 130, GOLD, 1)
    b.poly([(mid + 16, top + 125), (mid + 25, top + 130), (mid + 16, top + 135)],
           None, GOLD, 1, False)
    b.para(
        'The cap dips when a smaller creature or a moving cart is in the way. '
        'If the next square is clear, the giant can push the creature one square. It can push a cart one square along clear track. '
        'A turret hit can stop the push.',
        L + 35, top + 246, U - 70, 'Text', 15.6, 19.7, CHALK, 'c',
    )

    row = top + height + 24
    cards = (
        ('@FLINTBACK_0', 'Flintback',
         'It targets the nearest turret with HP left. Check the turret’s health after the fight.'),
        ('@BELL_MITE_0', 'Bell mite',
         'It can stop a moving cart for 12 ticks. The cart keeps its ore. Watch for the cart to move again.'),
    )
    card_width = (U - 20) / 2
    for i, (art, title, text) in enumerate(cards):
        x = L + i * (card_width + 20)
        b.rect(x, row, card_width, 136, mix(PAPER, b.acc, .08))
        b.line(x, row, x + card_width, row, BRASS, .65)
        b.pic(art, x + 13, row + 13, 44)
        b.text(title, x + 70, row + 29, 'Ser', 15.2, b.acc, maxw=card_width - 81)
        b.para(text, x + 70, row + 42, card_width - 86, 'Text', 15.1, 19.2, TYPE)

    b.cap('When the first wave can arrive', L, row + 159, 10, b.acc)
    bottom = b.para(
        'A shaft at depth 24 or deeper can draw a wave from tick 240. '
        'A shorter shaft delays it until tick 450. The pointer has no effect. '
        'Check your turret. Open MINE READINGS. '
        'HOSTILES counts active creatures. PASSED means the wave has ended.',
        L, row + 171, U, 'Text', 15.1, 19.2, TYPE,
    )
    if bottom > tipline(b, page):
        b.fail('wave timing needs room', bottom)
    foot(b)


def practice():
    ch('visits', 'The cavern watch', 'Compare two turrets against the same Giant Fungus.',
       'Mine defence')
    types['watch-wave'] = watch_wave_page
    types['watch-result'] = watch_result_page
    types['watch-own'] = watch_own_page
    types['watch-creatures'] = watch_creatures_page

    story(
        'visits', 'The cavern watch',
        'Practise the same fight twice at Nine Bells. See what changes when you upgrade the turret.',
        img('wave/10-giant-at-the-shaft'),
        [
            'Count the original turret’s hits in wave 4. Then see how an Arc Turret fares against the same Giant Fungus.',
            'Use the computer lesson for a separate practice save. To build in your own House, use the campaign link.',
        ],
        [('watch-start', 'Practise both fights on a computer'),
         ('watch-own', 'Build a turret in your campaign')],
    )

    pair(
        'watch-start', 'Open the lesson',
        'Open the optional computer lesson. Read steps 2 and 3 before choosing Take command.',
        ('wave/01-nine-bells', 'The number below the brass dial is the shift. At Nine Bells, choose Take command.'),
        ('wave/02-gallery-ready', 'The white corners are your pointer. The shaft is one square left of the pointer.'),
        [
            'On a keyboard, use the arrow keys to move. Use *Z* for A. Use *X* for B. '
            'Use *Shift* for Select. Use *Enter* for Start.',
            '1|Open *LESSONS.html*. Find *The cavern watch*. Click *Play lesson*. Click inside the game to focus the keyboard. '
            'On the title screen, choose *Enter* with *A*. Choose *Resume the House* with *A*.',
            '2|Check for *Nine Bells* and *Shift 66*. Choose *Take command*. '
            'The mine starts at X 10, depth 4. Tap *Right* once. Hold *Down* until the depth reads *24*. '
            'You can also tap *Down* 20 times.',
            '3|Press *Select*. Choose *ZOOM TO 3X* in the mine menu. This enlarges the view inside the game. '
            'When the menu closes, check for X 11, depth 24. '
            'Press *Start*. Check for *SHIFT PAUSED*. Read the next page before you resume.',
        ],
        ('In your campaign',
         'Use your own House to build and staff a turret.', 'watch-own'),
    )

    leaf(
        'watch-wave', 'Watch wave 4',
        'Count the turret’s hits on the Giant Fungus. Then check that the wave has ended.',
        [
            '1|Leave the pointer at X 11, depth 24. From *SHIFT PAUSED*, press *B* to resume. '
            'At normal speed, expect the giant within about 20 seconds of live play.',
            '2|Look for the pink cap. Count the flashes on the giant as shots land. Expect five hits.',
            '3|When the giant disappears, press *Select*. Choose *MINE STATUS*. Tap *Right* twice for *MINE READINGS*. '
            'Check for *WAVE 4 PASSED*.',
            'If the giant is late, open *MINE READINGS* as in step 3. '
            'If it shows *WAVE 3* or *HOSTILES*, press *B* twice. Check that the mine has no panel open. '
            'Let it run, then reopen *MINE READINGS* as in step 3. Repeat until *WAVE 4 PASSED* appears.',
        ],
        pics=[
            ('wave/10-giant-at-the-shaft', 'The giant’s pink cap fills most of the shaft.'),
            ('wave/13-wave-clear', 'WAVE 4 PASSED means the giant has gone. While it is still active, the line reads WAVE 4 HOSTILES 1.'),
        ],
        kind='watch-wave',
        tip=('Check the turret next', 'Check the turret before the next wave. If it breaks, it can no longer defend the lift.', 'watch-repair'),
    )

    side(
        'watch-repair', 'Check and repair the turret',
        'Read the turret’s health after wave 4. Pay $6 to restore it to full health.',
        ('wave/14-tower-after', 'HP 5/14 means 5 health out of 14. STAFFED means the gunner is at the post.'),
        ('wave/17-tower-repaired', 'HP 14/14 shows that the turret is back to full health.'),
        [
            '1|From *MINE READINGS*, press *B* twice for the open mine. Tap *Left* twice to reach the turret at X 9, depth 24. '
            'Press *A*. Choose *INFO* with *A*.',
            '2|Check for *HP 5/14*. The giant hit the turret three times. Each hit took 3 HP. At *5/14*, the turret can still fire. '
            'Two more hits at 3 HP each would wreck it.',
            '3|Press *B* to return to the orders. Choose *REPAIR* with *A*. Check the $6 quote. Press *A* to confirm. '
            'The orders close and the mine resumes. The game takes $6 from the pit till.',
            '4|Press *A* on the turret. Choose *INFO* with *A*. Check for *HP 14/14*. '
            'Leave *INFO* open while you read. The mine stays paused.',
        ],
        ('Try the upgrade next', 'The next page starts the second run from the same saved point.'),
        reverse=True,
    )

    pair(
        'watch-arc', 'Install the Arc Turret',
        'Upgrade the turret for $24 before the giant arrives.',
        ('arc/04-quote-western-cut', 'Cut X 8, depth 24 for $4. The capacitor goes beside the turret at X 9.'),
        ('arc/06-quote-arc-turret', 'The $20 order upgrades the original turret.'),
        [
            '1|To keep your first run, save and export it first. Read steps 2 and 3. Click *Reset lesson*. Click the game. '
            'Follow page {watch-start} from *Enter* through *SHIFT PAUSED*. Quotes pause the mine. Signed orders resume it.',
            '2|Press *B* to resume. Tap *Left* three times to reach X 8, depth 24. '
            'This is the pad beside the turret, away from the shaft. '
            'Press *A*. Choose *TUNNEL*. Check $4. Press *A* to pay. Look for *TUNNEL OPEN*.',
            '3|Tap *Right* once to reach the turret at X 9. Press *A*. Choose *ARC TURRET*. '
            'Check the $20 quote. Press *A* to confirm. '
            'Look for *BUILT*. The gunner stays posted. Press *Start* or keyboard *Enter* to pause before you turn the page.',
        ],
        ('Before you reset',
         'Reset lesson discards this copy. To keep it, use Save to cartridge. Choose Export lesson .sav from the book button.', 'practice'),
    )

    leaf(
        'watch-result', 'Check the Arc Turret',
        'Watch the same wave again. Compare the number of hits and the turret’s health.',
        [
            '1|From *SHIFT PAUSED*, press *B* to resume. Tap *Right* twice to reach X 11, depth 24. Count the hits. Expect three.',
            '2|When the giant disappears, press *Select*. Choose *MINE STATUS*. Tap *Right* twice. Check for *WAVE 4 PASSED*.',
            '3|Press *B* twice for the mine. Tap *Left* twice. Press *A* on the turret. Choose *INFO*. Check for *HP 20/20* and *ON WATCH*.',
            'Both runs use *Gunnery I*. It adds one damage per hit. Here each regular hit does three damage. Each Arc hit does five.',
        ],
        pics=[
            ('arc/10-giant-at-the-shaft', 'The blue-green flash marks an Arc hit beside the giant’s cap.'),
            ('arc/14-tower-after', 'HP 20/20 means the turret took no damage. ON WATCH means it is waiting for a target.'),
        ],
        kind='watch-result',
        tip=('Return to your campaign',
             'Closing discards this copy. Export it first to keep it. Open Undertaking.html and choose Resume the House.', 'own-house'),
    )

    leaf(
        'watch-creatures', 'Spot three creature moves',
        'A Bell mite stops carts. A Flintback goes for turrets. Watch the giant’s cap before it pushes.',
        kind='watch-creatures',
        tip=('Watch for the push',
             'When the cap dips, watch the next square. The giant can also attack a turret directly.'),
    )

    leaf(
        'watch-own', 'Defend your own shaft',
        'You can defend Nine Bells with one mine lease. Stations calls your turret a Tower. Read all steps before Take command.',
        [
            '!Fund and hire|1|Keep $40 in the pit. That covers the $24 reserve and a $16 turret at depth 8. '
            'At depth 24, the turret costs $18. Allow extra to cut or light a pad. '
            'If the pit is short, choose *Mine works* at Nine Bells. Choose *Send to pit $24*, then *Sign*. Press *B* twice for Nine Bells.',
            '2|Choose *Hands, rigs and coal*. If *Idle* is 0 on *Crew*, choose *Hire a hand $3*. Choose *Sign*. '
            'Press *B* to close the receipt. Check coal in *Fuel locker*. If it is empty, choose *Buy coal x4*. '
            'Choose *Sign*. Close the receipt with *B*. From *Fuel locker*, press *B* twice for Nine Bells.',
            '!Build|3|Choose *Take command*. For the starter shaft, build at X 9, depth 8. '
            'For a different shaft, count across plus down to its bottom. The turret reaches five squares. '
            'Use a clear pad with solid floor. A rail can share it. Cut rock next to your open tunnel. Add a lamp if needed. '
            'Press *A* on the pad. Choose *BUILD*. Choose *TURRET*. Read the price and *SPENDABLE*. '
            'Press *A* to confirm. Look for *BUILT*. The mine resumes.',
            '!Assign and test|4|Press *B* for Nine Bells. Choose *Hands, rigs and coal*. Press *Right* for *Stations*. '
            'Find the turret listed as *Tower*. Choose *Post an idle hand*. Check for $0 and one quarter. Choose *Sign*. '
            'Press *B* to close the receipt. Check for *Posted*. Press *B* for Nine Bells. Choose *Take command*. '
            'Watch the drill and lift run. Press *Select*. Choose *MINE STATUS*. Leave it open to check steam on the next page.',
        ],
        kind='watch-own',
        tip=('Pause while you read',
             'In the open mine, press Start or keyboard Enter. From SHIFT PAUSED, press B to resume. '
             'If a creature arrives too soon, press B from the open mine to return to Nine Bells.'),
    )

    pair(
        'watch-own-arc', 'Upgrade your own turret',
        'A working turret can stay in place. An Arc upgrade needs more steam, research and a clear pad.',
        ('wave/03-original-turret-health', 'In INFO, a turret with a gunner shows STAFFED.'),
        ('arc/08-arc-health-before', 'The upgrade has 20 HP. ON WATCH means it is waiting for a target.'),
        [
            '1|On *MINE STATUS*, read steam while the turret is idle. Subtract needed from supplied. '
            '*8/4* leaves four spare. Arc needs three to fire. At *8/6*, keep your turret to avoid stopping a drill. Skip steps 2 to 4. '
            'Press *B* twice for the open mine. Press *B* again for Nine Bells.',
            '2|At Nine Bells, press *Select*. Open *Trade*, then *Patents & research*. '
            'In *Eng*, check for *Extraction I* and *Gunnery I*. If needed, buy Extraction for $24, then Gunnery for $28. '
            'For each, open *Review purchase* and choose *Sign*. After a receipt, press *B* twice for *Eng*. Press *B* twice for Nine Bells.',
            '3|Choose *Take command*. Find the turret. The capacitor needs the clear, lit square beside it, away from the shaft. '
            'For example, X 9 at depth 8 uses X 8. On the turret, press *A*. Choose *ARC TURRET*. '
            'If the pad needs work, close the orders with *B*. Use *TUNNEL* or *LAMP* there. Reopen *ARC TURRET* on the turret.',
            '4|On *PLACE ORDER?*, check the price. The fit costs $18 at depth 8 or $20 at depth 24. Cuts and lamps cost extra. '
            'Press *A* to confirm. Look for *BUILT*. Open *INFO*. Check *HP 20/20* and *STAFFED*. '
            'If *MISSING* appears, press *B* twice for the mine. Follow step 4 on page {watch-own}. The Arc Turret reaches eight squares.',
        ],
        ('Check your turret after a wave',
         'From the open mine, press Select. Choose MINE STATUS. Tap Right twice for MINE READINGS. '
         'After PASSED, press B twice for the mine. Check HP in INFO. Press B twice for the mine, then B for Nine Bells.', 'own-house'),
        next=('own-house', 'Choose your next job'),
        width=142,
        font=15.0,
    )
