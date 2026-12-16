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

    b.cap('Range from X 9, depth 8', right + 12, t + 17, 9.1, b.acc)
    b.text('Shaft bottom', right + 12, t + 37, 'Bold', 10.05, TYPE)
    b.text('Across + down', right + 112, t + 37, 'Bold', 10.05, TYPE)
    b.line(right + 12, t + 43, R - 12, t + 43, FAINT, .6)
    for depth, count, result, offset in [
        ('X 10, depth 12', '1 + 4 = 5', 'In range', 59),
        ('X 10, depth 16', '1 + 8 = 9', 'Out of range', 80),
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
        'If the shaft bottom is at depth 24 or deeper, the first wave can start from tick 240. '
        'With a shallower shaft, it can start from tick 450. The game shows neither elapsed ticks nor a countdown. '
        'Check WAVE and HOSTILES in MINE READINGS.',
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
        'Defend the shaft at Nine Bells. See what changes when you upgrade the turret.',
        img('wave/10-giant-at-the-shaft'),
        [
            'Count the hits from the original turret in wave 4. Check its health after the fight. '
            'Reset the lesson to face the same Giant Fungus again. This time, install an Arc Turret before it arrives.',
            'The optional computer lesson runs in a separate copy of a House. '
            'For your campaign, compare the two fights on pages {watch-wave} and {watch-result}. '
            'Then set up a turret in your own mine.',
        ],
        [('watch-own', 'In your campaign'), ('watch-start', 'Optional computer lesson')],
    )

    pair(
        'watch-start', 'Open the lesson',
        'Open the optional computer lesson. Read steps 2 and 3 before choosing Take command.',
        ('wave/01-nine-bells', 'At Nine Bells, choose Take command.'),
        ('wave/02-gallery-ready', 'The white corners are your pointer. The shaft is one square left of the pointer.'),
        [
            'On a keyboard, use the arrow keys to move. Use *Z* for A. Use *X* for B. '
            'Use *Shift* for Select. Use *Enter* for Start.',
            '1|Open *LESSONS.html*. Find *The cavern watch*. Click *Play lesson*. Click inside the game to focus the keyboard. '
            'On the title screen, choose *Enter* with *A*. Choose *Resume the House* with *A*.',
            '2|Choose *Take command* at Nine Bells. '
            'The mine starts at X 10, depth 4. Tap *Right* once. Hold *Down* until the depth reads *24*. '
            'You can also tap *Down* 20 times.',
            '3|Press *Select*. Choose *ZOOM TO 3X*. The pointer is at X 11, depth 24. '
            'Press *Start* or keyboard *Enter*. Check for *SHIFT PAUSED*. Read the next page before you resume.',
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
            '2|Look for the pink cap. Count the flashes where shots hit it. Expect 5 hits.',
            '3|When the giant disappears, press *Select*. Choose *MINE STATUS*. Tap *Right* twice for *MINE READINGS*. '
            'Check for *WAVE 4* and *HOSTILES 0*.',
            'If the giant is late, check *MINE READINGS* with step 3. '
            'If *WAVE* is 3 or *HOSTILES* is above 0, press *B* twice. Let the mine run. '
            'With *WAVE 4* and *HOSTILES 0*, check the damage even if you missed the hits. '
            'Use *Reset lesson* if you want to count them again.',
        ],
        pics=[
            ('wave/10-giant-at-the-shaft', 'The giant’s pink cap fills most of the shaft.'),
            ('wave/13-wave-clear', 'MINE READINGS shows WAVE 4 and HOSTILES 0 when the giant has gone.'),
        ],
        kind='watch-wave',
        tip=('Check the turret next', 'Check the turret before the next wave. If it breaks, it can no longer defend the lift.', 'watch-repair'),
    )

    side(
        'watch-repair', 'Check and repair the turret',
        'Read the turret’s health after wave 4. Pay $6 to restore it to full health.',
        ('wave/14-tower-after', 'HP 5/14 means the turret has 5 points of health out of 14. STAFFED means the gunner is at the post.'),
        ('wave/17-tower-repaired', 'The repaired turret shows HP 14/14.'),
        [
            '1|From *MINE READINGS*, press *B* twice. Tap *Left* twice to reach the turret at X 9, depth 24. '
            'Press *A*. Choose *INFO* with *A*.',
            '2|Check for *HP 5/14*. The giant hit the turret three times. Each hit took 3 HP. At *5/14*, the turret can still fire. '
            'Two more hits at 3 HP each would wreck it.',
            '3|Press *B* to return to the orders. Choose *REPAIR* with *A*. Check the $6 quote. Press *A* to confirm. '
            'The mine resumes. The game takes $6 from the pit till.',
            '4|Press *A* on the turret. Choose *INFO* with *A*. Check for *HP 14/14*. '
            'Leave *INFO* open while you read. The mine stays paused.',
        ],
        ('Try the upgrade next', 'The next page starts the second run from the same saved point.'),
        reverse=True,
    )

    pair(
        'watch-arc', 'Install the Arc Turret',
        'Upgrade the turret for $24 before the giant arrives.',
        ('arc/04-quote-western-cut', 'The $4 tunnel makes space for the Arc Turret’s capacitor.'),
        ('arc/06-quote-arc-turret', 'The $20 order upgrades the original turret.'),
        [
            '1|Click *Reset lesson* once. Click inside the game. Follow page {watch-start} from *Enter* through *SHIFT PAUSED*. '
            'Read steps 2 and 3 before you resume. Quotes pause the mine. Each confirmed order starts it again.',
            '2|Press *B* to resume. Tap *Left* three times to reach the rock at X 8, depth 24. Press *A*. Choose *TUNNEL*. '
            'Check the $4 quote. Press *A* to confirm. Look for *TUNNEL OPEN*. The nearby lamp lights the new space.',
            '3|Tap *Right* once to reach the turret at X 9. Press *A*. Choose *ARC TURRET*. '
            'Check the $20 quote. Press *A* to confirm. '
            'Look for *BUILT*. The gunner stays posted. Press *Start* or keyboard *Enter* to pause before you turn the page.',
        ],
        ('If you run out of time or space',
         'If the giant arrives too early, click Reset lesson. Start again at step 1. For NEEDS CLEAR PAD, check that you cleared X 8, depth 24 for the capacitor.'),
    )

    leaf(
        'watch-result', 'Check the Arc Turret',
        'Watch the same wave again. Compare the number of hits and the turret’s health.',
        [
            '1|Press *B* to resume. Tap *Right* twice to reach X 11, depth 24. Count the hits. Expect 3.',
            '2|When the giant disappears, follow page {watch-wave} to *MINE READINGS*. Check for *WAVE 4* and *HOSTILES 0*.',
            '3|Press *B* twice. Tap *Left* twice. Press *A* on the turret. Choose *INFO*. Check for *HP 20/20*. '
            'An idle Arc Turret can show *STEAM OFF*. If a creature is in range and the turret stays idle, check its gunner and steam.',
            'Both runs use *Gunnery I*. It adds 1 damage per hit. Here each regular hit does 3 damage. Each Arc hit does 5.',
        ],
        pics=[
            ('arc/10-giant-at-the-shaft', 'Look for a blue-green flash to the left of the giant’s cap.'),
            ('arc/14-tower-after', 'HP 20/20 means the turret took no damage. An idle turret can show STEAM OFF.'),
        ],
        kind='watch-result',
        tip=('Close the lesson', 'Click Close lesson above the game to return to the lesson list. The lesson uses a separate journal.'),
    )

    leaf(
        'watch-creatures', 'Spot three creature moves',
        'Use the creature’s movement to see which part of your mine is at risk.',
        kind='watch-creatures',
        tip=('Watch for the push',
             'When the cap dips, watch the next square. The giant can also attack a turret directly.'),
    )

    leaf(
        'watch-own', 'Defend your own shaft',
        'In your campaign, start at Nine Bells. Read the build and return steps before choosing Take command.',
        [
            '!Fund and hire|1|Keep $40 in the pit for a depth-8 turret. At depth 24, keep $42. Both totals include the $24 reserve. '
            'Allow more to cut or light a pad. To add cash, choose *Mine works*. Choose *Send to pit $24*. '
            'Choose *Sign*. Press *B* twice for Nine Bells.',
            '2|Choose *Hands, rigs and coal*. If *Idle* is 0 on *Crew*, choose *Hire a hand $3*. Choose *Sign*. '
            'Press *B* to close the receipt. Check coal in *Fuel locker*. If it is empty, choose *Buy coal x4*. '
            'Choose *Sign*. Close the receipt with *B*. From *Fuel locker*, press *B* twice for Nine Bells.',
            '!Build|3|Choose *Take command*. Try X 9 or X 8 at depth 8. Use *TUNNEL* on connected rock. Use *LAMP* on a dark pad. '
            'Use a clear pad with solid floor. A rail can share it. Stay within 5 squares of the shaft bottom. Count across plus down. '
            'Press *A* on the pad. Choose *BUILD*. Choose *TURRET*. Read the price and *SPENDABLE*. '
            'Press *A* to confirm. Look for *BUILT*. The mine resumes.',
            '!Assign and test|4|Press *B* for Nine Bells. Choose *Hands, rigs and coal*. Press *Right* for *Stations*. '
            'Find the turret listed as *Tower*. Choose *Post an idle hand*. Check for $0 and one quarter. Choose *Sign*. '
            'Press *B* to close the receipt. Check for *Posted*. Press *B* for Nine Bells. Choose *Take command*. '
            'Watch the drill and lift run. Press *Select*. Choose *MINE STATUS*. Leave it open for the next page.',
        ],
        kind='watch-own',
        tip=('Pause while you read',
             'In the open mine, press Start or keyboard Enter. From SHIFT PAUSED, press B to resume. '
             'If a creature arrives too soon, press B from the open mine to return to Nine Bells.'),
    )

    pair(
        'watch-own-arc', 'Upgrade your own turret',
        'Check steam before you pay. Demand changes as machines start and stop.',
        ('wave/03-original-turret-health', 'In INFO, a turret with a gunner shows STAFFED.'),
        ('arc/08-arc-health-before', 'The upgrade has 20 HP. An idle turret can show STEAM OFF.'),
        [
            '1|On *MINE STATUS*, check steam with the turret idle. *8/4* means 8 supplied, '
            '4 needed and 4 spare. '
            'A turret needs 2 to fire. Arc needs 3. At *8/6*, Arc can stop a drill. Keep the standard turret and skip steps 2 to 4. '
            'Tap *Right* twice. Check *HOSTILES*. Press *B* twice for the mine and again for Nine Bells.',
            '2|Press *Select* at Nine Bells. Go to *Trade*. Choose *Patents & research*. On *Eng*, choose *Extraction* if rank is 0. '
            'Choose *Review purchase*. Check *House pays $24*. Choose *Sign*. Press *B* twice for *Eng*. '
            'Repeat for *Gunnery* if rank is 0. It costs $28. Check for *Gunnery I* or higher. Press *B* twice for Nine Bells.',
            '3|Choose *Take command*. Find your turret. The capacitor needs a clear, lit pad on the side away from the shaft. '
            'The starter turret at X 9, depth 8 can use the rail and lamp pad at X 8. Press *A* on the turret. Choose *ARC TURRET*. '
            'If you see *NEEDS CLEAR PAD* or *NEEDS A LAMP*, close the orders with *B*. '
            'Use *TUNNEL* for rock or *LAMP* for a dark pad. Reopen *ARC TURRET* on the turret.',
            '4|On *PLACE ORDER?*, check the price. The fit costs $18 at depth 8 or $20 at depth 24. Cuts and lamps cost extra. '
            'Press *A* to confirm. Look for *BUILT*. Open *INFO*. Check *HP 20/20* and *STAFFED*. '
            'If you see *MISSING*, press *B* twice. Follow step 4 on page {watch-own}. The Arc Turret reaches 8 squares.',
        ],
        ('Check your turret after a wave',
         'From the open mine, press Select. Choose MINE STATUS. Tap Right twice for MINE READINGS. '
         'When HOSTILES is 0, press B twice. Check HP in INFO. Pick your next job on page {own-house}.', 'own-house'),
        width=142,
        font=15.0,
    )
