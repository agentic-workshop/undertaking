"""Build the continuous, linked reference edition from the field-edition sources."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import album
import bind
import front
import subjectindex
from press import (
    H, BRASS, CHALK, COL, CREAM, FADE, FAINT, GOLD, INK, L, M, MUTED, OUT, PARCH,
    PINE, R, ROM, T, TYPE, U, W, WINE, Printer,
)


TITLE = 'Undertaking • Playthrough Atlas'
COMPANION = 'Your First Shift'
NIGHT_TEAL = '131e26'
COPPER = 'ba885a'
DARK_MID = '33454a'
TYPES = {
    'how': album.how,
    'chain': album.chains,
    'gallery': album.gallery,
    'spreads': album.journey,
    'record': album.record,
    'terms': album.terms,
    'last': album.back,
}
PARTS = (
    ('I', 'Rules & places', PINE, '@pit',
     'Read a gauge, look up a rule or find the person who can carry out an order.'),
    ('II', 'Cases & outcomes', WINE, '@peak',
     'Compare testimony, fees and rewards. Plan an election or measure the cost of a rite.'),
    ('III', 'Recorded journeys', '27525c', '@express',
     'Follow a House on deed 51A7. The later journeys show case verdicts and every ending.'),
    ('IV', 'Finder & indexes', '593c68', '@desk',
     'Find a screen, subject, person, place or journey title. The final finder pages reveal outcomes.'),
)
RULE_BOOKS = ('basics', 'opening', 'mine', 'house', 'roster', 'craft',
              'trade', 'region', 'strategy', 'journal')
CASE_BOOKS = ('cases', 'route', 'summit')
INDEX_LEADS = [
    ('chap-finder', 'Screen finder', '106 cartridge screens'),
    ('index', 'Subject index', 'Rules, people, places and ending names'),
    ('journal-index', 'Journal index', 'Exact titles in JOURNAL.html'),
    ('colophon', 'About this edition', 'Cartridge and recorded evidence'),
]
ROUTE_REFERENCES = (
    ('opening-loan', 'Opening credit terms'),
    ('mine-bestiary', 'The wave and creature tables'),
    ('house-quiet-watches', 'Patrols, checks and permanent works'),
    ('trade-tenders', 'Waybill, Exchange and Express terms'),
    ('cases-petitions-register', 'Petitions and verdicts'),
    ('summit-harm-table', 'Trial costs and resolve'),
    ('craft-book', 'The Patent Book'),
    ('cases-appeals-opening', 'Hearings and appeals'),
    ('summit-bell-portrait', 'The Bell’s terms'),
    ('summit-stag-portrait', 'The Stag’s terms'),
    ('summit-moth-portrait', 'The Queen’s terms'),
    ('cases-appeals-opening', 'Opening the Court'),
)


def part_header(i, rows):
    number, title, colour, art, deck = PARTS[i - 1]
    key = f'atlas-part-{i}'
    return dict(id=key, kind='atlas-part', title=title, level=0,
                booktitle=f'{number}. {title}', sub=f'Part {number}', rn=number,
                section=title, chap=key, colour=colour, art=art, deck=deck, rows=rows)


def guide_rows(ids, names):
    return [(f'chap-{key}', names[f'chap-{key}']['title'],
             names[f'chap-{key}']['blurb']) for key in ids]


def page_depth(pages, level):
    return [dict(p, level=p.get('level', 1) + level) for p in pages]


def navigation_row(b, y, pid, title, description, *, h=35, dark=False, colour=None):
    bg = DARK_MID if dark else FAINT
    cc = colour or (GOLD if dark else b.acc)
    b.line(L, y, R, y, bg, .55)
    b.diamond(L + 4, y + h / 2, 2.6, cc)
    b.text(title, L + 18, y + h / 2 + 4.7, 'Ser', 15, CHALK if dark else INK,
           maxw=306, fit=True)
    b.text(description, R - 44, y + h / 2 + 3.8, 'TextI', 12.4, FADE if dark else MUTED,
           'r', 204, fit=True)
    b.text(f'{b.num(pid):03d}', R, y + h / 2 + 4.3, 'Demi', 11.5, cc, 'r')
    b.link(L, y, U, h, pid)
    return y + h


def compose(label_path):
    old_guide = bind.compose(with_subjects=False)
    old_atlas, ids = album.getbook(journal_index='journal-index', label_path=label_path)
    guide = {p['id']: p for p in old_guide}
    groups = [p for p in old_atlas if p['kind'] == 'gallery']
    for p in groups:
        p['ref_topic'], p['ref_title'] = ROUTE_REFERENCES[p['idx']]
    journey_rows = []
    for p in groups:
        first, last = p['rows'][0]['pos'], p['rows'][-1]['pos']
        journey_rows.append((p['id'], p['title'], f'Journeys {first:03d} to {last:03d}'))

    rules = part_header(1, guide_rows(RULE_BOOKS, guide) + [
        ('back', 'Before you leave the pit', 'Six things to check'),
    ])
    cases = part_header(2, guide_rows(CASE_BOOKS, guide) + [
        ('cases-appeals-opening', 'Fees, witnesses and appeals', 'Eight hearings'),
        ('summit-harm-table', 'Trial costs', 'Harm, resolve and tributes'),
    ])
    journeys = part_header(3, [
        ('atlas-how', 'How to follow a journey', 'Pictures, buttons and pauses'),
        ('atlas-chains', 'From first deed to the summit', 'A branching campaign'),
        *journey_rows,
        (album.longpage(1), 'Button record', 'Extended tap sequences'),
    ])
    lookup = part_header(4, INDEX_LEADS)
    pages = [
        dict(id='cover', kind='atlas-cover', title=TITLE, level=0),
        dict(id='atlas-welcome', kind='atlas-welcome', title='Start with a question',
             level=0, section='Using the atlas'),
        dict(id='contents', kind='atlas-contents', title='Contents', level=0,
             section='Contents', chap='contents', sub='Rules, places and outcomes',
             parts=(rules, cases), position=1),
        dict(id='contents-journeys', kind='atlas-contents', title='Contents • Journeys and lookup',
             level=1, section='Contents', chap='contents', sub='Journeys and lookup',
             parts=(journeys, lookup), position=2, journey_rows=journey_rows),
    ]
    pages.append(rules)
    pages.extend(page_depth((p for p in old_guide if p.get('sec') in RULE_BOOKS), 1))
    pages.append(dict(guide['back'], level=1, kind='atlas-inspection',
                      section='Rules & places', chap=rules['id']))
    pages.append(cases)
    pages.extend(page_depth((p for p in old_guide if p.get('sec') in CASE_BOOKS), 1))
    pages.append(journeys)
    pages.extend(page_depth((p for p in old_atlas if p['kind'] in TYPES and p['kind'] not in ('terms', 'last')), 1))
    pages.append(lookup)
    pages.extend(page_depth((p for p in old_guide if p.get('sec') == 'finder'), 1))
    # The entries only index the Guide’s reference material. Recorded titles have
    # a separate index that mirrors the playable journal’s search field.
    pages.extend(page_depth(subjectindex.pages([p for p in pages if p.get('sec') in
                                                (*RULE_BOOKS, *CASE_BOOKS, 'finder')]), 1))
    for p in page_depth((p for p in old_atlas if p['kind'] == 'terms'), 1):
        p['journey_contents'] = 'atlas-part-3'
        for row in p['rows']:
            row['abc'] = p['idx']
        pages.append(p)
    pages.append(dict(guide['colophon'], level=1, kind='atlas-colophon',
                      section='Finder & indexes', chap=lookup['id']))

    pages.append(dict(old_atlas[-1], level=1, unified=True))
    by_id = {p['id']: p for p in pages}
    choices = json.loads((H / 'companion/journal/chronicle-choices.json').read_text())
    by_question = {album.norm(choice['title']): choice for choice in choices}
    for p in pages:
        if p.get('view') != 'choices':
            continue
        destinations = []
        for title, *_ in bind.visitbook.DECISIONS[p['group']]:
            declared = by_question[album.norm(title)]
            pair = []
            for slot in ('a', 'b'):
                offer = declared[slot]
                # The Journal displays frame, but plays from meet.
                target = next(f for f in ids[offer['stage']]['frames']
                              if f['ref'].split('/', 1)[1] == offer['meet'])
                target['decision'] = True
                pair.append(target)
            destinations.append(tuple(pair))
        p['journey_pairs'] = destinations
    for page in pages:
        if page.get('kind') == 'portraits':
            page['commissioned_insets'] = True
    by_id['journal-features']['atlas_link'] = album.ENTRY_ID('public-office')
    by_id['chap-cases']['lead'] = [
        ('cases-opening', 'Read an investigation'),
        ('cases-bell-register', 'Bell Below • Six investigations'),
        ('cases-stag-register', 'Hollow Stag • Six investigations'),
        ('cases-moth-register', 'Moth Queen • Six investigations'),
        ('cases-petitions-register', 'Petitions • Six investigations'),
        ('cases-heirloom-use', 'The heirlooms and how to invoke them'),
        ('cases-appeals-opening', 'The eight appeals'),
    ]
    by_id['chap-cases']['deck'] = 'Check the witnesses and supplies for each investigation. Read which verdicts change later hearings.'
    by_id['chap-finder']['deck'] = 'Match your game screen to a picture here. Follow its page number to the rule or example.'
    by_id['chap-finder']['lead'][-1] = ('finder-08-1', 'Testimony and the reckoning • Spoilers')
    by_id['chap-journal']['lead'][-1] = ('journal-decisions', 'Paired decisions • Later pages reveal outcomes')
    by_id['basics-aim']['next'] = ('chap-finder', 'Find your screen')
    by_id['opening-call']['blocks'][1] = (
        'Wait for post at Pit Station',
        'Advance Shaw’s introduction. Choose Ride to Saint Orra. At Pit Station, wait at the post prompt until Shaw’s dispatch replaces the map. The mine runs while you wait. If you stayed at the pit, open the House ledger and take the ride.',
    )
    by_id['chap-opening']['deck'] = (
        'Use Tutorial On and the Repair Note for this walkthrough. After fitting, the pit holds $42. '
        'The recorded Growth opening leaves $58.'
    )
    by_id['opening-call']['next'] = ('walk-deed', 'Growth opening with Tutorial Off')
    by_id['opening-cold']['deck'] = (
        'Choose one recovery for a wrecked drill and an empty bunker. If your mine is working, go directly to Draw surplus.'
    )
    by_id['opening-cold']['next'] = ('opening-rig', 'After a transfer and coal purchase, go to the drill')
    by_id['opening-restart']['blocks'][1][0] = 'Shortcut run'
    by_id['opening-restart']['blocks'][2][0] = 'Longer run'
    by_id['opening-draw']['pictures'][0][1] = (
        'Longer recovery run. Draw $145 from the $169 pit till and leave $24 behind.'
    )
    by_id['route-first-steam']['next'] = ('route-shaw-and-fuel', 'Retain Shaw and sign a Fuel order')
    by_id['opening-loan']['blocks'][2][1] = (
        'Press B to go back. Choose Replace a broken lift. Choose Sign the note. The Bank pays $52 for the drum. '
        'It puts $12 in the pit till. Use that $12 to fit the drum.'
    )
    by_id['part-00']['deck'] = (
        'On deed 51A7, use Tutorial Off and Growth. The pit has $58 after fitting. The guided Repair opening leaves $42.'
    )
    by_id['part-00']['ref_topic'] = 'opening-call'
    by_id['part-00']['ref_title'] = 'Guided Repair opening with Tutorial On'
    by_id['route-first-steam']['tip'] = (
        'First steam starts at $58 in the pit and $0 in the House. In this replay, the audit adds $40 before the Fuel rig is built.'
    )
    by_id['trade-purses']['tip'] = (
        'At 3/4, a sale at the bell can send cash above $28 back to the House. Check the till after signing. '
        'If it is still short, review Send to pit again at 0/4 and sign.'
    )
    by_id['journal-mines']['next'] = ('walk-depths-check', 'The fourth wave · Journey 007')
    by_id['region-election']['next'] = ('summit-awakening', 'Why the deadline can already be running')
    by_id['summit-goods']['tip'] = (
        'Use the ally’s row to check Usurper tribute. Bring an extra Tonic if you still need to swear the oath. '
        'Use the Sleeper’s row to check trial harm.'
    )
    by_id['summit-harm-table']['deck'] = (
        'Use the Sleeper’s row for trial harm. For Usurper tribute, check the ally named in your oath.'
    )
    by_id['summit-harm-table']['tip'] = (
        'With the Queen awake and the Bell as ally, use the Queen’s row for harm. Pack Tonic, Cinder and Seal for the trials.'
    )
    by_id['basics-deed']['blocks'][1][1] = (
        'Change the digits with the D-pad. Press Start to roll another deed or Select to restore 51A7. '
        'Press B if needed until Tutorial On appears. Press A to sign. Use these settings for the Repair Note walkthrough.'
    )
    by_id['basics-deed']['blocks'][2][1] = (
        'A different deed can change geography, mine names, ore, loan terms and who sleeps under Mount Orra. '
        'Other officers can change grade, base fee and quirk. Read the addresses and interview terms on your own deed.'
    )
    by_id['basics-deed']['blocks'][3][1] = (
        'Every new House faces an early lift failure. Inez Shaw always heads Mine with Practical and '
        'an $8 base fee. Saved visits in the offline field book open separate copies of a House.'
    )
    by_id['basics-save']['blocks'][3][1] = (
        'The 8 KiB cartridge journal alternates two recovery records for one House. The full browser campaign '
        'uses one browser save. Saved visits, lessons and journal replays use separate temporary copies. '
        'Export any copy you want to keep.'
    )
    by_id['basics-save']['tip'] = (
        'Save in the game. Use the browser book icon to export before closing a visit. '
        'Before importing a branch into the campaign, export your main save.'
    )
    by_id['summit-ledger']['next'] = ('journal-transfer', 'Export a separate save')
    by_id['summit-ledger']['tip'] = (
        'Before trying a different rite, save and export the earlier approach under a separate name. '
        'Write down the final figures before returning to it.'
    )
    by_id['summit-ledger']['blocks'][3][1] = (
        'Another undertaking opens The Next Deed. Keep this ledger returns to the ending. Replay seed starts '
        'a fresh House on the same deed. Ride to a new frontier starts a new deed. Return to saved shift opens '
        'the saved House. In a temporary visit, export the branch before you close it.'
    )
    for frame in ids['commission']['frames']:
        if frame['ref'] == 'commission/interview':
            frame['cue'] = 'Shaw costs $8. At level 2, Practical gives Mine +1 and Ward and Regency −1.'
    by_id['basics-books']['title'] = 'Find a rule in the books'
    by_id['basics-books']['blocks'][3][0] = 'By letter in the illustrated Codex'
    by_id['basics-clock']['next'] = ('mine-away-work', 'What the other holdings do')
    by_id['house-service']['table']['rows'][1][0] = 'Level 1 and promotion'
    by_id['cases-six-coats']['tip'] = (
        'File a verdict in Bread on the Tally before Corda’s first crossing to admit Nella’s supporting witness.'
    )
    by_id['cases-one-cow']['tip'] = (
        'Hire a common stall to file the verdict in Saint Orra. Sign the cattle lane order at the home pit.'
    )
    by_id['cases-widows-hound']['tip'] = (
        'File either verdict before travelling to Iron Depot for Droz’s driver. The kennel roll alone leaves Droz’s file unavailable.'
    )
    for p in pages:
        if p.get('sec') != 'cases':
            continue
        if not p.get('blocks'):
            continue
        p['blocks'] = [[label, copy.replace('Close The ', 'File a verdict in The ')
                        .replace('Close A Gate for One Cow', 'File a verdict in A Gate for One Cow')
                        .replace('Close Stock in Transit', 'File a verdict in Stock in Transit')
                        .replace('Close Bread on the Tally', 'File a verdict in Bread on the Tally')
                        .replace('Close Strix’s Spare Hour', 'File a verdict in Strix’s Spare Hour')
                        .replace('Close A Day’s Red', 'File a verdict in A Day’s Red')]
                       for label, copy in p['blocks']]
    by_id['opening-sale']['blocks'][1][1] = (
        'Add $30 in sales to the starting $42 for $72. Lady Vale takes one quarter of the sale, rounded down to $7. '
        'Subtract $4 for wages to leave $61 in the pit. The House stays at $0 until it earns money or receives a transfer.'
    )
    by_id['route-first-steam']['blocks'][2][1] = (
        'Choose Install another drill. Growth advances $80 against $88 due and collects a quarter of each sale. '
        'On odd-numbered deeds, including 51A7, sale two triggers the audit. The audit checks the number of ordinary and heavy drills at Nine Bells. '
        'It adds $40 if that number has not increased since you signed.'
    )
    by_id['opening-loan']['blocks'][1][1] = (
        'Press B before signing. Choose Install another drill to see Growth. Here it advances $80, with $88 due. '
        'On odd-numbered deeds such as 51A7, the audit occurs on sale two. It adds $40 if the number of installed '
        'ordinary and heavy drills at Nine Bells has not increased since signing.'
    )
    by_id['craft-capital']['blocks'][0][1] = (
        'Accounting reduces House fault repair bills. The East gallery order still costs the House $23. '
        'For surety, the Bank checks the filed pit condition. Banking improves renewals backed by output. '
        'The quote becomes fixed when you sign. Study Accounting before Brokerage and Banking before Franchise.'
    )
    by_id['house-service']['table']['rows'][1][3] = (
        'Reach level 1 at 8 XP. Pay for Lieutenant separately. The promotion grants 1 authority and up to 8 loyalty.'
    )
    by_id['cases-appeals-opening']['deck'] = (
        'Spoilers for eight hearings. File a verdict in the principal case and take the supporting statement before comparing the rulings.'
    )
    by_id['route-make-the-seal']['next'] = ('walk-public-stocks', 'Coin-wages workshop replay')
    by_id['route-make-the-seal']['picture_links'] = {
        'public-stocks/binding': 'walk-public-stocks', 'private-stocks/crown-seal': 'walk-private-stocks',
    }
    by_id['route-make-the-seal']['tip'] = (
        'Guest batches cost $4. If the House has less than $25, work the quay before the next batch. Select a picture to open that replay.'
    )
    by_id['summit-empty']['blocks'][1][0] = 'Run out of time in town'
    by_id['summit-empty']['blocks'][2][0] = 'Run out of time on the ascent'
    ids['lamplight']['setup'] = 'Resume the office journal at shift 16 with $39. Open Shaw’s Lamp Round to find the Ventilation study. Buy Drainage first.'
    for frame in ids['moth-ascendant']['frames']:
        if frame['ref'] == 'moth-ascendant/provisions':
            frame['cue'] = 'Ichor 22 held, 2 needed. Seals 2 held, 1 needed.'
    for frame in ids['court-van-check']['frames']:
        if frame['ref'] == 'court-van-check/survey-house-entry':
            frame['name'] = 'Open the Survey House hearings'
            frame['cue'] = 'Press A on Survey House hearings. The hearings open before election. Only the Lord Provost can unseal the summit.'
            frame['same_instant'] = 'Start here. Next view shows Heights.'
    by_id['mine-readings']['blocks'][2] = (
        'Separate the stocks',
        'Ore extracted counts all saleable ore cut. Subtract Ore sold in ACCOUNTS to find the ore still in transit. '
        'Ore at drills counts saleable ore under connected drills with HP left. The bunker counts coal in sacks. '
        'Ichor held counts the House’s stock.'
    )
    by_id['mine-readings']['next'] = ('mine-stock-example', 'Why the first pit books show 69')
    by_id['mine-minerals']['table']['rows'][0][2] = (
        'Ordinary or heavy drill. The first western seam holds 48 at deed signing. The worked route reads 69 after repair.'
    )
    by_id['craft-sockets']['blocks'][0] = (
        'Read the socket and the study',
        'I and II are the left and right sockets. Check each part’s required study in its quote. Metallurgy I gives '
        'College rank 1, and Binding I gives rank 2. A College frontage privilege takes $3 off the fee. Fitting '
        'uses the quoted part and one quarter. Both sockets can work together.'
    )
    for page in pages:
        for row in page.get('labels', []):
            if row['code'] == 'opening-2':
                row['refpage'] = 'walk-deed'
                row['also'] = ('Follow the Repair Note opening', 'opening-call')
    for frame in ids['deed']['frames']:
        if frame['ref'] == 'deed/founding-pit':
            frame['cue'] = 'Pit till $58. One drill shows 69 ore (48 - 2 + 23 at reopening). The steward’s post is vacant.'
    by_id['mine-orders']['tip'] = (
        'Clear field debt shown in ACCOUNTS. Leave $24 after the order. A $27 quote needs $51. The founding Note is separate. '
        'Follow the link below for the east recovery exception.'
    )
    by_id['mine-orders']['next'] = ('mine-working-gallery', 'East seam recovery exception')
    by_id['mine-working-gallery']['tip'] = (
        'The east route can use the reserve once the starter seam is empty and the east seam still holds ore. '
        'Check the quote for REOPENING. Without it, budget $47 before wages and clear pit debt.'
    )
    by_id['mine-working-gallery']['blocks'][1][1] = (
        'The founding seam starts with 48 ironstone at column 7, depth 8. Recovery seams lie at column 12, '
        'depths 8 through 10. On the depth-8 row, cut columns 11 and 12 for $2 each. Hang a $3 lamp on '
        'either cut. Lay $4 rail at column 11. Fit a $12 drill at column 12.'
    )
    by_id['opening-rig']['blocks'][2] = (
        'Go to the repair',
        'Choose Take command to repair. The shortcut centres on the wrecked rig at column 7, depth 8. Ordinary Take command starts at the lift. From there, go three cells left and four down.',
    )
    by_id['trade-founding-note']['blocks'][0] = (
        'Read the amount due',
        'The drum costs $52 in this example. Its price ranges from $42 to $52 with pit cash. Fitting adds $12. On 51A7, Growth advances $80 with $88 due. Fit a second drill before sale two to avoid a $40 charge.',
    )
    by_id['trade-city-credit']['blocks'][0] = (
        'Budget the bell',
        'The House can hold one city note. The Bank needs 14 funded instalments within 16 shifts. The Club needs 18 within 19 shifts. Both collect when the signing shift ends. An unpaid balance at term can add $5 and Heat. Another charge can follow three shifts later. The Marquis takes support from the strongest ward if any remains. If no support remains, the fee applies.',
    )
    by_id['route-provost-at-awakening']['blocks'][2] = (
        'Take the chair',
        'The Queen is already awake. The message confirms 28 shifts left. The coin branch has $84 and the guarantee $89. Both hold 1 Glass, 1 Coil, 1 Seal and 2 Tonic. Choose Return. Press Start for Guide, then select Save to cartridge.',
    )
    ids['private-election']['result'] = (
        'The $36 surety leaves $89. The Sleeper was already awake. The Moth Queen confirms the 28 shifts remaining.'
    )
    ids['public-election']['result'] = (
        'The election takes $36 and one quarter, leaving $84. The clock still shows 28 shifts remaining.'
    )
    by_id['roster-rail-first']['compare'] = ('Compare Marie Baer and Sir Ames', 'roster-rail-third')
    by_id['roster-rail-third']['compare'] = ('Compare Freiherr Eck and Miss Cato', 'roster-rail-first')
    by_id['roster-rail-second']['compare'] = ('Compare Miss Cato', 'roster-rail-first')
    by_id['chap-roster']['next'] = ('house-hire', 'Interview for a post')
    return pages, ids


def plate_border(b, pad):
    for extra, weight in ((0, 1.0), (3, .45)):
        edge = pad + extra
        end_x = W - edge
        end_y = T - edge
        chamfer = 14 - extra
        corners = (
            (edge + chamfer, edge), (end_x - chamfer, edge),
            (end_x, edge + chamfer), (end_x, end_y - chamfer),
            (end_x - chamfer, end_y), (edge + chamfer, end_y),
            (edge, end_y - chamfer), (edge, edge + chamfer),
        )
        b.poly(corners, stroke=COPPER, lw=weight)


def cover(b, p):
    b.rect(0, 0, W, T, NIGHT_TEAL)
    plate_border(b, 18)
    front.corner4(b, 31, 31, W - 62, T - 62, 55, COPPER)
    b.cap('Undertaking', M, 78, 13.5, GOLD, 'c', 455, 5.45, 'Demi')
    b.cap('House of Hours · Clock Edition', M, 100, 9.7, FADE, 'c', 460, 3.1)
    b.divider(M, 126, 174, COPPER)
    b.text('Playthrough', M, 210, 'Mast', 74, CHALK, 'c', W - 114, fit=True)
    b.text('Atlas', M, 290, 'FaceI', 85, CREAM, 'c', W - 150, fit=True)
    front.panel_art(b, '@orra', 67, 332, W - 134, 18)
    b.line(66, 711, R - 22, 711, COPPER, .55)
    b.cap('Deed 51A7', 68, 735, 9.45, FADE, maxw=120, sp=1.7)
    b.cap('Saint Orra', R - 22, 735, 9.45, FADE, 'r', 120, 1.7)
    b.text('Rules, maps & 100 recorded journeys', M, 775, 'Ser', 18.6, CHALK, 'c',
           480, fit=True)
    b.link(32, 34, W - 64, T - 68, 'contents')


def welcome(b, p):
    b.heading(dict(title=p['title'], deck='Look up controls, rules and recorded outcomes.'))
    front.panel_art(b, '@pit', L + 4, 154, U - 8)
    blocks = (
        ('Find the screen on your cartridge', 'Match your game screen to a picture. Follow its page number to the rule, menu path or example.', 'chap-finder'),
        ('Subject index • Includes ending names', 'Look up a rule, name or price. For a chapter by topic, use Rules & places.', 'index'),
        ('Compare two answers to a decision', 'Start with the two Glass sales. Later pairs reveal verdicts and summit trial costs. For full replays, see Recorded journeys.', 'journal-decisions'),
        ('Check a testimony, verdict or ending', 'The case, Council and mountain chapters reveal outcomes. So do later journeys and the final finder pages.', 'atlas-part-2'),
    )
    b.rect(L, 311, U, 51, PARCH)
    b.cap(COMPANION + ' walkthrough', L + 13, 330, 9, b.acc, sp=.92)
    b.jump('Repair · Tutorial On', 'opening-call', L + 13, 339, COL - 18, 'Demi', 11.3)
    b.cap('Recorded campaign', M + 12, 330, 9, b.acc, sp=.92)
    b.jump('Growth · Tutorial Off', 'walk-deed', M + 12, 339, COL - 13, 'Demi', 11.3)
    for i, (label, target) in enumerate((
        ('Controller buttons', 'basics-controls'),
        ('Fix a problem', 'basics-aim'),
        ('Before you leave the pit', 'back'),
    )):
        b.jump(label, target, L + i * (U + 12) / 3, 375, (U - 24) / 3, 'Demi', 11.35)
    y = 401
    for title, copy, target in blocks:
        b.line(L, y, R, y, FAINT, .55)
        b.jump(title, target, L, y + 12, U, 'Ser', 17)
        y2 = b.para(copy, L, y + 34, U - 34, 'Text', 13.6, 16.1)
        if y2 > y + 72:
            b.fail('orientation text', title, y2)
        y += 89
    b.footer(own=('contents', 'Open the contents'))


def contents(b, p):
    first = p['position'] == 1
    b.header()
    b.text('Contents', L, 93, 'Black', 37, INK)
    b.jump('Journeys and lookup' if first else 'Rules, places and outcomes',
           'contents-journeys' if first else 'contents', R - 234, 77, 234, 'Demi', 12)
    if first:
        b.text('Parts I and II', L, 117, 'It', 14.5, MUTED)
        y = 139
    else:
        b.text('Parts III and IV. Late journeys and screens reveal outcomes.', L, 117, 'It', 14.5, MUTED)
        y = 139
    for part in p['parts']:
        b.rect(L, y, U, 32, part['colour'])
        b.cap(f"Part {part['rn']}", L + 11, y + 21, 9.1, CHALK, sp=1.15)
        b.text(part['title'], L + 93, y + 22, 'Ser', 16.4, CHALK, maxw=370, fit=True)
        b.text(f"{b.num(part['id']):03d}", R - 10, y + 21, 'Demi', 12, CHALK, 'r')
        b.link(L, y, U, 32, part['id'])
        y += 34
        if part['rn'] == 'III':
            y = navigation_row(b, y, 'atlas-how', 'How to follow a journey', 'Pictures, taps and timing', h=29)
            y = navigation_row(b, y, 'atlas-chains', 'The campaign at a glance', 'Branches from deed to summit', h=29)
            for target, title, desc in p['journey_rows']:
                y = navigation_row(b, y, target, title, desc, h=26)
            y = navigation_row(b, y, album.longpage(1), 'Button record', 'Extended tap sequences', h=29)
        else:
            chapter_rows = part['rows'][:3] if part['rn'] == 'II' else part['rows']
            for target, title, desc in chapter_rows:
                y = navigation_row(b, y, target, title, desc, h=29)
        b.line(L, y, R, y, FAINT, .55)
        y += 14
    if first:
        b.note('Cases, Council and mountain chapters reveal verdicts and endings. Late journal decisions show trial costs. The Subject index includes ending names.', 726, 778, 'Spoilers')
    elif y > 805:
        b.fail('contents height', y)
    b.footer(own=('contents-journeys', 'Journeys and lookup') if first else ('contents', 'Rules and outcomes'))


def part_page(b, p):
    colour = p['colour']
    b.rect(0, 0, W, T, NIGHT_TEAL)
    plate_border(b, 22)
    front.corner4(b, 31, 31, W - 62, T - 62, 40, COPPER)
    b.cap(f"Part {p['rn']}", M, 74, 10.5, GOLD, 'c', 400, 2.65)
    b.text(p['title'], M, 127, 'Mast', 40.5, CHALK, 'c', U - 51, fit=True)
    end = b.para(p['deck'], 77, 144, W - 154, 'It', 14.2, 18.2, FADE, 'c')
    compact = p['rn'] in ('I', 'III')
    w = 488 if compact else 552
    image_y = max(193, end + 17)
    y = front.panel_art(b, p['art'], M - w / 2, image_y, w) + 32
    if p['rn'] == 'II':
        b.cap('Verdicts and endings ahead', M, y + 4, 9.3, GOLD, 'c', 414, 1.75)
        y += 24
    lead = p['rows']
    for pid, title, desc in lead:
        y = navigation_row(b, y, pid, title, desc,
                           h=27 if p['rn'] == 'III' else 35 if compact else 48,
                           dark=True, colour=GOLD)
    if y > 788:
        b.fail('part contents height', y)
    b.line(L, y, R, y, DARK_MID, .65)
    b.line(61, 787, W - 61, 787, COPPER, .55)
    b.cap('Contents', 64, 809, 9.1, FADE, sp=1.25)
    b.text(f'{b.n:03d}', M, 811, 'Ser', 14.5, GOLD, 'c')
    b.cap('Subject index', W - 64, 809, 9.1, FADE, 'r', 130, 1.25)
    b.link(55, 793, 110, 27, 'contents')
    b.link(W - 177, 793, 123, 27, 'index')


def inspection(b, p):
    b.heading(dict(title=p['title'], deck='Check the mine before leaving it to an officer or spending a shift in town.'))
    front.panel_art(b, '@pit', L + 4, 154, U - 8)
    items = (
        ('Check the drill, rail and lift', 'Check that ore can travel from the drill to the truck.', 'mine-breakage', 'mine-freight'),
        ('Post a hand to each drill and tower you need', 'A hired hand without a station is idle.', 'mine-payroll', 'mine-stations'),
        ('Check steam, coal and wages', 'The bunker feeds the boiler. Keep cash in the pit to cover the crew.', 'mine-steam', 'mine-payroll'),
        ('Post an officer and fund the plan', 'Check repair authority and the cost limit before you leave.', 'mine-plan-operation', 'house-appointments'),
        ('Read the danger forecast', 'Check how many checks the patrol has left. Permanent works remain after it expires.', 'house-quiet-watches', 'house-odds'),
        ('Read the latest report and save', 'Check the shift and the deed on the save receipt.', 'basics-save', 'house-sheets'),
    )
    for i, (title, copy, pid, second) in enumerate(items):
        y = 314 + 77 * i
        b.line(L, y, R, y, FAINT, .55)
        b.jump(title, pid, L, y + 15, U, 'Ser', 16)
        b.para(copy, L, y + 38, U - 47, 'Text', 13.4, 16.2, TYPE)
        b.text(f'{b.num(second):03d}', R, y + 50.2, 'Demi', 10.7, b.acc, 'r')
        b.link(R - 37, y + 38, 37, 23, second)
    b.footer(own=('house-sheets', 'Read a filed report'))


def colophon(b, p):
    b.heading(dict(title=p['title'], deck='Cartridge version, examples and recorded journeys.'))
    front.panel_art(b, '@shore', L + 4, 155, U - 8)
    y = 322
    entries = (
        ('The cartridge', 'The Clock Edition of Undertaking, House of Hours uses a 2 MiB colour cartridge and version 7 saves. The sample campaign uses deed 51A7. The offline kit runs the same game and adds the recorded journeys.'),
        ('The pictures and worked examples', 'Screen captures show the native 160 × 144 display. Larger illustrations use game artwork. Hiring hall entries show the cartridge portrait and a commissioned portrait where available. Prepared saves let you see rare poses, inspect outstanding orders or compare two answers from the same position.'),
        ('The Repair and Growth openings', 'The guided opening uses Tutorial On and Repair, leaving $42 after fitting. Journey 001 and the Road to Council use Tutorial Off and Growth, leaving $58. First steam begins after the Growth repair.'),
        ('The playable record', 'The Atlas includes 100 journeys and 1,017 recorded views. The Button record lists extended tap sequences. JOURNAL.html replays the waits, held buttons and scene timing.'),
        ('The teaching companion', f'{COMPANION} guides you through a new House. Use the Atlas for maps, tables, case solutions, trial costs and full replays.'),
    )
    for title, text in entries:
        b.text(title, L, y, 'Ser', 15.6, b.acc)
        y = b.para(text, L, y + 9, U, 'Text', 13.2, 16.0) + 25
    if y > 744:
        b.fail('colophon text', y)
    b.line(L, 742, R, 742, BRASS, .55)
    b.cap('Cartridge SHA-256', L, 764, 9.1, MUTED)
    b.text(ROM, L, 786, 'Mono', 11.5, INK, maxw=U, fit=True)
    b.footer(own=('contents', 'Return to contents'))


DRAW = {
    'atlas-cover': cover,
    'atlas-welcome': welcome,
    'atlas-contents': contents,
    'atlas-part': part_page,
    'atlas-inspection': inspection,
    'atlas-colophon': colophon,
    **TYPES,
}


def make_timing_ledger(ids, printer):
    entries = []
    for item in ids.values():
        source = item['source']
        frames = []
        pad = source['pad']
        for frame in item['frames']:
            before, after = frame['timeline']
            shot = frame['ref'].split('/', 1)[1]
            taps = [[t, button] for t, button in pad if before <= t < after]
            assert album.parse(frame['keys']) == [key for _, key in taps]
            frames.append(dict(
                number=frame['num'], caption=frame['name'], capture=shot,
                sha256=source['captures'][shot]['sha256'], page=printer.map[frame['here']],
                from_frame=before, to_frame=after, pad=taps,
            ))
        last_frame = frames[-1]['to_frame']
        entries.append(dict(
            id=item['id'], title=item['title'], journal_title=item['catalog'],
            number=item['pos'], source_journey=item['parent'],
            page=printer.map[album.ENTRY_ID(item['id'])], images=frames,
            closing_pad=[[t, key] for t, key in pad if t >= last_frame],
        ))
    assert sum(len(q['images']) for q in entries) == 1017
    return dict(title=TITLE, deed='51A7', rom_sha256=ROM, hold_frames=4, journeys=entries)


def run():
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument('--output', type=Path, default=OUT / 'gazetteer.pdf')
    args.add_argument('--journal-labels', type=Path, default=None,
                      help='Recorded journey labels. Defaults to the game release journal.')
    options = args.parse_args()
    bind.mineral.make_crops()
    pages, ids = compose(options.journal_labels)
    options.output.parent.mkdir(parents=True, exist_ok=True)
    printer = Printer(pages, options.output, title=TITLE)
    printer.c.setSubject('The rules, maps, case solutions, 100 journeys and 1,017 recorded views of House of Hours.')
    printer.c.setKeywords(f'Undertaking, House of Hours, Playthrough Atlas, Saint Orra, 51A7, {ROM[:8]}')
    printer.c.showOutline()
    printer.ID = ids
    for i, p in enumerate(pages, 1):
        printer.start(p, i, level=p['level'])
        printer.uses['pic-links'] = p.get('picture_links', {})
        try:
            DRAW.get(p.get('kind'), bind.draw)(printer, p)
        except Exception:
            print(f'Atlas page {i} ({p["id"]})')
            raise
        printer.finish()
    assert not printer.missing, sorted(printer.missing)
    printer.save()
    stem = options.output.with_suffix('')
    checks = dict(printer.map)
    checks.update({f'journey-{q["pos"]:03d}': printer.map[album.ENTRY_ID(q['id'])]
                   for q in ids.values()})
    Path(f'{stem}-pages.json').write_text(json.dumps(checks, indent=2) + '\n')
    Path(f'{stem}-journeys.json').write_text(json.dumps(make_timing_ledger(ids, printer),
                                                       ensure_ascii=False, separators=(',', ':')) + '\n')
    print('Atlas SHA-256', hashlib.sha256(options.output.read_bytes()).hexdigest())


if __name__ == '__main__':
    run()
